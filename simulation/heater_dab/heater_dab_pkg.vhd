------------------------------------------------------------------------
-- Heater supply as a dual active bridge : half bridge on the 400 V bus,
-- EF25 transformer (TR2), full bridge on the 6.3 V side.
--
--   Vdc -+-[QH]-+                                      +-[S1]-+-[S3]-+- vo
--        |      sw --Rwp--Lk1--m--Lk2--(n:1)--Rws--    |      |      |
--        +-[QL]-+             Lm           full bridge a      b     Cout, load
--   0V  -+                    |                        +-[S2]-+-[S4]-+- 0V
--        split caps (Cs) -----+
--
-- States are integrated with generic_rk5 of hVHDL_ode. The circuit is
-- piecewise : every switch configuration has its own (smooth) right-hand
-- side, and the step is cut so that it ends exactly on a gate edge or on a
-- diode / node-clamp event (bisection).
--
-- Primary leg : on (Rds), body diode, or floating with the nonlinear Coss of
-- both FETs. Coss(v) = chv + c0*exp(-v/v0), which reproduces both Co(tr)
-- (charge) and Co(er) (energy) at 400 V.
-- Secondary bridge : on (2*Rds), body diodes (2*Vf), or open. Its own Coss is
-- about 1 pF seen from the primary and is left out.
------------------------------------------------------------------------
library ieee;
    use ieee.math_real.all;
    use std.textio.all;

library ode;
    use ode.ode_pkg.all;
    use ode.write_pkg.all;

package heater_dab_pkg is

    type dab_params is record
        fsw    : real;  -- Hz
        lsc    : real;  -- H, primary inductance with the secondary shorted (leakage)
        lopen  : real;  -- H, primary inductance with the secondary open
        nturns : real;  -- Np/Ns
        vdc    : real;  -- V
        vref   : real;  -- V, output at the terminals
        iload  : real;  -- A
        dtp    : real;  -- s, primary dead time
        dts    : real;  -- s, secondary dead time
        cs     : real;  -- F, split capacitors, both halves in parallel
        rdsp   : real;  -- ohm, primary FET hot
        rdss   : real;  -- ohm, one secondary FET hot
        cscale : real;  -- scale on the primary Coss charge (1 = datasheet)
        tsim   : real;  -- s
    end record;

    type dab_result is record
        phi_cmd  : real; -- deg, secondary turn-off edge after primary turn-off edge
        phi_eff  : real; -- deg, secondary bridge flip after primary node at Vdc/2
        vo       : real;
        i1rms    : real;
        i1pk     : real;
        i2rms    : real; -- secondary amperes
        ioff     : real; -- primary current at the turn-off command, smaller of the two edges
        t_swing  : real; -- s, turn-off to node within 5 % of the opposite rail (-1 : not before turn-on)
        v_on     : real; -- V left across the FET at turn-on, worst edge (0 = ZVS)
        n_hard   : real; -- turn-ons per period into a conducting opposite body diode
        p_out    : real;
        p_pfet   : real; -- primary conduction
        p_wind   : real; -- both windings
        p_sfet   : real; -- secondary conduction incl. body diodes
        p_hard   : real; -- primary Coss loss
        p_tank   : real; -- power into the tank, for the balance check
    end record;

    constant vfp : real := 0.9;      -- primary body diode
    constant vfs : real := 0.8;      -- secondary body diode
    constant rwp : real := 0.5;      -- primary winding, ac (assumed)
    constant rws : real := 5.0e-3;   -- secondary winding + leads, ac (assumed)
    constant cw  : real := 30.0e-12; -- winding + layout capacitance at the node (assumed)

    -- load step of the transient run : iload -> iload2 at tstep, back at tstep2
    type dab_step is record
        iload2, tstep, tstep2 : real;
    end record;
    constant no_step : dab_step := (0.0, 1.0e9, 1.0e9);

    procedure simulate_dab(
        p      : in  dab_params;
        cout   : in  real;
        esr    : in  real;
        fc     : in  real;        -- voltage loop crossover, Hz (fc*2*pi*cout*esr well below 1)
        step   : in  dab_step;
        file f : text;            -- waveform file
        t_log  : in  real;        -- log everything after this time (>= tsim : no log)
        slow_log : in boolean;    -- log one line per half period from t = 0
        r      : out dab_result);

end package heater_dab_pkg;

