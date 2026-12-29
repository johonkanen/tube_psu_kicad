#!/usr/bin/env python3
"""Runs fc_pfc.c: steady state, natural and active balancing, sensor bandwidth, load step, mains dip, dead driver."""
import ctypes as C, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D3 = C.c_double * 3
class Par(C.Structure):
    _fields_ = [(n, C.c_double) for n in "fsw L C1 C2 Cb R Cn td vpk fline h tend pload0 pload1 tstep".split()] + \
        [("eH", D3), ("eL", D3)] + [(n, C.c_double) for n in "tc fci fbal trimmax fsens tadc cm v10 v20 vb0 tdip0 tdip1 tfault".split()] + \
        [("fcell", C.c_int), ("fkind", C.c_int)] + [(n, C.c_double) for n in "Lg Rg Rdamp Cx Isat vtrip ftrip itrip tdel Rsw idt ihold".split()] + [("dH", D3), ("dL", D3)] + [(n, C.c_int) for n in "log_every net plug hard".split()] + [(n, C.c_double) for n in "Cy Cpar Lcm Rp dph".split()]
COLS = "t vac i V1 V2 Vb vn vsw y1 y2 d trip vgnd ipe icm1 icm2 n1 n2 slow mode".split()     # from vgnd on only with net=1 (zero_crossing_earth.py)

def build():
    so = os.path.join(tempfile.mkdtemp(), "fc.so")
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so, os.path.join(HERE, "fc_pfc.c"), "-lm"], check=True)
    return C.CDLL(so)
LIB = build()

def sim(settle=0.04, **kw):
    f = kw.get("fsw", 500e3)
    p = dict(fsw=f, L=33e-6 if f < 400e3 else 20e-6, C1=2e-6, C2=2e-6, Cb=328e-6, R=0.17, Cn=1e-9, td=30e-9, vpk=325.0, fline=50.0,
             h=1/f/200, tend=0.1, pload0=540.0, pload1=540.0, tstep=1.0, eH=(0,0,0), eL=(0,0,0), tc=(1 if f < 400e3 else 2)/f, fci=12e3,
             fbal=1000.0, trimmax=0.05, fsens=20e3, tadc=16e-6, cm=0.0, v10=266.7, v20=133.3, vb0=400.0, tdip0=9.0, tdip1=9.0,
             tfault=0.0, fcell=0, fkind=0, Lg=0.0, Rg=0.5, Rdamp=60.0, Cx=1e-6, Isat=0.0, vtrip=0.0, ftrip=0.0, itrip=0.0, tdel=0.0, Rsw=0.0, idt=0.0, ihold=0.3, dH=(0,0,0), dL=(0,0,0), log_every=100,
             net=0, plug=0, hard=0, Cy=2.2e-9, Cpar=500e-12, Lcm=5.5e-3, Rp=10e3, dph=0.0)
    p.update(kw)
    q = Par(**{k: (D3(*v) if k in ("eH", "eL", "dH", "dL") else v) for k, v in p.items()})
    n = int(p["tend"] / p["h"]) // p["log_every"] + 2
    log = np.zeros((n, len(COLS))); res = np.zeros(12); res[0] = settle
    m = LIB.run(C.byref(q), log.ctypes.data_as(C.POINTER(C.c_double)), n, len(COLS), res.ctypes.data_as(C.POINTER(C.c_double)))
    log = log[:m]
    return {k: log[:, j] for j, k in enumerate(COLS)}, dict(zip("c1 c2 c3 dev1 dev2 ipk t165 t200 ttrip vb vnj".split(), res))

