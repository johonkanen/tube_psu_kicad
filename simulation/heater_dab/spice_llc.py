#!/usr/bin/env python3
"""The present heater LLC under the assumptions of spice_vendor.py (100 C on-resistances, 0.5 ohm + 5 mohm
windings, bus input minus output), for a loss comparison with the DAB. Primary FET: switch + body diode + the
charge curve of check_ngspice.py, which has the Co(tr) and Co(er) of the Infineon model (that model itself does not
converge in this circuit).
Centre-tapped rectifier: ideal synchronous rectifiers (on exactly while they conduct) with RDS(on) = rsr, which
favours the LLC. The frequency is solved for the wanted output current."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fet_models as F
from check_ngspice import C0, CHV, V0
from spice_vendor import JOBS

OUT = Path(__file__).resolve().parent / "out"
BASE = dict(rdsp=0.38, qscale=1.0, lopen=320e-6, lsc=60e-6, n=32.0, cr=13.2e-9, vdc=400.0, vo=6.4, io=15.0,
            dtp=250e-9, rsr=19.5e-3, f0=165e3, periods=200)


def deck(c, f, meas=40, opts="method=gear reltol=1e-3", csn=0.0):
    T, e = 1 / f, 5e-9
    k = math.sqrt(1 - c["lsc"] / c["lopen"])
    lm, lk, n, t0 = k * c["lopen"], (1 - k) * c["lopen"], c["n"], 0.25 * T
    tend = t0 + c["periods"] * T
    t1 = tend - meas * T

    def fet(name, d, s, wave):
        v, q = "v(%s,%s)" % (d, s), c["qscale"]
        return (f"Vg{name} g{name} 0 {wave}\nS{name} {d} {s} g{name} 0 SWP\nD{name} {s} {d} DBP\n"
                f"C{name} {d} {s} Q='{q * CHV:g}*{v}+{q * C0 * V0:g}*(1-exp(-max({v},0)/{V0:g}))'\n")
    hi = "PULSE(0 1 %g %g %g %g %g)" % (t0 + c["dtp"] - e / 2, e, e, T / 2 - c["dtp"] - e, T)
    lo = "PULSE(1 0 %g %g %g %g %g)" % (t0 - e / 2, e, e, T / 2 + c["dtp"] - e, T)
    p = f"""* heater LLC
.model SWP SW(Ron={c['rdsp']} Roff=1e8 Vt=0.5 Vh=0)
.model DBP D(IS=4e-16 RS=1m)
.model DSR D(IS=1e-3 N=0.05 CJO=2n RS={c['rsr']})
Vdc dc 0 {c['vdc']}
{fet('H', 'dc', 'sw', hi)}{fet('L', 'sw', '0', lo)}Cw sw 0 30p
Vi1 sw a 0
Rwp a b 0.5
L1 b m {lk:g}
Lm m ret {lm:g}
L2 m p2 {lk:g}
Cr ret 0 {c['cr']:g} IC={c['vdc'] / 2}
Vs1 p2 p3 0
* ideal transformer, halves 1 and 2 : v(s2) = -v(w), n*i(primary) = i1 - i2
Ep p3 ret w 0 {n}
Fp 0 w Vs1 {n}
E2 q2 0 w 0 -1
Vs2 q2 s2 0
F2 0 w Vs2 1
Rw1 w r1 5m
Rw2 s2 r2 5m
{'Csn w 0 %g' % csn if csn else '*'}
D1 r1 vo DSR
D2 r2 vo DSR
Vo vo 0 {c['vo']}
Bvd vds 0 V=v(dc)-v(sw)
Bpi pin 0 V=-i(Vdc)*{c['vdc']}
.options {opts} abstol=1e-6 vntol=1e-4 rshunt=1e9
.tran 10n {tend:g} {t1:g} 10n UIC
.meas tran io AVG i(Vo) from={t1:g} to={tend:g}
.meas tran pin AVG v(pin) from={t1:g} to={tend:g}
.meas tran i1rms RMS i(Vi1) from={t1:g} to={tend:g}
.meas tran i1pk MAX i(Vi1) from={t1:g} to={tend:g}
"""
    base = t0 + (c["periods"] - 3) * T
    for j in range(2):
        p += ".meas tran vh%d FIND v(vds) AT=%g\n.meas tran vl%d FIND v(sw) AT=%g\n" % (
            j, base + j * T + c["dtp"], j, base + (j + .5) * T + c["dtp"])
    return p + ".end\n"


def run(c, f):
    for kw in [dict(opts=o, csn=x) for x in (0, 5e-9, 20e-9) for o in ("method=gear reltol=1e-3", "method=trap reltol=1e-3",
                                                                        "method=gear reltol=3e-3")]:
        m = F.ngspice(deck(c, f, **kw), timeout=200)
        if "vl1" in m:
            v = [m[x + y] for x in ("vh", "vl") for y in "01"]
            return dict(f=f, io=m["io"], loss=m["pin"] - m["io"] * c["vo"], v_on=max(v), v_on_all=v,
                        i1rms=m["i1rms"], i1pk=m["i1pk"])
    raise RuntimeError("no convergence at %g" % f)


def solve(c, tol=0.1, tries=20):
    hist, step = [run(c, c["f0"])], 6e3
    while abs(hist[-1]["io"] - c["io"]) > tol and len(hist) < tries:
        lo = max((r for r in hist if r["io"] < c["io"]), key=lambda r: r["io"], default=None)
        hi = min((r for r in hist if r["io"] > c["io"]), key=lambda r: r["io"], default=None)
        if lo and hi:
            x = (c["io"] - lo["io"]) / (hi["io"] - lo["io"])
            f = lo["f"] + min(0.8, max(0.2, x)) * (hi["f"] - lo["f"])
        else:
            f = lo["f"] - step if lo else hi["f"] + step      # more current at lower frequency
            step *= 1.6
        hist.append(run(c, f))
    r = min(hist, key=lambda r: abs(r["io"] - c["io"]))
    r["solved"] = abs(r["io"] - c["io"]) <= tol
    return r


NEW = dict(rsr=1.3e-3)      # BSC010N04LS at 100 C, one in the current path
CASES = {}
for tag, o in (("now", {}), ("new SR", NEW)):
    for i, f in ((0, 185e3), (2, 185e3), (5, 183e3), (10, 181e3), (15, 178e3)):
        CASES["LLC %s %gA" % (tag, i)] = dict(o, io=float(i), f0=f)
    CASES["LLC %s 380/6.5 15A" % tag] = dict(o, vdc=380.0, vo=6.5, f0=160e3)

if __name__ == "__main__":
    pick = {k: v for k, v in CASES.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
    f = OUT / "spice_llc.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    with ThreadPoolExecutor(JOBS) as ex:
        todo = {ex.submit(solve, {**BASE, **o}): k for k, o in pick.items()}
        for t in as_completed(todo):
            k = todo[t]
            if t.exception():
                print(k, t.exception(), flush=True)
                continue
            r = t.result()
            res[k] = r
            f.write_text(json.dumps(res, indent=1) + "\n")
            print("%-24s f %5.1f kHz  Io %6.2f%s  Vds at turn-on %4.0f V  loss %5.2f W  I1 %.2f/%.2f A" % (
                k, r["f"] / 1e3, r["io"], "" if r["solved"] else " (NOT SOLVED)", r["v_on"], r["loss"], r["i1rms"],
                r["i1pk"]), flush=True)
