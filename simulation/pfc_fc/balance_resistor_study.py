#!/usr/bin/env python3
"""One equal resistor across each of the six fast-leg FETs (owner's proposal 2026-12-27) instead of the EPC91107 divider.

A start-up with the gates off (ngspice), B balancing while switching without the active trim (fc_pfc.c), C loss,
D the circuit of 2026-12-29: R316 and R326 in series across CF2, with larger precharge and balancing resistors."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import precharge_check as pre
from switching_study import WORST, pmap

RS = (33e3, 39e3, 47e3, 56e3, 100e3)


def a():
    print("== A start-up at 253 V, gates off, 990k measuring inputs, +10 % capacitance as the last row of each: highest voltage per FET; DC+ / VCF1 / VCF2 and cell voltages at 0.8 s")
    cs = [(f"{'EPC divider' if r is None else f'6 x {r/1e3:.0f}k'}, {c} uF", (), f"{c}u", 1, 90, 358.0, 185, r) for r in (None, *RS) for c in (0.33, 0.66, 0.73)]
    with ThreadPoolExecutor(6) as ex:
        for n, t, v in ex.map(pre.run, cs):
            if t is None:
                print(n, "FAILED", v)
                continue
            m = v[t > t[-1] - 0.02].mean(0)
            print(f"   {n:22s}" + "".join(f"{x:5.0f}" for x in v[:, 1:7].max(0)) + f"   {m[0]:.0f} / {m[7]:.0f} / {m[8]:.0f}   cells {m[0]-m[7]:.0f} {m[7]-m[8]:.0f} {m[8]:.0f}")


def b():
    b0 = dict(fsw=300e3, C1=0.66e-6, C2=0.66e-6, fbal=0, tend=0.3, settle=0.25)
    print("== B 300 kHz, 0.66 uF, no active trim: deviation of VCF1 / VCF2 at the end, highest cell")
    ks, nm = [], []
    for r in (0.0, *RS, 10e3, 3.3e3):
        for n, k in (("540 W, 20 V off at the start, exact timing", dict(v10=286.7, v20=113.3)), ("540 W, 8 ns driver errors", WORST),
                     ("100 W, 8 ns driver errors", dict(pload0=100.0, pload1=100.0, **WORST))):
            ks.append({**b0, "Rsw": r, **k})
            nm.append((r, n))
    for (r, n), (_, q) in zip(nm, pmap(ks)):
        print(f"   {'none' if not r else f'{r/1e3:.1f}k':>6s}  {n:45s} {max(q['dev1'], q['dev2']):6.1f} V, cell {max(q['c1'], q['c2'], q['c3']):.0f} V")


def c():
    print("== C loss at 400 V: one of the two resistors of each cell always sees 133 V")
    for r in RS:
        w = 133.3 ** 2 / r
        print(f"   {r/1e3:5.0f}k: all six {3*w:.2f} W, one part {w/2:.2f} W on average, {w:.2f} W if its FET stays off; time constants with 0.66 uF {r*0.66e-6*1e3:.0f} and {r*0.22e-6*1e3:.0f} ms")


def d():
    print("== D 253 V, 0.73 uF, R316 + R326 in series: highest FET voltage with 333 uF of bus (both switch-on phases) / with 266 uF; loss at 400 V")
    r27, rb = (47, 100, 120), (47e3, 68e3, 82e3, 100e3, 120e3, 150e3)
    cs = [((a, b, k), (), "0.73u", 1, ph, 358.0, 185, b, 1, a, c) for a in r27 for b in rb for k, ph, c in ((0, 0, "333u"), (1, 90, "333u"), (2, 90, "266u"))]
    with ThreadPoolExecutor(8) as ex:
        m = {n: v[:, 1:7].max() for n, _, v in ex.map(pre.run, cs)}
    for b in rb:
        print(f"   {b/1e3:4.0f}k  {2.5*133.3**2/b:.2f} W " + "".join(f"   R27 {a}: {max(m[a, b, 0], m[a, b, 1]):.0f} / {m[a, b, 2]:.0f} V" for a in r27))


for x in sys.argv[1:] or "abcd":
    globals()[x]()
