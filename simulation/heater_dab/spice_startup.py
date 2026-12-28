#!/usr/bin/env python3
"""Start-up of the heater supply into empty output capacitors and cold filaments (ngspice, fixed frequency).

Both converters with the secondary rectifying (no phase control): body diodes until the output reaches 4.5 V, where
the driver, fed from the 6.3 V output, starts; or synchronous from the start (sr=True: driver on its own supply).
LLC: centre tap, 13.2 nF. DAB: full bridge (two devices in series), 300 nF. Primary as in spice_llc.py.
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fet_models as F
from spice_llc import BASE, deck

OUT = Path(__file__).resolve().parent / "out"
RHOT = 6.4 / 15
RCOLD = RHOT / 7            # J2_PINOUT.md: cold heaters 1/5 - 1/10 of the hot resistance
COUT, ESR = 3000e-6, 10e-3

LLC = dict(BASE, rsr=19.5e-3, ndev=1)
DAB = dict(BASE, rsr=1.3e-3, ndev=2, n=30.0, lopen=215e-6, lsc=52.7e-6, cr=300e-9, rdsp=0.86, qscale=149 / 280,
           dtp=200e-9)


def start_deck(c, f, sr, tstop, opts, csn):
    cc = dict(c, periods=int(tstop * f), rsr=c["rsr"] * c["ndev"])
    lines = deck(cc, f, opts=opts, csn=csn).splitlines()
    tend, k = tstop, c["ndev"]
    keep = [l for l in lines if not l.startswith((".meas", ".end", ".tran", "Vo vo", "D1 ", "D2 "))]
    von = 0.05 if sr else 4.5
    # body diode: 0.75 V at 30 A each; synchronous path through a switch closed by the output voltage
    keep += [f".model DBODY D(IS={30 * math.exp(-0.75 / 0.02585):.3e} N={k} RS=1m)",
             f".model SUV SW(Ron=1u Roff=1e4 Vt={von} Vh=0.02)",
             "Vq out vo 0",
             "D1 r1 out DBODY", "D2 r2 out DBODY", "D3 r1 u1 DSR", "D4 r2 u1 DSR",
             f"S5 u1 out {'one' if sr else 'vo'} 0 SUV", "Vone one 0 1",
             f"Co vo ce {COUT} IC=0", f"Re ce 0 {ESR}", f"Rh vo 0 {RCOLD:g}",
             f".tran 20n {tend:g} 0 20n UIC",
             ".meas tran i1pk MAX i(Vi1)", ".meas tran i1mn MIN i(Vi1)", ".meas tran isecpk MAX i(Vq)",
             f".meas tran iavg AVG i(Vq) from={0.8 * tend:g} to={tend:g}",
             f".meas tran voend AVG v(vo) from={0.8 * tend:g} to={tend:g}",
             f".meas tran i1rms RMS i(Vi1) from={0.8 * tend:g} to={tend:g}", ".end"]
    return "\n".join(keep) + "\n"


def run(c, f, sr, tstop=1.0e-3):
    for csn in (0, 5e-9, 20e-9):
        for o in ("method=gear reltol=1e-3", "method=trap reltol=1e-3", "method=gear reltol=3e-3"):
            m = F.ngspice(start_deck(c, f, sr, tstop, o, csn), timeout=100)
            if "i1rms" in m:
                m["i1pk"] = max(m["i1pk"], -m["i1mn"])
                return m
    raise RuntimeError("no convergence")


CASES = {"%s %3.0f kHz %s" % (n, f / 1e3, "driver powered" if sr else "body diodes  "): (c, f, sr)
         for n, c, fs in (("LLC", LLC, (180e3, 270e3, 400e3, 700e3)), ("DAB", DAB, (200e3, 400e3, 700e3)))
         for f in fs for sr in (False, True)}

if __name__ == "__main__":
    res = {}
    with ThreadPoolExecutor(4) as ex:
        todo = {ex.submit(run, *v): k for k, v in CASES.items()}
        for t in as_completed(todo):
            k = todo[t]
            if t.exception():
                print(k, t.exception())
                continue
            res[k] = t.result()
    (OUT / "spice_startup.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    for k, m in sorted(res.items()):
        print("%-28s I1 peak %5.2f A  secondary peak %4.0f A | after 1 ms: Vo %4.2f V  output %5.1f A  I1 %.2f A rms" % (
            k, m["i1pk"], m["isecpk"], m["voend"], m["iavg"], m["i1rms"]))
