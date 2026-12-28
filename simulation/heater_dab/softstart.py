#!/usr/bin/env python3
"""Soft start of the present LLC: on-time ramp at fixed frequency, then a frequency ramp (ngspice, pulse by pulse).
320 V bus, 3000 uF, cold filaments (hot/7), rectifiers = body diodes only (their driver has no supply below 4.5 V),
high-side pulses missing for the first `boot` periods (bootstrap charging). Primary FET as in spice_llc.py."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fet_models as F
from spice_llc import BASE, C0, CHV, V0
from spice_startup import COUT, ESR, RCOLD

OUT = Path(__file__).resolve().parent / "out"
DT = 250e-9


def schedule(ton0, t_on, hold, f0=400e3, f1=None, t_f=0.0, tail=0.0, boot=10):
    """[(period start, period, on-time, high side enabled)]"""
    t, k, out = 0.2e-6, 0, []
    end = t_on + hold + t_f + tail
    while t < end:
        f = f0
        if f1 and t > t_on + hold:
            f = f0 + (f1 - f0) * min(1.0, (t - t_on - hold) / t_f)
        T = 1 / f
        full = T / 2 - DT
        w = full if t_on == 0 else min(full, ton0 + (1 / f0 / 2 - DT - ton0) * t / t_on)
        out.append((t, T, w, k >= boot))
        t += T
        k += 1
    return out, end


def pwl(edges):
    e, p = 5e-9, ["0 0"]
    for a, b in edges:
        p += ["%.10g 0" % (a - e / 2), "%.10g 1" % (a + e / 2), "%.10g 1" % (b - e / 2), "%.10g 0" % (b + e / 2)]
    return "PWL(" + "\n+ ".join(" ".join(p[i:i + 8]) for i in range(0, len(p), 8)) + ")"


def deck(sch, end, vdc, windows, opts, csn, c=BASE):
    k = math.sqrt(1 - c["lsc"] / c["lopen"])
    lm, lk, n = k * c["lopen"], (1 - k) * c["lopen"], c["n"]
    hs = pwl([(t + T / 4 - w / 2, t + T / 4 + w / 2) for t, T, w, h in sch if h])
    ls = pwl([(t + 3 * T / 4 - w / 2, t + 3 * T / 4 + w / 2) for t, T, w, h in sch])

    def fet(name, d, s, wave):
        v = "v(%s,%s)" % (d, s)
        return (f"Vg{name} g{name} 0 {wave}\nV{name}i {d} {d}{name} 0\nS{name} {d}{name} {s} g{name} 0 SWP\nD{name} {s} {d} DBP\n"
                f"C{name} {d} {s} Q='{CHV:g}*{v}+{C0 * V0:g}*(1-exp(-max({v},0)/{V0:g}))'\n")
    p = f"""* LLC soft start
.model SWP SW(Ron={c['rdsp']} Roff=1e7 Vt=0.5 Vh=0)
.model DBP D(IS=4e-16 RS=1m)
.model DSR D(IS={30 * math.exp(-0.75 / 0.02585):.3e} RS=1m CJO=1n)
Vdc dc 0 {vdc}
{fet('H', 'dc', 'sw', hs)}{fet('L', 'sw', '0', ls)}Cw sw 0 30p IC={vdc / 2}
Vi1 sw a 0
Rwp a b 0.5
L1 b m {lk:g}
Lm m ret {lm:g}
L2 m p2 {lk:g}
Cr ret 0 {c['cr']:g} IC={vdc / 2}
Vs1 p2 p3 0
Ep p3 ret w 0 {n}
Fp 0 w Vs1 {n}
E2 q2 0 w 0 -1
Vs2 q2 s2 0
F2 0 w Vs2 1
Rw1 w r1 5m
Rw2 s2 r2 5m
Csn w 0 {csn:g}
D1 r1 out DSR
D2 r2 out DSR
Vq out vo 0
Co vo ce {COUT} IC=0
Re ce 0 {ESR}
Rh vo 0 {RCOLD:g}
Bfl fl 0 V=-i(Vdc)*{vdc}-v(sw)*i(Vi1)
.options {opts} abstol=1e-6 vntol=1e-4 rshunt=1e9
.tran 20n {end:g} 0 20n UIC
"""
    for j, (a, b) in enumerate(windows):
        for nm, what in (("p", "MAX i(Vi1)"), ("m", "MIN i(Vi1)"), ("s", "MAX i(Vq)"), ("a", "AVG i(Vq)"),
                         ("o", "AVG v(vo)"), ("l", "AVG v(fl)")):
            p += f".meas tran {nm}{j} {what} from={a:.8g} to={b:.8g}\n"
        # Vds of the low-side FET just before a turn-on in the middle of the window
        t, T, w, h = min(sch, key=lambda q: abs(q[0] - (a + b) / 2))
        p += f".meas tran v{j} FIND v(sw) AT={t + 3 * T / 4 - w / 2 - 4e-9:.10g}\n"
    return p + ".end\n"


def run(name, kw, vdc=320.0, nwin=8):
    sch, end = schedule(**kw)
    first = 25e-6
    w = [(0, first)] + [(first + (end - first) * i / nwin, first + (end - first) * (i + 1) / nwin) for i in range(nwin)]
    for csn in (5e-9, 20e-9):
        for o in ("method=gear reltol=2e-3", "method=trap reltol=1e-3", "method=gear reltol=5e-3"):
            m = F.ngspice(deck(sch, end, vdc, w, o, csn), timeout=100)
            if "l%d" % nwin in m:
                rows = []
                for j, (a, b) in enumerate(w):
                    q = min(sch, key=lambda x: abs(x[0] - (a + b) / 2))
                    rows.append(dict(t0=a * 1e3, t1=b * 1e3, f=1e-3 / q[1], ton=q[2] * 1e9, i1pk=max(m["p%d" % j], -m["m%d" % j]),
                                     isec=m["s%d" % j], iout=m["a%d" % j], vo=m["o%d" % j], pfet=m["l%d" % j] / 2,
                                     vds=m["v%d" % j]))
                return name, rows
    return name, None


CASES = {
    "full width at once, 400 kHz": dict(ton0=1e-6, t_on=0.0, hold=1e-3),
    "on-time 100 ns -> full in 2 ms, 400 kHz": dict(ton0=100e-9, t_on=2e-3, hold=0.4e-3),
    "on-time 300 ns -> full in 2 ms, 400 kHz": dict(ton0=300e-9, t_on=2e-3, hold=0.4e-3),
    "then 400 -> 200 kHz in 2 ms, filaments cold": dict(ton0=100e-9, t_on=0.5e-3, hold=0.2e-3, f1=200e3, t_f=2e-3,
                                                          tail=0.3e-3),
}

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(lambda kv: run(*kv), CASES.items()))
    (OUT / "softstart.json").write_text(json.dumps(res, indent=1) + "\n")
    for n, rows in res.items():
        print(n)
        for r in rows or []:
            print("  %4.2f-%4.2f ms  %3.0f kHz  on %4.0f ns | I1 pk %5.2f A  sec pk %4.0f A  out %5.1f A %4.2f V | "
                  "FET loss %4.1f W each, Vds before turn-on %4.0f V" % tuple(r[k] for k in (
                      "t0", "t1", "f", "ton", "i1pk", "isec", "iout", "vo", "pfet", "vds")))
        if not rows:
            print("  no convergence")
