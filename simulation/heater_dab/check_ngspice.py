#!/usr/bin/env python3
"""Independent check of the VHDL model: the same circuit in ngspice, open loop at the phase shift the
VHDL regulator settled on, output held by a voltage source. The output current must come out as the
VHDL load current. Needs out/load.csv (run_heater_dab.py load)."""
import csv
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
NG = os.environ.get("NGSPICE", "ngspice")
CHV = 14e-12
V0 = 0.5 * (27e-12 - CHV) * 400 ** 2 / ((280e-12 - CHV) * 400)
C0 = (280e-12 - CHV) * 400 / V0


def netlist(r, periods=170, meas=60):
    T = 1 / r["fsw"]
    k = math.sqrt(1 - r["lsc"] / r["lopen"])
    lm, lk = k * r["lopen"], (1 - k) * r["lopen"]
    n, t0, ph = r["nturns"], 0.25 * T, r["phi_cmd"] / 360 * T
    dp, ds, e = r["dtp"], r["dts"], 1e-9
    # half a period on, minus the dead time; edges centred on the VHDL event times
    def pulse(start, dt):
        return "PULSE(0 1 %g %g %g %g %g)" % (start - e / 2, e, e, T / 2 - dt - e, T)
    def cap(v):
        return "'%g*%s+%g*(1-exp(-max(%s,0)/%g))'" % (CHV, v, C0 * V0, v, V0)
    def fet(i, d, s, g, ron, m):
        return "S%s %s %s %s 0 sw%s\nD%s %s %s d%s\n" % (i, d, s, g, m, i, s, d, m)
    tend = t0 + periods * T
    t1 = tend - meas * T
    vo = r["vref"]
    return f"""* heater DAB
.model swp SW(Ron={r['rdsp']} Roff=1e8 Vt=0.5 Vh=0)
.model sws SW(Ron={r['rdss']} Roff=1e5 Vt=0.5 Vh=0)
.model dp D(Is={0.5 * math.exp(-0.9 / 0.02585):g} Rs=1m)
.model ds D(Is={10 * math.exp(-0.8 / 0.02585):g} Rs=0.1m)
Vdc dc 0 {r['vdc']}
Vgh gh 0 {pulse(t0 + dp, dp)}
Vgl gl 0 PULSE(1 0 {t0 - e / 2:g} {e} {e} {T / 2 + dp - e:g} {T:g})
Vgp gp 0 {pulse(t0 + ph + ds, ds)}
Vgn gn 0 PULSE(1 0 {t0 + ph - e / 2:g} {e} {e} {T / 2 + ds - e:g} {T:g})
{fet('H', 'dc', 'sw', 'gh', 0, 'p')}{fet('L', 'sw', '0', 'gl', 0, 'p')}
Ch dc sw Q={cap('v(dc,sw)')}
Cl sw 0 Q={cap('v(sw)')}
Cw sw 0 30p
Vi1 sw a 0
Rwp a b 0.5
L1 b m {lk:g} IC=0
Lm m ret {lm:g} IC=0
L2 m p2 {lk:g} IC=0
Cs ret 0 {r['cs']:g} IC={r['vdc'] / 2}
Vsn p2 p3 0
Et p3 ret sa sb {n}
Ft sb sa Vsn {n}
Vis sa sx 0
Rws sx s1 5m
Rgs sb 0 1e6
{fet('A', 'vo', 's1', 'gp', 0, 's')}{fet('B', 's1', '0', 'gn', 0, 's')}{fet('C', 'vo', 'sb', 'gn', 0, 's')}{fet('D', 'sb', '0', 'gp', 0, 's')}
Vo vo 0 {vo}
.options method=gear reltol=1e-4 abstol=1e-7 vntol=1e-4 rshunt=1e9
.tran 2n {tend:g} {t1:g} 2n UIC
.meas tran io AVG i(Vo) from={t1:g} to={tend:g}
.meas tran i1rms RMS i(Vi1) from={t1:g} to={tend:g}
.meas tran i1pk MAX i(Vi1) from={t1:g} to={tend:g}
.meas tran i2rms RMS i(Vis) from={t1:g} to={tend:g}
.end
"""


def one(r):
    f = OUT / ("ng_%d_%d.cir" % (r["fsw"] / 1e3, r["iload"]))
    f.write_text(netlist(r))
    o = subprocess.run([NG, "-b", str(f)], capture_output=True, text=True, timeout=100, stdin=subprocess.DEVNULL)
    m = {}
    for line in o.stdout.splitlines():
        p = line.split()
        if len(p) > 2 and p[0] in ("io", "i1rms", "i1pk", "i2rms") and p[1] == "=":
            m[p[0]] = float(p[2])
    if len(m) < 4:
        raise SystemExit(o.stdout[-1500:] + o.stderr[-1500:])
    return m


if __name__ == "__main__":
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(OUT / "load.csv"))]
    pick = [next(r for r in rows if (r["fsw"], r["iload"], r["dtp"]) == p)
            for p in ((300e3, 15.0, 250e-9), (200e3, 15.0, 250e-9), (150e3, 15.0, 250e-9), (200e3, 5.0, 250e-9))]
    with ThreadPoolExecutor(1) as ex:
        res = list(ex.map(one, pick))
    print("  f kHz  phi_cmd |  Io V/ng       | I1rms V/ng    | I1pk V/ng     | I2rms V/ng")
    for r, m in zip(pick, res):
        print("  %5.0f  %6.2f  | %6.2f %6.2f  | %5.3f %5.3f  | %5.3f %5.3f  | %5.2f %5.2f" % (
            r["fsw"] / 1e3, r["phi_cmd"], r["iload"], -0 + m["io"], r["i1rms"], m["i1rms"], r["i1pk"], m["i1pk"],
            r["i2rms"], m["i2rms"]))