package body heater_dab_pkg is

    -- IPD60R280P7S : Coss(400 V) 14 pF, Co(tr) 280 pF, Co(er) 27 pF
    constant chv : real := 14.0e-12;
    constant v0  : real := (0.5*(27.0e-12-chv)*400.0**2) / ((280.0e-12-chv)*400.0);
    constant c0  : real := (280.0e-12-chv)*400.0/v0;

    function coss(v : real) return real is
    begin
        return chv + c0*exp(-realmax(v, 0.0)/v0);
    end;
    function qoss(v : real) return real is
    begin
        return chv*v + c0*v0*(1.0-exp(-v/v0));
    end;
    function eoss(v : real) return real is
    begin
        return 0.5*chv*v*v + c0*v0*(v0 - (v+v0)*exp(-v/v0));
    end;

    procedure simulate_dab(
        p      : in  dab_params;
        cout   : in  real;
        esr    : in  real;
        fc     : in  real;        -- voltage loop crossover, Hz (fc*2*pi*cout*esr well below 1)
        step   : in  dab_step;
        file f : text;
        t_log  : in  real;
        slow_log : in boolean;
        r      : out dab_result) is

        -- symmetric T model from the two measurable inductances
        constant k   : real := sqrt(1.0 - p.lsc/p.lopen);
        constant lm  : real := k*p.lopen;
        constant lk  : real := (1.0-k)*p.lopen;
        constant tsw : real := 1.0/p.fsw;
        constant n   : real := p.nturns;

        type leg_state is (hs_on, ls_on, hs_diode, ls_diode, floating);
        type sec_state is (driven, diode, open_circuit);
        variable leg : leg_state := ls_on;
        variable sec : sec_state := driven;
        variable s   : real := -1.0;    -- secondary bridge polarity
        variable il  : real := p.iload;

        -- 0 i1, 1 i2 (primary-referred), 2 vsw, 3 vcs, 4 vo cap,
        -- 5.. energy integrals : pfet, winding, sfet, out, tank, i1^2, i2^2
        subtype state_t is real_vector(0 to 11);
        variable x, xs : state_t := (others => 0.0);

        impure function vnode(st : real_vector) return real is
        begin
            case leg is
                when hs_on    => return p.vdc - st(0)*p.rdsp;
                when ls_on    => return -st(0)*p.rdsp;
                when hs_diode => return p.vdc + vfp;
                when ls_diode => return -vfp;
                when floating => return st(2);
            end case;
        end;

        impure function vterm(st : real_vector) return real is
        begin
            if sec = open_circuit then
                return st(4) - esr*il;
            end if;
            return st(4) + esr*(s*n*st(1) - il);
        end;

        impure function deriv(t : real; st : real_vector) return real_vector is
            variable d : state_t := (others => 0.0);
            variable vsw, vp, vs, vm, isec, vo, pf, ps : real;
        begin
            vsw  := vnode(st);
            vp   := vsw - 0.5*p.vdc - st(3) - st(0)*rwp;
            isec := n*st(1);
            vo   := vterm(st);
            ps   := 0.0;
            if sec = open_circuit then
                d(0) := vp/(lk+lm);
                d(4) := -il/cout;
                isec := 0.0;
            else
                if sec = driven then
                    vs := s*vo + isec*(2.0*p.rdss + rws);
                    ps := isec*isec*2.0*p.rdss;
                else
                    vs := s*(vo + 2.0*vfs) + isec*rws;
                    ps := abs(isec)*2.0*vfs;
                end if;
                vs   := n*vs;
                vm   := (vp/lk + vs/lk) / (2.0/lk + 1.0/lm);
                d(0) := (vp - vm)/lk;
                d(1) := (vm - vs)/lk;
                d(4) := (s*isec - il)/cout;
            end if;
            if leg = floating then
                d(2) := -st(0)/(p.cscale*(coss(st(2)) + coss(p.vdc-st(2))) + cw);
            end if;
            d(3) := st(0)/p.cs;
            case leg is
                when hs_on | ls_on       => pf := st(0)*st(0)*p.rdsp;
                when hs_diode | ls_diode => pf := abs(st(0))*vfp;
                when floating            => pf := 0.0;
            end case;
            d(5)  := pf;
            d(6)  := st(0)*st(0)*rwp + isec*isec*rws;
            d(7)  := ps;
            d(8)  := vo*il;
            d(9)  := vsw*st(0);
            d(10) := st(0)*st(0);
            d(11) := isec*isec;
            return d;
        end;

        procedure rk5 is new generic_rk5 generic map(deriv);

        -- true when the configuration no longer fits the state
        impure function violated(st : real_vector) return boolean is
        begin
            case leg is
                when floating =>
                    if st(2) > p.vdc+vfp or st(2) < -vfp then return true; end if;
                when hs_diode => if st(0) > 0.0 then return true; end if;
                when ls_diode => if st(0) < 0.0 then return true; end if;
                when others => null;
            end case;
            case sec is
                when diode => return s*st(1) < 0.0;
                when open_circuit =>
                    return abs(lm/(lk+lm)*(vnode(st)-0.5*p.vdc-st(3)-st(0)*rwp)) > n*(vterm(st)+2.0*vfs);
                when others => return false;
            end case;
        end;

        variable t        : real := 0.0;
        variable t_node50, t_flip, t_off : real := 0.0;
        variable swing    : real := -1.0;
        variable pol      : real := 1.0;     -- bridge polarity this half period
        variable meas     : boolean := false;
        variable t_meas   : real := 0.0;
        variable e_hard   : real := 0.0;
        variable xm       : state_t := (others => 0.0);
        variable phis, n_half, phicmd_sum, ioff_min, swing_max, von_max, ipk, hard_cnt : real := 0.0;
        variable swing_failed : boolean := false;

        procedure log is
            variable vb : real := 0.0;
        begin
            if t >= t_log then
                if sec /= open_circuit then vb := s*vterm(x)*n; end if;
                write_to(f, (t, x(0), x(1), x(0)-x(1), vnode(x)-0.5*p.vdc, vb, vterm(x)));
            end if;
        end;

        -- put the configuration right after an event
        procedure resolve is
            variable vop : real;
        begin
            case leg is
                when floating =>
                    if x(2) >= p.vdc+vfp-1.0e-3 and x(0) <= 0.0 then
                        leg := hs_diode;
                    elsif x(2) <= -vfp+1.0e-3 and x(0) >= 0.0 then
                        leg := ls_diode;
                    end if;
                when hs_diode => if x(0) > 0.0 then leg := floating; x(2) := p.vdc+vfp-2.0e-3; end if;
                when ls_diode => if x(0) < 0.0 then leg := floating; x(2) := -vfp+2.0e-3; end if;
                when others => null;
            end case;
            if sec = diode and s*x(1) <= 0.0 then
                sec := open_circuit; x(1) := 0.0;
            elsif sec = open_circuit then
                vop := lm/(lk+lm)*(vnode(x)-0.5*p.vdc-x(3)-x(0)*rwp);
                if abs(vop) >= n*(vterm(x)+2.0*vfs) then
                    s := sign(vop); sec := diode; t_flip := t;
                end if;
            end if;
        end;

        procedure advance_to(t_end : real) is
            variable h, lo, hi, vprev : real;
        begin
            while t < t_end - 1.0e-15 loop
                h := 15.0e-9;
                if leg = floating then h := 3.0e-9; end if;
                h := realmin(h, t_end-t);
                xs := x;
                vprev := x(2);
                rk5(t, x, h);
                if violated(x) then
                    lo := 0.0; hi := h;
                    for i in 1 to 14 loop
                        x := xs;
                        rk5(t, x, 0.5*(lo+hi));
                        if violated(x) then hi := 0.5*(lo+hi); else lo := 0.5*(lo+hi); end if;
                    end loop;
                    x := xs;
                    rk5(t, x, hi);
                    h := hi;
                end if;
                if leg = floating and t_node50 < t_off and (vprev-0.5*p.vdc)*(x(2)-0.5*p.vdc) <= 0.0 and x(2) /= vprev then
                    t_node50 := t + h*(0.5*p.vdc-vprev)/(x(2)-vprev);
                end if;
                t := t + h;
                if leg = floating and swing < 0.0 and
                   ((pol > 0.0 and x(2) > 0.95*p.vdc) or (pol < 0.0 and x(2) < 0.05*p.vdc)) then
                    swing := t - t_off;
                end if;
                if meas then ipk := realmax(ipk, abs(x(0))); end if;
                resolve;
                log;
            end loop;
        end;

        type ev_kind is (p_off, p_on, s_off, s_on);
        type ev_t is record t : real; k : ev_kind; end record;
        type ev_arr is array (0 to 3) of ev_t;
        variable ev  : ev_arr;
        variable tmp : ev_t;

        variable tk     : real := 0.25*tsw;
        variable phi, integ, err, slope, kp, ki, vt, dv : real;
        variable vsum : real := 0.0;
    begin
        -- regulator scaled by the ideal d(Io)/d(phi), PI corner at fc/5
        slope := n*0.5*p.vdc/(MATH_2_PI*p.fsw*p.lsc)*MATH_PI/180.0;
        kp    := MATH_2_PI*fc*cout/slope;
        ki    := kp*MATH_2_PI*fc/5.0;
        integ := p.iload/slope;
        phi   := integ;
        x(0)  := 0.0;     -- a quarter period of negative voltage first, so im starts centred
        x(4)  := p.vref + esr*p.iload;
        log;

        while t < p.tsim loop
            -- one half period : edges of the primary at tk, of the secondary at tk+phi
            err := p.vref - vterm(x);
            integ := integ + ki*err*0.5*tsw;
            integ := realmax(-30.0, realmin(100.0, integ));
            phi := realmax(-30.0, realmin(100.0, kp*err + integ));
            if t >= step.tstep and t < step.tstep2 then il := step.iload2; else il := p.iload; end if;

            ev := ((tk, p_off), (tk+p.dtp, p_on),
                   (tk+phi/360.0*tsw, s_off), (tk+phi/360.0*tsw+p.dts, s_on));
            for i in 0 to 2 loop
                for j in 0 to 2-i loop
                    if ev(j).t > ev(j+1).t then
                        tmp := ev(j); ev(j) := ev(j+1); ev(j+1) := tmp;
                    end if;
                end loop;
            end loop;

            for i in ev'range loop
                advance_to(ev(i).t);
                case ev(i).k is
                    when p_off =>
                        t_off := t; swing := -1.0;
                        if meas then
                            -- current that drives the node to the other rail
                            if n_half = 0.0 then ioff_min := -pol*x(0);
                            else ioff_min := realmin(ioff_min, -pol*x(0)); end if;
                        end if;
                        if leg = hs_on then
                            if x(0) >= 0.0 then x(2) := p.vdc; leg := floating;
                            else leg := hs_diode; x(2) := p.vdc; end if;
                        else
                            if x(0) <= 0.0 then x(2) := 0.0; leg := floating;
                            else leg := ls_diode; x(2) := 0.0; end if;
                        end if;
                    when p_on =>
                        vt := realmax(0.0, realmin(p.vdc, vnode(x)));
                        if pol > 0.0 then dv := p.vdc-vt; else dv := vt; end if;   -- Vds of the FET turning on
                        if meas then
                            if (pol > 0.0 and leg = ls_diode) or (pol < 0.0 and leg = hs_diode) then
                                hard_cnt := hard_cnt + 1.0;
                            end if;
                            e_hard := e_hard + 0.5*cw*dv*dv + p.cscale*(eoss(dv)
                                    + p.vdc*(qoss(p.vdc)-qoss(p.vdc-dv)) - (eoss(p.vdc)-eoss(p.vdc-dv)));
                            von_max := realmax(von_max, dv);
                            if swing < 0.0 then swing_failed := true;
                            else swing_max := realmax(swing_max, swing); end if;
                        end if;
                        if t_node50 < t_off then t_node50 := t; end if;
                        if pol > 0.0 then leg := hs_on; else leg := ls_on; end if;
                    when s_off =>
                        if x(1) = 0.0 then sec := open_circuit;
                        else
                            if sign(x(1)) /= s then t_flip := t; end if;
                            s := sign(x(1)); sec := diode;
                        end if;
                    when s_on =>
                        if sec = open_circuit or s /= pol then t_flip := t; end if;
                        s := pol; sec := driven;
                end case;
                log;
            end loop;

            advance_to(tk + 0.375*tsw);
            if meas then
                phis       := phis + (t_flip-t_node50)*p.fsw*360.0;
                phicmd_sum := phicmd_sum + phi;
                vsum       := vsum + vterm(x);
                n_half     := n_half + 1.0;
            end if;
            if slow_log then
                write_to(f, (t, vterm(x), il, phi, x(0), x(0)-x(1)));
            end if;
            tk  := tk + 0.5*tsw;
            pol := -pol;
            -- measure the last 20 % of the run, whole periods
            if not meas and pol > 0.0 and t > 0.8*p.tsim then
                meas := true; t_meas := t; xm := x; ipk := 0.0;
            end if;
        end loop;

        dv := t - t_meas;
        r.phi_cmd := phicmd_sum/n_half;
        r.phi_eff := phis/n_half;
        r.vo      := vsum/n_half;
        r.i1rms   := sqrt((x(10)-xm(10))/dv);
        r.i1pk    := ipk;
        r.i2rms   := sqrt((x(11)-xm(11))/dv);
        r.ioff    := ioff_min;
        if swing_failed then r.t_swing := -1.0; else r.t_swing := swing_max; end if;
        r.v_on    := von_max;
        r.n_hard  := 2.0*hard_cnt/n_half;
        r.p_out   := (x(8)-xm(8))/dv;
        r.p_pfet  := (x(5)-xm(5))/dv;
        r.p_wind  := (x(6)-xm(6))/dv;
        r.p_sfet  := (x(7)-xm(7))/dv;
        r.p_hard  := e_hard/dv;
        r.p_tank  := (x(9)-xm(9))/dv;
    end;

end package body heater_dab_pkg;
