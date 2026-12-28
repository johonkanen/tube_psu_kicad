#!/usr/bin/env python3
"""4-level (2 flying capacitors) against 5-level (3 flying capacitors): inductor, fast-leg loss, start-up stress.
EPC2019, 540 W, 230 V, 400 V. Loss model of fet_frequency_study.py; start-up as precharge_check.py with an evenly tapped
400k divider, gates off, 253 V mains, 2 uF per flying capacitor, 185 V clamps on the outer FETs (worst-case SMBJ150A)."""
import os, subprocess, tempfile
import numpy as np
import fet_frequency_study as s

def setcells(n):
    s.CELLS, s.VC = n, s.VBUS / n

def startup(n, clamp):
    """peak voltage on each FET, outermost first (high side, low side)"""
    hi = ["dc"] + [f"p{k}" for k in range(1, n)] + ["sw"]
    lo = ["0"] + [f"n{k}" for k in range(1, n)] + ["sw"]
    fets = [(hi[k], hi[k+1]) for k in range(n)] + [(lo[k+1], lo[k]) for k in range(n)]
    f = []
    for k, (d, src) in enumerate(fets):
        f += [f"D{k} {src} {d} dgan", f"C{k} {d} {src} 160p", f"R{k} {d} {src} 10meg"]
        if clamp and k in (0, n):
            f.append(f"DT{k} {src} {d} dtvs")
    f += [f"Cf{k} p{k} n{k} 2u IC=0" for k in range(1, n)]
    r = 400e3 / (2 * n)
    f += [f"Rh{k} {hi[k]} {hi[k+1]} {r}" for k in range(n-1)] + [f"Rl{k} {lo[k+1]} {lo[k]} {r}" for k in range(n-1)]
    f.append(f"Rm p{n-1} n{n-1} {2*r}")
    with tempfile.TemporaryDirectory() as t:
        out, cir = os.path.join(t, "o.txt"), os.path.join(t, "c.cir")
        meas = " ".join(f"v({d})-v({q})" if q != "0" else f"v({d})" for d, q in fets)
        open(cir, "w").write("* startup\nVac l0 n SIN(0 358 50 0 0 90)\nR27 l0 l 47\nCx l n 1u\n"
            "Dp1 l dc dbr\nDp2 0 l dbr\nDp3 n dc dbr\nDp4 0 n dbr\nCbus dc 0 328u IC=0\nRload dc 0 40k\nLs l swa 33u\nRls swa sw 0.05\n"
            + "\n".join(f) + "\n.model dbr D(IS=1e-9 N=1.8 RS=0.05 CJO=30p)\n.model dgan D(IS=1e-12 N=2.6 RS=0.05)\n"
            ".model dtvs D(IS=1e-12 N=1.5 RS=0.5 BV=185 IBV=1m)\n.options method=gear reltol=2e-3 abstol=1e-8 vntol=1e-3\n"
            f".tran 20u 0.8 0 20u UIC\n.control\nrun\nwrdata {out} {meas}\nquit\n.endc\n.end\n")
        r = subprocess.run(["ngspice", "-b", cir], capture_output=True, text=True, timeout=55)
        if not os.path.exists(out):
            raise SystemExit(r.stdout[-600:] + r.stderr[-600:])
        v = np.loadtxt(out)[:, 1::2].max(0)
    return v

if __name__ == "__main__":
    print("levels fsw   ripple-f  L for 1.1 App  fast leg 540 W / 200 W  per FET  dVcf at 2 uF")
    for n in (3, 4):
        setcells(n)
        for f in (200e3, 300e3, 400e3, 500e3):
            L = s.VBUS / (4 * n**2 * f * 1.12)
            a, b = (s.losses("EPC2019", f, L, p)["total"] for p in (540, 200))
            print(f"{n+1:4d} {f/1e3:6.0f}k {n*f/1e3:7.0f}k {L*1e6:9.1f} uH {a:12.2f} / {b:.2f} W {a/(2*n):10.2f} W {s.cfly_ripple(f, 2e-6):8.1f} V")
    for n in (3, 4):
        for c in (False, True):
            v = startup(n, c)
            print(f"{n+1}-level start-up, clamps {'on ' if c else 'off'}: high side", np.round(v[:n]).astype(int), "low side", np.round(v[n:]).astype(int), "V")
