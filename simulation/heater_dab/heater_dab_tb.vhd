------------------------------------------------------------------------
-- Runs simulate_dab for every line of <cases_file> and writes one result
-- line per case. run_heater_dab.py writes the case files.
-- g_mode : 0 steady-state table, 1 also the last two periods as waveforms,
--          2 load step (0 A -> iload -> 0 A) with the real output capacitors
------------------------------------------------------------------------
library ieee;
    use ieee.math_real.all;
    use std.textio.all;

library vunit_lib;
    context vunit_lib.vunit_context;

library ode;
    use ode.write_pkg.all;

library heater;
    use heater.heater_dab_pkg.all;

entity heater_dab_tb is
    generic (runner_cfg : string; g_cases : string; g_out : string; g_mode : natural := 0);
end;

architecture sim of heater_dab_tb is
begin
    main : process
        file fc : text;
        file fr : text;
        file fw : text;
        variable l  : line;
        variable v  : real_vector(0 to 13);
        variable p  : dab_params;
        variable r  : dab_result;
        variable tl : real;
    begin
        test_runner_setup(runner, runner_cfg);
        file_open(fc, g_cases, read_mode);
        file_open(fr, g_out & ".dat", write_mode);
        file_open(fw, g_out & "_wave.dat", write_mode);
        while not endfile(fc) loop
            readline(fc, l);
            for i in v'range loop read(l, v(i)); end loop;
            p := (v(0), v(1), v(2), v(3), v(4), v(5), v(6), v(7), v(8), v(9), v(10), v(11), v(12), v(13));
            tl := 1.0e9;
            if g_mode = 1 then tl := p.tsim - 2.0/p.fsw; end if;
            if g_mode = 2 then
                p.iload := 0.0;
                simulate_dab(p, 3000.0e-6, 10.0e-3, 2.0e3, (v(6), 0.25*p.tsim, 0.6*p.tsim), fw, tl, true, r);
            else
                simulate_dab(p, 200.0e-6, 0.0, 8.0e3, no_step, fw, tl, false, r);
            end if;
            write_to(fr, v & real_vector'(r.phi_cmd, r.phi_eff, r.vo, r.i1rms, r.i1pk, r.i2rms, r.ioff,
                r.t_swing, r.v_on, r.n_hard, r.p_out, r.p_pfet, r.p_wind, r.p_sfet, r.p_hard, r.p_tank));
        end loop;
        test_runner_cleanup(runner);
        wait;
    end process;
end;
