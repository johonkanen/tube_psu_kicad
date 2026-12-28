#!/usr/bin/env python3
"""How small can the flying capacitors be? Ripple, balancing, dead driver and start-up against capacitance (fc_pfc.c)."""
import sys; sys.dont_write_bytecode = True
from switching_study import sim, pmap, thd, WORST, FS
import numpy as np
CS = (2.0, 1.0, 0.68, 0.47, 0.33, 0.22, 0.15, 0.10)      # effective uF, both capacitors
W207 = dict(vpk=292.7)                                    # 3.7 A peak at 540 W

def ripple(w, k, t0=0.04):
    n = 20; m = w["t"] >= t0; v = w[k][m]; v = v[:len(v)//n*n].reshape(-1, n); return np.ptp(v, axis=1).max()

def a():
    print("== A ripple per switching period [V pp], 540 W at 207 V (3.7 A peak), perfect timing; formula i/(3 f C)")
    ks = [dict(fsw=f, C1=c*1e-6, C2=c*1e-6, fsens=50e3, log_every=10, tend=0.06, **W207) for f in FS for c in CS]
    for k, (w, r) in zip(ks, pmap(ks)):
        a1, a2 = ripple(w, "V1"), ripple(w, "V2"); f, c = k["fsw"], k["C1"]
        print(f"   {f/1e3:.0f}k {c*1e6:4.2f} uF: CF1 {a1:5.1f}  CF2 {a2:5.1f}  formula {3.7/(3*f*c):5.1f}   = {100*a1/267:4.1f} % / {100*a2/133:4.1f} % of own voltage, i peak {r['ipk']:.2f} A, cells max {max(r['c1'], r['c2'], r['c3']):.0f} V")
def b():
    print("== B highest cell voltage [V], 8 ns errors (adding), 0.4 % CM error, step 200 -> 540 W, 207 V; rows: loop bandwidth / sample period / sensor pole")
    sets = ((1e3, 64e-6, 50e3), (1e3, 16e-6, 50e3), (3e3, 16e-6, 50e3), (5e3, 8e-6, 50e3), (5e3, 8e-6, 200e3))
    for f in FS:
        print(f"   {f/1e3:.0f} kHz, uF:              " + "".join(f"{c:7.2f}" for c in CS))
        res = pmap([dict(fsw=f, C1=c*1e-6, C2=c*1e-6, fbal=fb, tadc=ta, fsens=fs, cm=0.004, pload0=200.0, tstep=0.063, tend=0.1, **W207, **WORST) for fb, ta, fs in sets for c in CS])
        for j, (fb, ta, fs) in enumerate(sets):
            print(f"   {fb/1e3:.0f} kHz / {ta*1e6:3.0f} us / {fs/1e3:3.0f} kHz    " + "".join(f"{max(r['c1'], r['c2'], r['c3']):7.0f}" for _, r in res[j*len(CS):(j+1)*len(CS)]))
def c():
    print("== C dead driver, 165 V trip: highest FET voltage [V] (faults every 2 ms, all 6 drivers); comparator pole / delay")
    for f in FS:
        print(f"   {f/1e3:.0f} kHz, uF:           " + "".join(f"{c:7.2f}" for c in CS))
        for fp, td in ((50e3, 1.5e-6), (200e3, 0.5e-6)):
            ks = [dict(fsw=f, C1=c*1e-6, C2=c*1e-6, tfault=0.04+t, tend=0.046+t, settle=0.035, fcell=k, fkind=kd, vtrip=165.0, ftrip=fp, tdel=td, fsens=50e3, tadc=16e-6, **W207)
                  for c in CS for kd in (1, 2) for k in (0, 1, 2) for t in np.arange(1, 20, 2)*1e-3]
            v = np.array([max(r['c1'], r['c2'], r['c3']) for _, r in pmap(ks)]).reshape(len(CS), -1).max(1)
            print(f"   {fp/1e3:3.0f} kHz / {td*1e6:.1f} us       " + "".join(f"{x:7.0f}" for x in v))
    print("   bound, current held (slope 2 i (1-d)/C, 3.7 A at 45 deg -> i 2.6 A, d 0.5):")
    for fp, td in ((50e3, 1.5e-6), (200e3, 0.5e-6)):
        print(f"   {fp/1e3:3.0f} kHz / {td*1e6:.1f} us       " + "".join(f"{165 + 2.6/(c*1e-6)*(1/(2*np.pi*fp)+td):7.0f}" for c in CS))
def d():
    import precharge_check as p
    from concurrent.futures import ThreadPoolExecutor
    print("== D start-up at 253 V, gates off, EPC divider, no clamps: highest voltage per FET")
    cs = [(f"{c} uF", (), f"{c}u", 1, 90, 358.0, 185) for c in (2.0, 1.0, 0.68, 0.47, 0.33, 0.22, 0.15)]
    with ThreadPoolExecutor(7) as ex:
        for n, t, v in ex.map(p.run, cs): print(f"   {n:8s}", "FAILED "+str(v) if t is None else " ".join(f"{x:5.0f}" for x in v[:, 1:7].max(0)))
def e():
    print("== E candidate 3 x 220 nF per capacitor: 0.66 uF nominal, 0.33 uF with DC bias (assumed -50 %), or one of each. 1 kHz balance loop, 50 kHz sensor, trip 165 V (200 kHz, 0.5 us)")
    ks, nm = [], []
    for f in FS:
        for n, c1, c2 in (("0.33/0.33", 0.33, 0.33), ("0.33/0.66", 0.33, 0.66), ("0.66/0.33", 0.66, 0.33)):
            b = dict(fsw=f, C1=c1*1e-6, C2=c2*1e-6, tadc=16e-6, fsens=50e3, cm=0.004, tend=0.14, vtrip=165.0, ftrip=200e3, tdel=0.5e-6, Lg=30e-6, fci=6e3, **WORST)
            for m, k in (("540 W, 207 V", W207), ("540 W, 253 V", dict(vpk=357.8)), ("200->540 W", dict(pload0=200.0, tstep=0.063)), ("540->200 W", dict(pload1=200.0, tstep=0.063)),
                         ("ADC every 32 us", dict(tadc=32e-6)), ("dip, load to 100 W", dict(tdip0=0.065, tdip1=0.085, tstep=0.065, pload1=100.0, tend=0.2, itrip=10.0))):
                ks.append({**b, **k}); nm.append((f, n, m))
    last = None
    for (f, n, m), (w, r) in zip(nm, pmap(ks)):
        if (f, n) != last: print(f"   {f/1e3:.0f} kHz, CF1/CF2 {n} uF"); last = (f, n)
        print(f"      {m:20s} cells max {r['c1']:.0f} {r['c2']:.0f} {r['c3']:.0f} V, i peak {r['ipk']:.1f} A, bus max {w['Vb'].max():.0f} V, " + ("ok" if r["ttrip"] < 0 else f"tripped at {r['ttrip']*1e3:.1f} ms") + ("" if w["trip"][-1] == 0 else ", OFF at the end"))
def f():
    print("== F dead time 80 ns and +-20 ns per driver (Si8271 anywhere in 20-60 ns), 300 kHz, CF1/CF2 0.33/0.33 and 0.66/0.66 uF, 207 V; trim limit 5 %")
    ks, nm = [], []
    for c in (0.33, 0.66):
        for td, err in ((30e-9, 8e-9), (80e-9, 8e-9), (80e-9, 20e-9)):
            b = dict(fsw=300e3, C1=c*1e-6, C2=c*1e-6, td=td, eL=(err, -err, err), eH=(-err, err, -err), tadc=16e-6, fsens=50e3, cm=0.004, tend=0.14, Lg=30e-6, fci=6e3, **W207)
            for m, k in (("540 W", {}), ("540 W, corrected", dict(idt=1.0)), ("200 W, corrected", dict(idt=1.0, pload0=200.0, pload1=200.0)), ("200->540 W", dict(pload0=200.0, tstep=0.063)), ("balancing off", dict(fbal=0, tend=0.2))):
                ks.append({**b, **k}); nm.append(f"{c} uF, dead {td*1e9:.0f} ns, error {err*1e9:.0f} ns, {m}")
    for n, (w, r) in zip(nm, pmap(ks)):
        h, dist = thd(w, 0.08)
        print(f"   {n:54s} cells max {r['c1']:.0f} {r['c2']:.0f} {r['c3']:.0f} V, deviation {max(r['dev1'], r['dev2']):.0f} V, i peak {r['ipk']:.1f} A, THD {dist:.1f} %, " + ("ok" if r["ttrip"] < 0 else f"tripped at {r['ttrip']*1e3:.1f} ms"))
def g():
    from itertools import product
    print("== G driver delays shift the pulses: all 64 combinations of early / late drivers, 300 kHz, 0.33 uF, 207 V, dead time 80 ns corrected; highest cell voltage [V], trim held below the given current")
    pats = list(product((0, 1), repeat=6))
    ks = [dict(fsw=300e3, C1=0.33e-6, C2=0.33e-6, td=80e-9, idt=1.0, ihold=h, dH=[sp*q for q in x[:3]], dL=[sp*q for q in x[3:]], tadc=16e-6, fsens=50e3, cm=0.004, tend=0.1, settle=0.05,
               Lg=30e-6, fci=6e3, pload0=p, pload1=p, log_every=20000, **W207) for sp in (20e-9, 40e-9) for p in (540.0, 200.0) for h in (0.3, 1.2) for x in pats]
    v = np.array([max(r["c1"], r["c2"], r["c3"]) for _, r in pmap(ks)]).reshape(-1, 64)
    for row, k, sp in zip(v, ks[::64], [20e-9]*4 + [40e-9]*4):
        print(f"   delays {sp*1e9:.0f} ns apart, {k['pload0']:.0f} W, trim from {k['ihold']} A: worst {row.max():.0f}, median {np.median(row):.0f}, {np.sum(row > 165)} of 64 above the 165 V trip")
if __name__ == "__main__":
    for x in (sys.argv[1:] or "abcdefg"): globals()[x]()
