#!/usr/bin/env python3
"""Power-up of the 4-level flying-capacitor leg with every gate off (ngspice): FET voltages while DC+ charges.

Mains 230 V -> R27 47R -> DB1 -> 328 uF, inductor from line to the leg's switch node, all six GaN FETs off (reverse
conduction = 1.7 V diode, Coss 160 pF, 10 Mohm). Cases: EPC91107 divider alone, and with TVS clamps across the FETs.
The other studies may add to a case: resistor across every FET, series=1 (R316 and R326 in series across CF2, not joined to SW), R27, bus capacitance.
"""
import subprocess, sys, os, tempfile
import numpy as np
from concurrent.futures import ThreadPoolExecutor

NETLIST = """* fc pfc precharge {name}
Vac l0 n SIN(0 {vpk} 50 0 0 {phase})
R27 l0 l {r27}
Cx l n 1u
Dp1 l dc dbr
Dp2 0 l dbr
Dp3 n dc dbr
Dp4 0 n dbr
Cbus dc 0 {cbus} IC=0
Rload dc 0 40k
Ls l sw 33u
Rls sw swx 0.05
* fast leg: dc -Q1H- c1p -Q2H- c2p -Q3H- swx -Q3L- c2n -Q2L- c1n -Q1L- 0
{fets}
Cf1 c1p c1n {cf} IC=0
Cf2 c2p c2n {cf} IC=0
R33 dc c1p {r33}
R30 c1p c2p {r30}
R31 c2p c2n {r31}
R32 c2n c1n {r32}
R36 c1n 0 {r36}
.model dbr D(IS=1e-9 N=1.8 RS=0.05 CJO=30p)
.model dgan D(IS=1e-12 N=2.6 RS=0.05)
.model dtvs D(IS=1e-12 N=1.5 RS=0.5 BV={bv} IBV=1m)
.options method=gear reltol=2e-3 abstol=1e-8 vntol=1e-3
.tran 20u {tstop} 0 20u UIC
.control
run
wrdata {out} v(dc) v(dc)-v(c1p) v(c1p)-v(c2p) v(c2p)-v(swx) v(swx)-v(c2n) v(c2n)-v(c1n) v(c1n) v(c1p)-v(c1n) v(c2p)-v(c2n) {itvs}
quit
.endc
.end
"""
NODES = [("Q1H", "dc", "c1p"), ("Q2H", "c1p", "c2p"), ("Q3H", "c2p", "swx"),
         ("Q3L", "swx", "c2n"), ("Q2L", "c2n", "c1n"), ("Q1L", "c1n", "0")]

def run(case):
    name, clamp, cf, k, phase, vpk, bv = case[:7]
    rsw = case[7] if len(case) > 7 else None                # equal resistor across every FET instead of the EPC divider
    f = []
    for q, d, s in NODES:
        f += [f"D{q} {s} {d} dgan", f"C{q} {d} {s} 160p", f"R{q} {d} {s} {rsw or 10e6}"]
        if len(case) > 7 and s in ("c1p", "c2p", "c1n", "c2n"):
            f.append(f"Rm{s} {s} 0 990k")                       # measuring inputs
        if q in clamp:
            f += [f"VT{q} {d} {d}{q} 0", f"DT{q} {s} {d}{q} dtvs"]
    if len(case) > 8 and case[8]:
        f = [x for x in f if not x.startswith(("RQ3H", "RQ3L"))] + [f"RQ3H c2p bal3 {rsw}", f"RQ3L bal3 c2n {rsw}"]
    r27, cbus = case[9:11] if len(case) > 9 else (47, "328u")
    itvs = "i(vtq1l)" if "Q1L" in clamp else "v(dc)*0"
    k = 1e6 if rsw else k
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "o.txt"); cir = os.path.join(t, "c.cir")
        open(cir, "w").write(NETLIST.format(name=name, fets="\n".join(f), itvs=itvs, cf=cf, r27=r27, cbus=cbus, phase=phase, vpk=vpk, bv=bv,
                                            r33=32.4e3*k, r30=36e3*k, r31=133e3*k, r32=105e3*k, r36=91e3*k,
                                            tstop=0.8, out=out))
        r = subprocess.run(["ngspice", "-b", cir], capture_output=True, text=True, timeout=55)
        if not os.path.exists(out):
            return name, None, r.stdout[-400:] + r.stderr[-400:]
        a = np.loadtxt(out)
    return name, a[:, 0], a[:, 1::2]

if __name__ == "__main__":
    pk = 325.0
    six = tuple(q[0] for q in NODES)
    outer = ("Q1H", "Q1L")
    hl = 358.0                          # 253 V high line
    # name, clamped FETs, flying capacitance (effective), divider scale, switch-on phase, mains peak, TVS breakdown
    cases = [("divider only, 2 uF, 230 V", (), "2u", 1, 0, pk, 175), ("divider only, 2 uF, 253 V", (), "2u", 1, 90, hl, 175),
             ("divider only, 1 uF, 253 V", (), "1u", 1, 90, hl, 175), ("divider only, 4.4 uF, 253 V", (), "4.4u", 1, 90, hl, 175),
             ("divider only, 15 uF (EPC size), 230 V", (), "15u", 1, 0, pk, 175),
             ("TVS 167 V (min) outer, 2 uF, 253 V", outer, "2u", 1, 90, hl, 167),
             ("TVS 185 V (max) outer, 2 uF, 253 V", outer, "2u", 1, 90, hl, 185),
             ("TVS 185 V (max) outer, 4.4 uF, 253 V", outer, "4.4u", 1, 90, hl, 185),
             ("TVS 185 V (max) outer, 1 uF, 253 V", outer, "1u", 1, 90, hl, 185),
             ("TVS 185 V (max) all six, 2 uF, 253 V", six, "2u", 1, 90, hl, 185)]
    print(f"{'case':42s}" + "".join(f"{q[0]:>6s}" for q in NODES) + "  (peak V)   DC+/CF1/CF2 at 0.8 s")
    with ThreadPoolExecutor(4) as ex:
        for name, t, v in ex.map(run, cases):
            if t is None:
                print(name, "FAILED", v); continue
            print(f"{name:42s}" + "".join(f"{x:6.0f}" for x in v[:, 1:7].max(0)) + f"      {v[-1,0]:.0f} / {v[-1,7]:.0f} / {v[-1,8]:.0f}"
                  + (f"   Q1L TVS {1e3*np.trapezoid(np.maximum(v[:, 9], 0) * v[:, 6], t):.0f} mJ, {v[:, 9].max():.2f} A" if v[:, 9].max() > 1e-3 else ""))
