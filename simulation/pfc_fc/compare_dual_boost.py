#!/usr/bin/env python3
"""Losses of the 4-level flying-capacitor board against the dual boost of 5.2, without the inductors.

    python3 simulation/pfc_fc/compare_dual_boost.py

Rough estimate, nothing measured. Dual boost: C2M0160120D at 15 V gate, C3D02060A, return through DB1, 200 uH, 140 kHz, hard switching;
low and high value for the assumed switching energy, switching time and warm Rds(on). FC board: fet_frequency_study.py (EPC2019, 300 kHz, 33 uH)
plus slow leg, balancing resistors and the supplies of the drivers."""
import sys

import numpy as np

sys.dont_write_bytecode = True
from fet_frequency_study import losses  # noqa: E402

V, F, L, VAC = 400., 140e3, 200e-6, 230.
th = (np.arange(4000) + .5) / 4000 * np.pi
ASSUMED = ((7e-6, 8e-9, .22), (14e-6, 20e-9, .32))      # low, high: capacitive energy at 400 V [J], switching time [s], warm Rds(on) [ohm]
R_BAL, P_SUPPLY = 100e3, 35e-3 * 5 + .2                 # 100k across each FET, R316 and R326 in series; five UCC33420 unloaded + driver load (assumed 0.2 W)


def dual_boost(P, eon, t, rds):
    v, i = 2 ** .5 * VAC * np.sin(th), 2 ** .5 * P / VAC * np.sin(th)
    d = 1 - v / V
    rip = v * d / (L * F)
    ccm = i > rip / 2
    ipk = np.where(ccm, i + rip / 2, np.sqrt(2 * i * v * (V - v) / V / (L * F)))
    ival, on = np.where(ccm, i - rip / 2, 0), np.where(ccm, d, ipk * L * F / v)
    diode = i * v / V
    p = dict(fet=np.mean(on * (ival ** 2 + ival * ipk + ipk ** 2) / 3) * rds, capacitive=F * np.mean(np.where(ccm, eon, eon * (v / V) ** 2)),
             overlap=F * .5 * V * np.mean((ival + ipk) * t), diode=np.mean(diode) * 1.1 + np.mean(diode ** 2) * .2, gate=F * 32e-9 * 15, bridge=.95 * np.mean(i))
    return p, np.where(ccm, rip, ipk).max()


def fc(P):
    x = losses("EPC2019", 300e3, 33e-6, P, VAC)
    # cells 1 and 2 hold a third of the bus across one resistor, cell 3 across two in series
    return dict(gan=float(x["total"]), slow_leg=(P / VAC) ** 2 * .085 + .15, balancing=2.5 * (V / 3) ** 2 / R_BAL, supplies=P_SUPPLY), float(x["ripple"])


if __name__ == "__main__":
    show = lambda d: ", ".join(f"{k} {v:.2f}" for k, v in d.items())  # noqa: E731
    for P in (130., 200., 350., 540.):
        (a, r), (b, _), (c, rc) = dual_boost(P, *ASSUMED[0]), dual_boost(P, *ASSUMED[1]), fc(P)
        print(f"{P:.0f} W: dual boost {sum(a.values()):.1f}-{sum(b.values()):.1f} W, ripple {r:.1f} A pp   |   FC board {sum(c.values()):.1f} W, ripple {rc:.1f} A pp")
        print(f"     low:  {show(a)}\n     high: {show(b)}\n     FC:   {show(c)}")
