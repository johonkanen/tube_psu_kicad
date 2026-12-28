-- Cross-check of fc_pfc.c with hVHDL_ode: its 4-level flying-capacitor modulator and rk5 solver at the PFC crest
-- (540 W, 207 V: 293 V, 3.7 A into the switch node). Built by run_ode_check.sh, no VUnit needed.
library ieee; use ieee.std_logic_1164.all; use ieee.math_real.all;
library ode; use ode.ode_pkg.all; use ode.fc_modulator_common_pkg.all; use ode.fc_4level_modulator_pkg.all;
entity fc_4level_pfc_check_tb is
  generic (g_fsw_khz : integer := 500; g_cfc_nf : integer := 330; g_vin : integer := 293);
end;
architecture sim of fc_4level_pfc_check_tb is
    signal clock : std_logic := '0';
    signal done, sim_ready : boolean := false;
    signal mi : fc_modulator_input_record  := fc_modulator_input_init;
    signal mo : fc_modulator_output_record := fc_modulator_output_init;
    constant t_cell : real := 1.0/(real(g_fsw_khz)*1.0e3);      -- period of one FET
begin
    clock <= not clock after 0.5 ns when not done;
    mi.modulation_requested <= sim_ready;
    mi.t_sw                 <= t_cell/3.0;                       -- the modulator's t_sw is one of its 3 pulse pairs
    u_mod : entity ode.fc_4level_modulator port map (clock, mi, mo);
    process(clock)
        constant udc : real := 400.0;
        constant l   : real := 10.0/real(g_fsw_khz);              -- 20 uH at 500 kHz, 33 uH at 300 kHz
        constant cfc : real := real(g_cfc_nf)*1.0e-9;
        constant iref : real := -3.7;                             -- buck convention: PFC current flows into the bridge
        constant init : real_vector := (0 => iref, 1 => 133.33, 2 => 266.67);
        variable x : init'subtype := init;
        variable t, imin, imax : real := 0.0;
        variable lo, hi, lo_p, hi_p : real_vector(1 to 2) := (others => 0.0);
        variable started : boolean := false; variable n : natural := 0;
        impure function deriv(t : real; s : real_vector) return real_vector is
            variable r : s'subtype := (others => 0.0);
        begin
            r(0) := (get_fc_bridge_voltage(mo.next_switch_pattern, udc, (s(1), s(2))) - s(0)*0.17 - real(g_vin)) / (l*1.0e-3);
            r(1) := -fc_modulator(mo.next_switch_pattern(1 downto 0)) * s(0) / cfc;
            r(2) := -fc_modulator(mo.next_switch_pattern(2 downto 1)) * s(0) / cfc;
            return r;
        end;
        procedure rk5 is new generic_rk5 generic map(deriv);
    begin
        if rising_edge(clock) then
            sim_ready <= false;
            if not started then started := true; mi.duty_ratio <= real(g_vin)/udc; sim_ready <= true; lo := x(1 to 2); hi := x(1 to 2);
            elsif mo.modulation_ready then
                rk5(t, x, mo.switching_time); t := t + mo.switching_time; n := n + 1;
                for k in 1 to 2 loop lo(k) := realmin(lo(k), x(k)); hi(k) := realmax(hi(k), x(k)); end loop;
                imin := realmin(imin, x(0));
                if n mod 6 = 0 then
                    lo_p := lo; hi_p := hi; lo := x(1 to 2); hi := x(1 to 2);
                    mi.duty_ratio <= (real(g_vin) + 0.8*(iref - x(0)) - 0.6) / udc;   -- light current control
                end if;
                if t > 2.0e-3 and n mod 6 = 0 then
                    report "RESULT " & integer'image(g_fsw_khz) & " kHz " & integer'image(g_cfc_nf) & " nF: CF1 ripple " & to_string(hi_p(2)-lo_p(2), 1) &
                        " V, CF2 ripple " & to_string(hi_p(1)-lo_p(1), 1) & " V, CF1 " & to_string(x(2),1) & " V, CF2 " & to_string(x(1),1) & " V, i " & to_string(x(0),2);
                    done <= true;
                end if;
                sim_ready <= not done;
            end if;
        end if;
    end process;
end;
