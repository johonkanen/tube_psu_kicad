#!/usr/bin/env python3
"""Heater supply as a dual active bridge (half bridge + EF25 + full bridge), hVHDL_ode switching model.

    python3 simulation/heater_dab/run_heater_dab.py            # all studies
    python3 simulation/heater_dab/run_heater_dab.py freq load  # some of them

Each study is a list of cases (one operating point each); heater_dab_tb.vhd simulates them to steady
state with the output voltage regulated by the phase shift. The cases are split over a few VUnit
configurations, run one at a time (memory rule). Results: out/<study>.csv.
"""
import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ODE = HERE.parent / "hVHDL_ode"
OUT = HERE / "out"
RUN = OUT / "run"
JOBS = 1          # memory rule of simulation/run_sim.py: one simulation at a time

IN = "fsw lsc lopen nturns vdc vref iload dtp dts cs rdsp rdss cscale tsim".split()
RES = ("phi_cmd phi_eff vo i1rms i1pk i2rms ioff t_swing v_on n_hard "
       "p_out p_pfet p_wind p_sfet p_hard p_tank").split()
SMALL = 149.0 / 280.0   # IPD60R600P7S Co(tr) against IPD60R280P7S (Co(er) 14 / 27 pF scales the same)
BASE = dict(fsw=400e3, lsc=60e-6, lopen=320e-6, nturns=32.0, vdc=400.0, vref=6.4, iload=15.0,
            dtp=250e-9, dts=50e-9, cs=0.3e-6, rdsp=0.4, rdss=2e-3, cscale=1.0, tsim=2.5e-3)


def case(**kw):
    c = dict(BASE)
    c.update(kw)
    return c


def studies():
    k = 1e3
    s = {}
    # ideal bridges (almost no Coss, no dead time) against P = V1 V2 phi (1 - phi/pi) / (w L)
    s["ideal"] = [case(fsw=f * k, cscale=1e-3, dtp=2e-9, dts=2e-9, rdsp=1e-3, rdss=1e-6)
                  for f in (200, 300, 400, 500)]
    s["freq"] = [case(fsw=f * k, dtp=d * 1e-9) for f in (150, 200, 250, 300, 350, 400, 450, 500)
                 for d in (150, 200, 250, 300, 350)]
    s["load"] = [case(fsw=f * k, iload=i, dtp=d * 1e-9) for f in (150, 200, 250, 300, 350, 400)
                 for i in (0, 2, 5, 10, 15) for d in (200, 250, 300, 350)]
    # what makes no load soft-switching: smaller FET (IPD60R600P7S), lower Lm (larger gap)
    small = dict(cscale=SMALL, rdsp=0.95)
    s["options"] = [case(fsw=f * k, iload=i, dtp=d * 1e-9, **o) for f in (200, 250, 300, 350)
                    for i in (0, 5, 15) for d in (150, 200, 250, 300)
                    for o in (small, dict(lopen=160e-6), dict(lopen=160e-6, **small))]
    s["bus"] = [case(fsw=f * k, vdc=v, vref=o, dtp=250e-9, iload=i, nturns=n) for f in (200, 300, 350)
                for v in (380, 400, 420) for o in (6.3, 6.5) for i in (5, 15) for n in (32, 33)]
    s["misc"] = [case(fsw=f * k, **o) for f in (200, 300, 350, 400) for o in (
        {}, dict(cs=13.2e-9), dict(rdss=19.5e-3), dict(lsc=50e-6), dict(lsc=70e-6), dict(lsc=42e-6),
        dict(dts=100e-9), dict(cs=0.15e-6))]
    # the two candidates over the whole load range
    s["pick"] = [case(iload=i, dtp=200e-9, **small, **o) for o in (dict(fsw=200e3), dict(fsw=300e3, lopen=160e-6))
                 for i in (0, 1, 2, 5, 7.5, 10, 12.5, 15)]
    # largest open-circuit inductance for soft switching at 0 A; x = lopen * fsw (ohm)
    for tag, fet, xs, dts in (("lm280", {}, (32, 36, 40, 44), (200, 250, 300)),
                              ("lm600", small, (48, 54, 60, 66), (150, 200, 250))):
        s[tag] = [case(fsw=f * k, lopen=x / (f * k), iload=0, dtp=d * 1e-9, tsim=1.0e-3, **fet)
                  for f in (200, 300) for d in dts for x in xs]
    # bus / output corners at 0 A (380 V with 6.5 V is the worst for the primary)
    s["lmcorner"] = [case(fsw=200e3, lopen=x / 200e3, iload=0, dtp=d, vdc=v, vref=o, tsim=1.0e-3, **fet)
                     for fet, xs, d in (({}, (28, 32, 36, 40), 250e-9), (small, (40, 46, 52, 58), 200e-9))
                     for v, o in ((380, 6.5), (420, 6.3)) for x in xs]
    # soft switching from 0 A up: more gap at 64 T, or 1.14 mm-class gap (270 uH at 64 T) with 62 / 60 T
    s["lmload"] = [case(fsw=200e3, dtp=200e-9, iload=i, vdc=v, vref=o, tsim=1.5e-3, lopen=lo, nturns=n, lsc=ls, **small)
                   for lo, n, ls in ((190e-6, 32, 60e-6), (253e-6, 31, 56.3e-6), (237e-6, 30, 52.7e-6))
                   for v, o, i in ((400, 6.4, 0), (400, 6.4, 2), (400, 6.4, 5), (400, 6.4, 15), (380, 6.5, 0),
                                   (380, 6.5, 2), (380, 6.5, 15), (420, 6.3, 0), (420, 6.3, 15))]
    # proposed DAB with the on-resistances of the Infineon models at 100 C, for the LLC comparison (spice_llc.py)
    s["final"] = [case(fsw=200e3, dtp=200e-9, iload=i, vdc=v, vref=o, lopen=215e-6, nturns=30, lsc=52.7e-6,
                       cscale=SMALL, rdsp=0.86, rdss=1.3e-3)
                  for v, o, i in ((400, 6.4, 0), (400, 6.4, 2), (400, 6.4, 5), (400, 6.4, 10), (400, 6.4, 15),
                                  (380, 6.5, 0), (380, 6.5, 15))]
    # 20 A into a nearly shorted output (cold filaments) with the phase shift in control
    s["cold"] = [case(fsw=f * k, dtp=200e-9, iload=20, vref=o, lopen=215e-6, nturns=30, lsc=52.7e-6, tsim=1.0e-3,
                      cscale=SMALL, rdsp=0.86, rdss=1.3e-3) for f in (200, 400) for o in (0.6, 1.2, 3.0, 6.4)]
    return s


