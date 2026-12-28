#!/usr/bin/env python3
"""Heater DAB in ngspice with the Infineon FET models (fet_models.py), 100 C, real gate networks.
Open loop into a fixed output voltage; the phase is solved (secant) for the wanted output current.

    python3 simulation/heater_dab/spice_vendor.py            # all cases, 4 ngspice at a time (see JOBS)
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fet_models as F

OUT = Path(__file__).resolve().parent / "out"
JOBS = 4
TEMP = 100
BASE = dict(fet="IPD60R600P7S", fsw=200e3, lopen=237e-6, lsc=52.7e-6, n=30.0, vdc=400.0, vo=6.4, io=0.0,
            dtp=200e-9, dts=50e-9, cs=0.3e-6, phi=8.0)


def deck(c, phi, periods=14, meas=10, package_l=True, opts="method=gear reltol=5e-3"):
    T = 1 / c["fsw"]
    k = math.sqrt(1 - c["lsc"] / c["lopen"])
    lm, lk = k * c["lopen"], (1 - k) * c["lopen"]
    n, t0, ph, e = c["n"], 0.25 * T, phi / 360 * T, 5e-9

    def on(start, dt, v, first):
        """gate high from start+dt to start+T/2; first: this switch conducts from t = 0"""
        if first:
            return "PULSE(%g 0 %g %g %g %g %g)" % (v, start - e / 2, e, e, T / 2 + dt - e, T)
        return "PULSE(0 %g %g %g %g %g %g)" % (v, start + dt - e / 2, e, e, T / 2 - dt - e, T)

    def fet(name, model, d, s, wave, ron, roff):
        return (f"Vg{name} c{name} {s} {wave}\nRon{name} c{name} g{name} {ron}\n"
                f"Dof{name} g{name} o{name} DGATE\nRof{name} o{name} c{name} {roff}\n"
                f"X{name} {d} g{name} {s} {model}_L1\n")

    tend = t0 + periods * T
    t1 = tend - meas * T
    sec = "BSC010N04LS"
    p = "* heater DAB, vendor FETs\n" + F.subckts(F.P7, [c["fet"] + "_L1"], TEMP, package_l) + F.subckts(F.OM5, [sec + "_L1"], TEMP, package_l)
    p += f""".temp {TEMP}