def pmap(kws):
    with ThreadPoolExecutor(max(1, os.cpu_count() // 4)) as ex:
        return list(ex.map(lambda k: sim(**k), kws))

def thd(w, t0):
    m = w["t"] >= t0; t, i = w["t"][m], w["i"][m]; n = int(round((t[-1]-t[0]) / 0.02)); m = t < t[0] + n * 0.02
    t, i = t[m], i[m]; a = [abs(2*np.mean(i*np.exp(-2j*np.pi*50*k*t))) for k in range(1, 41)]
    return a[0], 100*np.sqrt(np.sum(np.square(a[1:])))/a[0]

def section1():
    print("== 1 steady state, perfect timing")
    ks = [dict(fsw=f, pload0=p, pload1=p) for f in (300e3, 500e3) for p in (540.0, 200.0)]
    for k, (w, r) in zip(ks, pmap(ks)):
        a, h = thd(w, 0.06); print(f"{k['fsw']/1e3:.0f}k {k['pload0']:.0f} W: I1 {a:.2f} A pk, THD {h:.1f} %, i peak {r['ipk']:.2f} A, bus end {r['vb']:.1f} V, cell max {r['c1']:.1f} {r['c2']:.1f} {r['c3']:.1f} V, slow-leg hard step {r['vnj']:.0f} V")


WORST = dict(eL=(8e-9, -8e-9, 8e-9), eH=(-8e-9, 8e-9, -8e-9))   # drift adds in both half cycles
SAME = dict(eL=(8e-9, -8e-9, 8e-9), eH=(8e-9, -8e-9, 8e-9))     # drift reverses every half cycle
FS = (300e3, 500e3)

def section2():
    print("\n== 2 balancing off")
    ks, nm = [], []
    for f in FS:
        for p in (540.0, 200.0):
            ks.append(dict(fsw=f, fbal=0, v10=286.7, v20=113.3, pload0=p, pload1=p, tend=0.2)); nm.append(f"{f/1e3:.0f}k {p:.0f} W, start 20 V off")
        ks.append(dict(fsw=f, fbal=0, tend=0.2, itrip=0, **SAME)); nm.append(f"{f/1e3:.0f}k 540 W, 8 ns errors, reversing")
        ks.append(dict(fsw=f, fbal=0, tend=0.2, **WORST)); nm.append(f"{f/1e3:.0f}k 540 W, 8 ns errors, adding")
    for n, (w, r) in zip(nm, pmap(ks)):
        e = np.maximum(np.abs(w["V1"]-w["Vb"]*2/3), np.abs(w["V2"]-w["Vb"]/3)); q = [e[(w["t"] >= a) & (w["t"] < a+.01)].max() for a in (0, .05, .1, .19)]
        print(f"{n:38s} deviation at 0/50/100/190 ms: " + " / ".join(f"{x:.0f}" for x in q) + f" V, worst cell {max(r['c1'], r['c2'], r['c3']):.0f} V")

def section3():
    print("\n== 3 sensor pole against balance-loop bandwidth (8 ns errors, adding; 0.4 % common-mode error; load step 200 -> 540 W at 63 ms)")
    fcs = (100, 300, 1e3, 3e3, 10e3, 30e3, 100e3); fbs = (100.0, 300.0, 1000.0, 3000.0)
    for f in FS:
        res = pmap([dict(fsw=f, fbal=fb, fsens=fc, cm=0.004, pload0=200.0, pload1=540.0, tstep=0.063, tend=0.12, **WORST) for fb in fbs for fc in fcs])
        print(f"{f/1e3:.0f} kHz, largest deviation V1/V2 [V]; sensor pole [Hz]:" + "".join(f"{fc:9.0f}" for fc in fcs))
        for a, fb in enumerate(fbs):
            print(f"   balance loop {fb:5.0f} Hz" + " " * 28 + "".join(f"{max(r['dev1'], r['dev2']):9.1f}" for _, r in res[a*len(fcs):(a+1)*len(fcs)]))

def section4():
    print("\n== 4 ADC sample period (300 Hz and 1 kHz loop, 20 kHz pole, 500 kHz)")
    tas = (4e-6, 16e-6, 32e-6, 64e-6, 128e-6, 256e-6)
    for fb in (300.0, 1000.0):
        res = pmap([dict(fbal=fb, tadc=ta, cm=0.004, **WORST) for ta in tas])
        print(f"   {fb:5.0f} Hz: " + ", ".join(f"{ta*1e6:.0f} us {max(r['dev1'], r['dev2']):.1f} V" for ta, (_, r) in zip(tas, res)))

def section5():
    print("\n== 5 mains dip 20 ms from crest to crest, 540 W, 100 uH + 1 uF mains side, 10 A trip, restart 3 ms after return")
    ks = [dict(fsw=f, fsens=fc, cm=0.004, tdip0=0.065, tdip1=0.085, tend=0.2, Lg=100e-6, itrip=10.0, **WORST) for f in FS for fc in (1e3, 3e3, 50e3)]
    for k, (w, r) in zip(ks, pmap(ks)):
        print(f"   {k['fsw']/1e3:.0f}k, pole {k['fsens']/1e3:.0f} kHz: cells max {r['c1']:.0f} {r['c2']:.0f} {r['c3']:.0f} V, bus min {w['Vb'].min():.0f} V, i peak {r['ipk']:.1f} A, bus end {r['vb']:.0f} V")

def section6():
    print("\n== 6 one driver dead: time from the fault to 165 V and 200 V on a FET (no protection)")
    ks = [dict(fsw=f, tfault=0.06 + a, fcell=c, fkind=kd, tend=0.075, settle=0.0) for f in FS for kd in (1, 2) for c in (0, 1, 2) for a in np.arange(1, 20, 1)*1e-3]
    for k in ks: k["tend"] = k["tfault"] + 0.012
    out = pmap(ks); best = {}
    for k, (_, r) in zip(ks, out):
        if r["t200"] > 0:
            key = (k["fsw"], k["fkind"], k["fcell"]); g = r["t200"] - r["t165"]
            if key not in best or g < best[key][1]: best[key] = (r["t165"], g, k["tfault"] - 0.06)
    for (f, kd, c), (a, g, ph) in sorted(best.items()):
        print(f"   {f/1e3:.0f}k {'low' if kd == 1 else 'high'}-side driver, cell {c+1}: 165 V after {a*1e6:.0f} us, 165 -> 200 V in {g*1e6:.0f} us (fault {ph*1e3:.1f} ms into the cycle)")
    print("   bound without the controller's help, 165 -> 200 V: 2 i (1 - d) / C; " + "; ".join(
        f"{n}: {35/(2*i*(1-d)/2e-6)*1e6:.0f} us" for n, i, d in (("4 A at the crest", 4, .77), ("3 A at 45 deg", 3, .5), ("10 A at the crest", 10, .77), ("10 A at 45 deg", 10, .5))))

def section7():
    print("\n== 7 recommended: 1 kHz loop, 50 kHz pole, one sample per 16 us, 0.4 % common-mode error, 8 ns timing errors (adding)")
    ks, nm = [], []
    for f in FS:
        b = dict(fsw=f, fsens=50e3, cm=0.004, tend=0.14, **WORST)
        for n, k in (("steady 540 W", {}), ("steady 200 W", dict(pload0=200.0, pload1=200.0)), ("200 -> 540 W", dict(pload0=200.0, tstep=0.063)),
                     ("540 -> 200 W", dict(pload1=200.0, tstep=0.063)), ("CF1 -30 %", dict(C1=1.4e-6)), ("CF2 -30 %", dict(C2=1.4e-6)),
                     ("207 V mains", dict(vpk=292.7)), ("253 V mains", dict(vpk=357.8))):
            ks.append(dict(b, **k)); nm.append(f"{f/1e3:.0f}k {n}")
    for n, (w, r) in zip(nm, pmap(ks)):
        print(f"   {n:20s} deviation {r['dev1']:.1f} / {r['dev2']:.1f} V, cells max {r['c1']:.0f} {r['c2']:.0f} {r['c3']:.0f} V, i peak {r['ipk']:.1f} A")
    print("   trip at 165 V: FET voltage reached = 165 + slew x (filter time constant + 1.5 us comparator and driver)")
    sl = (("4 A, crest", 0.92), ("3 A, 45 deg", 1.5), ("10 A, 45 deg", 5.0))
    for fp in (3e3, 10e3, 20e3, 50e3, 100e3):
        print(f"   pole {fp/1e3:4.0f} kHz: " + ", ".join(f"{n} {165 + v*(1e6/(2*np.pi*fp) + 1.5):.0f} V" for n, v in sl))
    print("   op amp input at 450 V on the capacitor's upper end, 3.3 V supply: " + ", ".join(f"{g} mV/V {450*g/(1000+g):.2f} V" for g in (6.67, 10, 15)))

def section8():
    print("\n== 8 dead driver with a 165 V cell trip: highest FET voltage over all cells, both drivers, faults every 2 ms of the cycle")
    for f in FS:
        for v, tr in (("no trip", 0.0), ("trip", 165.0)):
            for fp in ((0.0,) if tr == 0 else (1e3, 3e3, 10e3, 50e3)):
                ks = [dict(fsw=f, tfault=0.06+a, tend=0.072+a, settle=0.05, fcell=c, fkind=kd, vtrip=tr, ftrip=fp, fsens=50e3) for kd in (1, 2) for c in (0, 1, 2) for a in np.arange(1, 20, 2)*1e-3]
                print(f"   {f/1e3:.0f}k {v} {fp/1e3:.0f} kHz: {max(max(r['c1'], r['c2'], r['c3']) for _, r in pmap(ks)):.0f} V")

def section9():
    print("== 9 current loop with a mains filter in front (choke Lg damped by 60 ohm, 1 uF): highest current [A] at 540 W, no trip, ideal 3.9")
    lg = (0.0, 10e-6, 30e-6, 100e-6, 300e-6); bw = (3e3, 6e3, 12e3)
    for f in FS:
        res = pmap([dict(fsw=f, fci=b, Lg=l, fsens=50e3, **WORST) for b in bw for l in lg])
        for j, b in enumerate(bw):
            print(f"   {f/1e3:.0f}k loop {b/1e3:4.0f} kHz: " + ", ".join(f"{l*1e6:.0f} uH {res[j*len(lg)+n][1]['ipk']:.1f} A / dev {max(res[j*len(lg)+n][1]['dev1'], res[j*len(lg)+n][1]['dev2']):.1f} V" for n, l in enumerate(lg)))

def section10():
    print("== 10 20 ms dip, load dropped to 100 W during and after it, 30 uH, 6 kHz current loop, 10 A trip")
    ks = [dict(fsw=f, fci=6e3, fsens=fc, cm=0.004, tdip0=0.065, tdip1=0.085, tstep=0.065, pload1=100.0, tend=0.2, Lg=30e-6, itrip=10.0, **WORST) for f in FS for fc in (3e3, 50e3)]
    for k, (w, r) in zip(ks, pmap(ks)):
        print(f"   {k['fsw']/1e3:.0f}k, pole {k['fsens']/1e3:.0f} kHz: cells max {r['c1']:.0f} {r['c2']:.0f} {r['c3']:.0f} V, bus {w['Vb'].min():.0f} - {w['Vb'].max():.0f} V, i peak {r['ipk']:.1f} A, trip state at the end {w['trip'][-1]:.0f}")

def section11():
    print("\n== 11 AGP2923-333KL at 300 kHz: 33 uH, 20 % drop at 9.2 A and 30 % at 10.3 A (25 C); hot = 20 % lower currents (assumed); 0.33 uF flying capacitors")
    hot, cold = 9.45, 11.8                    # cold fits both data sheet points
    b = dict(fsw=300e3, C1=0.33e-6, C2=0.33e-6, fsens=50e3, tadc=16e-6, cm=0.004, fci=6e3, Lg=30e-6, vtrip=165.0, ftrip=200e3, tdel=0.7e-6, tend=0.14, **WORST)
    ks, nm = [], []
    for sat, sn in ((0.0, "linear"), (cold, "25 C"), (hot, "hot")):
        for it in (7.0, 10.0):
            for n, k in (("540 W, 207 V", dict(vpk=292.7)), ("200 -> 540 W, 207 V", dict(vpk=292.7, pload0=200.0, tstep=0.063)),
                         ("dip, load to 100 W", dict(tdip0=0.065, tdip1=0.085, tstep=0.065, pload1=100.0, tend=0.2))):
                if k.get("tdip0") is None and it == 10.0: continue       # no trip, same result
                ks.append({**b, **k, "Isat": sat, "itrip": it}); nm.append(f"{sn:7s} trip {it:4.0f} A  {n}")
    for n, (w, r) in zip(nm, pmap(ks)):
        print(f"   {n:42s} i peak {r['ipk']:.1f} A, cells max {max(r['c1'], r['c2'], r['c3']):.0f} V, " + ("no trip" if r["ttrip"] < 0 else f"last trip {r['ttrip']*1e3:.2f} ms") + (", running at the end" if w["trip"][-1] == 0 else ", OFF at the end"))

def section12():
    print("\n== 12 delay from the current limit to gates off, mains dip as in 11, 25 C / hot core: peak current, highest cell voltage")
    b = dict(fsw=300e3, C1=0.33e-6, C2=0.33e-6, fsens=50e3, tadc=16e-6, cm=0.004, fci=6e3, Lg=30e-6, vtrip=165.0, ftrip=200e3, tend=0.2, tdip0=0.065, tdip1=0.085, tstep=0.065, pload1=100.0, **WORST)
    ks = [{**b, "itrip": it, "tdel": t, "Isat": s} for it in (7.0, 6.0) for t in (0.5e-6, 0.7e-6, 0.8e-6, 0.9e-6, 1.1e-6, 1.35e-6) for s in (11.8, 9.45)]
    res = [r for _, r in pmap(ks)]
    for k, cold, hot in zip(ks[::2], res[::2], res[1::2]):
        cell = [max(r["c1"], r["c2"], r["c3"]) for r in (cold, hot)]
        print(f"   limit {k['itrip']:.0f} A, {k['tdel']*1e6:.2f} us: {cold['ipk']:4.1f} / {hot['ipk']:4.1f} A, {cell[0]:.0f} / {cell[1]:.0f} V")

if __name__ == "__main__":
    # sections as arguments (default all), so they can run as separate processes
    for a in (sys.argv[1:] or [str(n) for n in range(1, 13)]):
        globals()["section" + a]()
