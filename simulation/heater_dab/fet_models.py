#!/usr/bin/env python3
"""Characterise the Infineon SPICE models (level 1) in ngspice: Qoss, Eoss, hot RDS(on), body diode.
The libraries are Infineon's (not committed): put IFX_P7_600V.lib and OptiMOS5_40V_Spice.lib in models/."""
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
NG = os.environ.get("NGSPICE", "ngspice")
P7, OM5 = H / "models/IFX_P7_600V.lib", H / "models/OptiMOS5_40V_Spice.lib"


def subckts(lib, names, temp=25, package_l=True):
    """Only the wanted .subckt blocks (plus the core they call): the full library is slow to parse."""
    text = lib.read_text(errors="replace").replace("\r", "")
    # The P7 body diode is a behavioural source that ngspice evaluates to zero current. Same equation as a
    # native diode: I = Is(T)*(exp(V/(1.09*Vt)) - 1), fpar19 = -28.4, fpar21 = 1.09, fpar40 = 85.8u (no recovery).
    tk = temp + 273.0
    i_s = math.exp(-28.4 - 3.3) * math.exp((tk / 273 - 1) * 1.11 / (tk * 1.09 * 85.8e-6)) * (tk / 273) ** (3 / 1.09)
    text = re.sub(r"^G_Dio .*$", "D_Dio s dio DP7\n.MODEL DP7 D(IS={a*%.6e} N=1.09 TNOM=%g)" % (i_s, temp),
                  text, flags=re.M)
    if not package_l:   # short the package inductances (sub-ns ringing sets the time step otherwise)
        text = re.sub(r"^L(_L[dsg]|[dsg])(\s+\S+\s+\S+\s+)\{.*$", r"R_nol\1\g<2>10u", text, flags=re.M)
    blocks = {m.group(1).upper(): m.group(0) for m in
              re.finditer(r"^\.SUBCKT\s+(\S+).*?^\.ENDS.*?$", text, re.S | re.M | re.I)}
    out, todo = {}, [n.upper() for n in names]
    while todo:
        n = todo.pop()
        if n in out:
            continue
        out[n] = blocks[n]
        todo += [k for k in blocks if k not in out and re.search(r"\b%s\b" % re.escape(k), blocks[n].upper())]
    return "\n".join(out.values()) + "\n"


def ngspice(deck, timeout=100):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.cir"
        f.write_text(deck)
        o = subprocess.run([NG, "-D", "ngbehavior=psa", "-b", str(f)], capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL, cwd=d)
    m = {a.lower(): float(b) for a, b in re.findall(r"^(\w+)\s*=\s*([-+\d.eE]+)", o.stdout, re.M)}
    if not m and "imestep too small" not in o.stdout + o.stderr:
        raise RuntimeError(o.stdout[-1500:] + o.stderr[-2500:])
    return m


def char(name, lib, vmax, vgs, i, temp):
    core = "* x\n" + subckts(lib, [name + "_L1"], temp)
    t = 100e-6
    q = ngspice(core + f""".temp {temp}
X1 d 0 0 {name}_L1
Vd d 0 PWL(0 0 {t} {vmax})
Bp p 0 V=-i(Vd)
Be e 0 V=-i(Vd)*v(d)
.tran 50n {t} 0 50n
.meas tran q INTEG v(p) from=0 to={t}
.meas tran qhalf INTEG v(p) from=0 to={t / 8}
.meas tran en INTEG v(e) from=0 to={t}
.end
""")
    # drain current ramped up slowly, channel on; then the body diode of a second device, gate off
    r = {}
    for card, meas in ((f"X1 d g 0 {name}_L1\nVg g 0 {vgs}\nI1 0 d PWL(0 0 5u {i} 20u {i})", "von"),
                       (f"X1 d 0 0 {name}_L1\nI1 d 0 PWL(0 0 5u {i} 20u {i})", "vf")):
        r.update(ngspice(core + f""".temp {temp}
{card}
Rd d 0 1e6
.tran 10n 20u
.meas tran {meas} AVG v(d) from=15u to=20u
.end
"""))
    return dict(Q_nC=q["q"] * 1e9, Cotr_pF=q["q"] / vmax * 1e12, Q_first_eighth=q["qhalf"] / q["q"], E_uJ=q["en"] * 1e6,
                Coer_pF=2e12 * q["en"] / vmax ** 2, Rds_mohm=r["von"] / i * 1e3, Vf=-r["vf"])


if __name__ == "__main__":
    for name, lib, vmax, vgs, i in (("IPD60R600P7S", P7, 400, 13.5, 0.6), ("IPD60R280P7S", P7, 400, 13.5, 0.6),
                                    ("BSC010N04LS", OM5, 6.5, 6.3, 20)):
        for temp in (25, 100):
            c = char(name, lib, vmax, vgs, i, temp)
            print("%-13s %3d C " % (name, temp), " ".join("%s=%.4g" % kv for kv in c.items()))
