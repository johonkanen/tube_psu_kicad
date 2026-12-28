#!/usr/bin/env python3
"""Mains zero crossing with the whole mains filter and the earth path: does the 400 V jump of the bus overload chokes, C82 or the earth wire?

    python3 simulation/pfc_fc/zero_crossing_earth.py [--limits]      --limits: timing error of the zero crossing, moment of a restart

Model: fc_pfc.c with net=1 (CM1, CM4, C38, C86, C117, C64, C66, DB1, Y capacitors C81 C82 C84 C85 C65, stray capacitance from primary GND to earth, artificial mains
network, relay R27 bridged). Not in it: capacitance of the fast switch node to earth, ringing of tracks, saturation of the chokes. At 300 kHz, 33 uH, 80 ns dead time."""
import sys

import numpy as np

sys.dont_write_bytecode = True
from switching_study import pmap, thd  # noqa: E402

BASE = dict(net=1, fsw=300e3, C1=.33e-6, C2=.33e-6, td=80e-9, idt=1., ihold=1.2, fci=6e3, fsens=50e3, tadc=16e-6, cm=.004, itrip=7., vtrip=165., ftrip=200e3,
            tdel=.7e-6, tend=.1, settle=.06, log_every=10, pload0=350., pload1=350.)
load = lambda p, **k: dict(pload0=p, pload1=p, **k)  # noqa: E731
CASES = [(f"{p:.0f} W", load(p)) for p in (50., 130., 350., 540.)] + [("350 W, plug turned", dict(plug=1)), ("350 W, 253 V", dict(vpk=357.8)), ("540 W, 207 V", load(540., vpk=292.7))] + \
    [(f"stray capacitance {c * 1e9:g} nF", dict(Cpar=c)) for c in (.1e-9, 2e-9, 5e-9)] + [("C82 10 nF", dict(Cy=10e-9))] + \
    [(f"chokes {l * 1e3:g} mH", dict(Lcm=l)) for l in (3e-3, 11e-3)] + [(f"choke loss {r / 1e3:g} kohm", dict(Rp=r)) for r in (3e3, 50e3)] + \
    [(f"PLL {d / np.pi * 1e4:+.0f} us", dict(dph=d)) for d in (-.05, -.02, -.01, .01, .02, .05)] + \
    [("20 ms dip, restart", dict(tdip0=.065, tdip1=.085, tstep=.065, pload1=100., tend=.12))] + \
    [("HARD, 50 W", load(50., hard=1)), ("HARD, 130 W", load(130., hard=1)), ("HARD, 350 W", dict(hard=1)), ("HARD, 540 W", load(540., hard=1))]


def earth_52(vpk=325.3, cpar=500e-12):
    """5.2: GND follows the more negative line; quasi-static earth current, live on the inductor line"""
    t = np.linspace(0, .02, 40001)
    v = vpk * np.sin(100 * np.pi * t)
    i = np.gradient(4.4e-9 * v + (2.2e-9 + cpar) * np.minimum(0, v), t)
    return abs(i).max() * 1e3, np.sqrt((i ** 2).mean()) * 1e3


def lisn(w, t0):
    """common-mode voltage at the mains terminals, highest line from 150 kHz up, 9 kHz wide Gaussian window centred on t0 [dBuV rms]"""
    dt = w["t"][1] - w["t"][0]
    m = abs(w["t"] - t0) < 3e-4
    x = (w["n1"][m] + w["n2"][m]) / 2
    x = x - x.mean()
    g = np.exp(-.5 * (np.linspace(-1, 1, len(x)) * 3e-4 / 4.2e-5) ** 2)       # 9 kHz at -6 dB
    a, f = abs(np.fft.rfft(x * g)) * 2 / g.sum() / 2 ** .5, np.fft.rfftfreq(len(x), dt)
    k = np.argmax(np.where((f > 150e3) & (f < 2e6), a, 0))
    return 20 * np.log10(a[k] * 1e6), f[k] / 1e3


if __name__ == "__main__":
    if "--limits" in sys.argv:
        us = (-100, -64, -48, -32, 0, 24, 32, 40, 48, 64)
        for n, k in (("350 W, 230 V", {}), ("540 W, 207 V", load(540., vpk=292.7))):
            print(f"highest current [A], trip 7 A, {n}: " + ", ".join(f"{u:+d} us {r['ipk']:.1f}{' TRIP' if r['ttrip'] > 0 else ''}" for u, (_, r) in zip(us, pmap([{**BASE, **k, "dph": u * 1e-6 * 100 * np.pi} for u in us]))))
        # restart 3 ms after the mains returns: first switching of the slow leg while AC2 floats between C64 and C66
        ends = (.0774, .0785, .080, .082, .084)
        for e, (w, r) in zip(ends, pmap([{**BASE, "tdip0": .065, "tdip1": e, "tstep": .065, "pload1": 100., "tend": .1} for e in ends])):
            m = (w["t"] > e + 2.9e-3) & (w["t"] < e + 5e-3)
            on = m & (w["mode"] == 1)
            k = np.argmax(on)
            print(f"restart at {np.degrees(100 * np.pi * w['t'][k]) % 180:3.0f} deg of the half cycle: step of the slow leg {r['vnj']:.0f} V, earth current {1e3 * abs(w['ipe'][m]).max():.0f} mA, i {abs(w['i'][m]).max():.1f} A")
        sys.exit()
    print("5.2, dual boost: earth current %.1f mA peak, %.2f mA rms" % earth_52())
    print(f"{'5.3':26s}{'earth mA pk':>12s}{'rms':>6s}{'choke mA pk':>12s}{'GND to earth V':>16s}{'slow leg step V':>16s}{'i peak A':>9s}{'THD %':>7s}   CM at the mains, 150 kHz up")
    for (n, _), (w, r) in zip(CASES, pmap([{**BASE, **k} for _, k in CASES])):
        m = w["t"] > .06
        pk = lambda c: 1e3 * abs(w[c][m]).max()  # noqa: E731
        if r["ttrip"] > 0:
            print(f"{n:26s}  overcurrent trip after {r['ttrip'] * 1e3:.1f} ms, {np.abs(w['i']).max():.1f} A, slow leg step {r['vnj']:.0f} V")
            continue
        db, f = max(lisn(w, .07 + d) for d in np.arange(-4e-4, 4.1e-4, 4e-5)) if "dip" not in n else (0, 0)
        print(f"{n:26s}{pk('ipe'):12.1f}{1e3 * w['ipe'][m].std():6.2f}{max(pk('icm1'), pk('icm2')):12.1f}{w['vgnd'][m].min():10.0f}…{w['vgnd'][m].max():3.0f}{r['vnj']:14.0f}{r['ipk']:11.1f}{thd(w, .06)[1]:8.1f}   {db:.0f} dBuV at {f:.0f} kHz")