def write_cases(path, cases):
    path.write_text("".join(" ".join("%.9e" % c[k] for k in IN) + "\n" for c in cases))


def read_results(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        v = [float(x) for x in line.split()]
        rows.append(dict(zip(IN + RES, v)))
    return rows


def run(jobs, argv=()):
    """jobs: {name: (cases, mode)}; returns {name: rows}. Waveforms land in out/run/<name>_wave.dat."""
    from vunit import VUnit
    os.environ.setdefault("VUNIT_SIMULATOR", "nvc")
    RUN.mkdir(parents=True, exist_ok=True)
    vu = VUnit.from_argv(argv=["--output-path", str(OUT / "vunit_out"), "-p", str(JOBS), *argv])
    vu.add_vhdl_builtins()
    ode = vu.add_library("ode")
    for f in ("write_pkg.vhd", "ode_solvers/real_vector_pkg.vhd", "ode_solvers/linalg_pkg.vhd",
              "ode_solvers/ode_pkg.vhd"):
        ode.add_source_files(ODE / f)
    lib = vu.add_library("heater")
    lib.add_source_files(HERE / "heater_dab_pkg.vhd")
    lib.add_source_files(HERE / "heater_dab_tb.vhd")
    tb = lib.test_bench("heater_dab_tb")
    parts = {}
    for name, (cases, mode) in jobs.items():
        n = 1 if mode else -(-len(cases) // 24)
        parts[name] = n
        for i in range(n):
            stem = RUN / (name if mode else "%s_%d" % (name, i))
            write_cases(stem.with_suffix(".txt"), cases[i::n])
            tb.add_config("%s_%d" % (name, i), generics=dict(
                g_cases=str(stem.with_suffix(".txt")), g_out=str(stem), g_mode=mode))
    try:
        vu.main()
    except SystemExit as e:
        if e.code:
            raise
    res = {}
    for name, (cases, mode) in jobs.items():
        n = parts[name]
        rows = [None] * len(cases)
        for i in range(n):
            rows[i::n] = read_results(RUN / ((name if mode else "%s_%d" % (name, i)) + ".dat"))
        res[name] = rows
        with open(OUT / (name + ".csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, IN + RES)
            w.writeheader()
            w.writerows({k: "%.6g" % v for k, v in r.items()} for r in rows)
    return res


def waveform_jobs():
    """One operating point each: mode 1 = last two periods, mode 2 = load step 0 -> 15 -> 0 A."""
    o = dict(fsw=300e3, dtp=200e-9, cscale=SMALL, rdsp=0.95)
    return {"wave": ([case(**o)], 1), "step": ([case(tsim=5e-3, **o)], 2)}


if __name__ == "__main__":
    if not (ODE / "ode_solvers/ode_pkg.vhd").exists():
        raise SystemExit("git submodule update --init simulation/hVHDL_ode")
    jobs = {n: (c, 0) for n, c in studies().items()}
    jobs.update(waveform_jobs())
    run({n: jobs[n] for n in (sys.argv[1:] or jobs)})
