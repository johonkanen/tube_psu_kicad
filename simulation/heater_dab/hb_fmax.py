#!/usr/bin/env python3
"""How fast can the present LLC half bridge switch? Infineon IPD60R280P7S model (100 C), board gate network (10 ohm on,
3.3 ohm + diode off), 400 V, load = leakage + 13.2 nF into a voltage-clamped secondary (n*Vo, 0 = start-up).
Loss per FET = (bus input - load and winding loss)/2; gate power separately."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fet_models as F

OUT = Path(__file__).resolve().parent / "out"


def deck(f, dt, vdc=400.0, fet="IPD60R280P7S", opts="method=gear reltol=5e-3", pl=True, periods=30, meas=10, temp=100):
    T, e = 1 / f, 5e-9
    t0, tend = 0.25 * T, (0.25 + periods) * T
    t1 = tend - meas * T

    def q(n, d, s, wave):
        return (f"Vg{n} c{n} {s} {wave}\nRon{n} c{n} g{n} 10\nDof{n} g{n} o{n} DGATE\nRof{n} o{n} c{n} 3.3\n"
                f"X{n} {d} g{n} {s} {fet}_L1\n")
    hi = "PULSE(0 14 %.10g %g %g %.10g %.10g)" % (t0 + dt - e / 2, e, e, T / 2 - dt - e, T)
    lo = "PULSE(15 0 %.10g %g %g %.10g %.10g)" % (t0 - e / 2, e, e, T / 2 + dt - e, T)
    p = "* hb\n" + F.subckts(F.P7, [fet + "_L1"], temp, pl) + f""".temp {temp}
.model DGATE D(IS=1e-7 N=1 RS=0.5 CJO=30p)
Vdc dc 0 PWL(0 0 100n {vdc:g})
{q('H', 'dc', 'sw', hi)}{q('L', 'sw', '0', lo)}Cw sw 0 30p
Vi sw a 0
Rw a b 0.5
L1 b m 60u
Lm m r 260u
Rs m r 6
Cr r 0 13.2n IC={vdc / 2:g}
Bpi pin 0 V=-i(Vdc)*{vdc:g}
Bpl pl 0 V=v(sw)*i(Vi)
Bg pg 0 V=-i(VgH)*v(cH,sw)-i(VgL)*v(cL)
Bvd vds 0 V=v(dc)-v(sw)
.options {opts} abstol=1e-6 vntol=1e-4 rshunt=1e9 cshunt=1e-13 itl4=100
.tran 4n {tend:.10g} {t1:.10g} 4n UIC
"""
    for n, w in (("pin", "v(pin)"), ("pl", "v(pl)"), ("pg", "v(pg)")):
        p += f".meas tran {n} AVG {w} from={t1:.10g} to={tend:.10g}\n"
    p += f".meas tran irms RMS i(Vi) from={t1:.10g} to={tend:.10g}\n.meas tran ipk MAX i(Vi) from={t1:.10g} to={tend:.10g}\n"
    b = t0 + (periods - 3) * T
    p += ".meas tran vh0 FIND v(vds) AT=%.10g\n.meas tran vl0 FIND v(sw) AT=%.10g\n" % (b + dt, b + T / 2 + dt)
    return p + ".end\n"


def run(f, dt, vdc=400.0):
    for kw in ({}, dict(opts="method=gear reltol=3e-3"), dict(opts="method=trap reltol=3e-3", pl=False),
               dict(opts="method=trap reltol=1e-3", pl=False)):
        try:
            m = F.ngspice(deck(f, dt, vdc, **kw), timeout=45)
        except Exception:
            continue
        if "vl0" in m:
            return m
    return None


if __name__ == "__main__":
    jobs = [(f * 1e3, d * 1e-9, v) for f, d, v in (
        (400, 250, 400.), (640, 250, 400.), (640, 200, 400.), (800, 200, 400.), (850, 250, 400.), (900, 200, 400.),
        (900, 250, 400.), (1000, 200, 400.), (1000, 250, 400.), (1200, 200, 400.),
        (400, 250, 320.), (500, 250, 320.), (600, 250, 320.), (700, 250, 320.), (800, 250, 320.), (700, 300, 320.),
        (800, 300, 320.), (900, 300, 320.))
        if not sys.argv[1:] or str(int(v)) in sys.argv[1:]]
    f = OUT / "hb_fmax.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    with ThreadPoolExecutor(6) as ex:
        for (f, d, v), m in zip(jobs, ex.map(lambda a: run(*a), jobs)):
            k = "%.0f V %.0f kHz %.0f ns" % (v, f / 1e3, d * 1e9)
            if not m:
                print(k, "no convergence")
                continue
            res[k] = m
            print("%-22s I %.2f/%.2f A  Vds at turn-on %4.0f/%4.0f V  loss per FET %5.2f W  gate %.2f W per FET" % (
                k, m["irms"], m["ipk"], m["vh0"], m["vl0"], (m["pin"] - m["pl"]) / 2, m["pg"] / 2), flush=True)
    (OUT / "hb_fmax.json").write_text(json.dumps(res, indent=1) + "\n")