.model DGATE D(IS=1e-7 N=1 RS=0.5 CJO=30p)
Vdc dc 0 PWL(0 0 100n {c['vdc']})
{fet('H', c['fet'], 'dc', 'sw', on(t0, c['dtp'], 14, False), 10, 3.3)}{fet('L', c['fet'], 'sw', '0', on(t0, c['dtp'], 15, True), 10, 3.3)}Cw sw 0 30p
Vi1 sw a 0
Rwp a b 0.5
L1 b m {lk:g}
Lm m ret {lm:g}
L2 m p2 {lk:g}
Cs ret 0 {c['cs']:g} IC={c['vdc'] / 2}
Vsn p2 p3 0
Et p3 ret sa sb {n}
Ft sb sa Vsn {n}
Vis sa sx 0
Rws sx s1 5m
Rgs sb 0 1e6
{fet('A', sec, 'vo', 's1', on(t0 + ph, c['dts'], 6.3, False), 2, 1)}{fet('B', sec, 's1', '0', on(t0 + ph, c['dts'], 6.3, True), 2, 1)}{fet('C', sec, 'vo', 'sb', on(t0 + ph, c['dts'], 6.3, True), 2, 1)}{fet('D', sec, 'sb', '0', on(t0 + ph, c['dts'], 6.3, False), 2, 1)}Vo vo 0 PWL(0 0 100n {c['vo']})
Bvd vds 0 V=v(dc)-v(sw)
Bpi pin 0 V=-i(Vdc)*{c['vdc']}
.options {opts} abstol=1e-6 vntol=1e-4 rshunt=1e9 cshunt=1e-13 itl4=100
.tran 10n {tend:g} {t1:g} 10n UIC
.meas tran io AVG i(Vo) from={t1:g} to={tend:g}
.meas tran pin AVG v(pin) from={t1:g} to={tend:g}
.meas tran i1rms RMS i(Vi1) from={t1:g} to={tend:g}
.meas tran i1pk MAX i(Vi1) from={t1:g} to={tend:g}
"""
    # Vds of the switch about to turn on, at its gate command, over the last 4 periods
    for j in range(4):
        a = tend - (4 - j) * T + 0 * t0
        base = t0 + round((a - t0) / T) * T
        p += ".meas tran vh%d FIND v(vds) AT=%g\n" % (j, base + c["dtp"])
        p += ".meas tran vl%d FIND v(sw) AT=%g\n" % (j, base + T / 2 + c["dtp"])
    return p + ".end\n"


def run(c, phi):
    # the CoolMOS core sometimes stops with "timestep too small": then a slower, more robust setting
    for kw in ({}, dict(opts="method=gear reltol=3e-3"), dict(opts="method=trap reltol=1e-3", package_l=False)):
        m = F.ngspice(deck(c, phi, **kw), timeout=110)
        if "vl3" in m:
            break
    else:
        raise RuntimeError("no convergence at phi %g: %s" % (phi, c))
    v = [m[x + str(j)] for x in ("vh", "vl") for j in range(4)]
    return dict(phi=phi, v_on_all=v, io=m["io"], loss=m["pin"] - m["io"] * c["vo"], v_on=max(v), i1rms=m["i1rms"], i1pk=m["i1pk"])


def solve(c, tol=0.25, tries=9):
    """Bracket the wanted current in 0.5 degree steps, then false position with halving (near 0 A the
    current can change 5 A per degree, a plain secant overshoots)."""
    hist = [run(c, c["phi"])]
    step = 0.5 if c["io"] < 1 else 1.0
    while abs(hist[-1]["io"] - c["io"]) > tol and len(hist) < tries:
        lo = max((r for r in hist if r["io"] < c["io"]), key=lambda r: r["io"], default=None)
        hi = min((r for r in hist if r["io"] > c["io"]), key=lambda r: r["io"], default=None)
        if lo and hi:
            x = (c["io"] - lo["io"]) / (hi["io"] - lo["io"])
            phi = lo["phi"] + min(0.8, max(0.2, x)) * (hi["phi"] - lo["phi"])
        else:
            phi = (lo["phi"] + step) if lo else (hi["phi"] - step)
            step *= 1.6
        hist.append(run(c, phi))
    r = min(hist, key=lambda r: abs(r["io"] - c["io"]))
    r["solved"] = abs(r["io"] - c["io"]) <= tol
    return r


T64 = dict(n=32.0, lsc=60e-6)
CASES = {
    "60T 237uH 400/6.4  0A": dict(phi=7.2),
    "60T 237uH 380/6.5  0A": dict(vdc=380.0, vo=6.5, phi=11.0),
    "60T 237uH 400/6.4 15A": dict(io=15.0, phi=16.4),
    "64T 190uH 400/6.4  0A": dict(T64, lopen=190e-6, phi=8.8),
    "64T 190uH 380/6.5  0A": dict(T64, lopen=190e-6, vdc=380.0, vo=6.5, phi=12.8),
    "64T 270uH 400/6.4  0A": dict(T64, lopen=270e-6, phi=12.0),
    "64T 320uH 400/6.4  0A": dict(T64, lopen=320e-6, phi=14.8),
    "64T 160uH 280m 250ns 380/6.5 0A": dict(T64, fet="IPD60R280P7S", lopen=160e-6, dtp=250e-9, vdc=380.0, vo=6.5, phi=17.4),
    # about 10 % below the hVHDL_ode limits
    "margin 60T 215uH 380/6.5  0A": dict(lopen=215e-6, vdc=380.0, vo=6.5, phi=10.3),
    "margin 64T 170uH 380/6.5  0A": dict(T64, lopen=170e-6, vdc=380.0, vo=6.5, phi=11.8),
    "margin 64T 240uH 400/6.4  0A": dict(T64, lopen=240e-6, phi=10.6),
    "margin 64T 140uH 280m 250ns 380/6.5 0A": dict(T64, fet="IPD60R280P7S", lopen=140e-6, dtp=250e-9, vdc=380.0,
                                                    vo=6.5, phi=16.5),
}

if __name__ == "__main__":
    pick = {k: v for k, v in CASES.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
    f = OUT / "spice_vendor.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    with ThreadPoolExecutor(JOBS) as ex:
        todo = {ex.submit(solve, {**BASE, **o}): k for k, o in pick.items()}
        for t in as_completed(todo):
            k, r = todo[t], t.result()
            res[k] = r
            f.write_text(json.dumps(res, indent=1) + "\n")
            print("%-32s phi %5.2f  Io %6.2f%s  Vds at turn-on %4.0f V  loss %5.2f W  I1 %.2f/%.2f A" % (
                k, r["phi"], r["io"], "" if r["solved"] else " (NOT SOLVED)", r["v_on"], r["loss"], r["i1rms"],
                r["i1pk"]), flush=True)
