#!/usr/bin/env python3
"""Transformer losses of the heater LLC and of the proposed DAB on the EF25 (PyOpenMagnetics / MKF), 100 C copper.

Builds (model of ../llc/om_tr2.py, N97, 8 x AWG 30 primary, litz 35 x 0.2 secondary):
  flat     whole primary first, secondary on top: about 60 uH with one half shorted (document: 62 uH measured)
  sandwich 6 strands / secondary / 2 strands in parallel, the build described for the present TR2
Currents: LLC from spice_llc.py (Lopen, Lsc and turns ratio of the build), DAB from a frequency-domain solution with
the MKF inductance matrix. Losses: MKF (skin + proximity + gap fringing, core IGSE), and as a cross-check the proximity
loss from a 2-D finite-difference field of the gapped core (window section applied to the whole turn, as MKF does)."""
import json
import math
import subprocess
import sys
import tempfile
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy.sparse.linalg as spla
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "llc"))
warnings.filterwarnings("ignore")
import om_tr2 as m  # noqa: E402
import fd2d_leakage as fd  # noqa: E402
import PyOpenMagnetics as P  # noqa: E402

RHO, MU0, AE = 1.72e-8 * (1 + 0.00393 * 80), 4e-7 * math.pi, 51.84e-6
NPT, NH = 512, 40
STRANDS = {"P": (1, m.AWG30_CU), "S": (35, 0.2e-3)}      # strands per wire and strand diameter
KW = dict(tape_layers=1, pitch_factor=1.0, litz_thk=1.25e-3, sec_order="bifilar", radial_width=4.7e-3)


def coil_for(build, turns):
    if build == "flat":
        return m.build_coil(ns=2, na=turns, pa_par=8, nb=0, **KW)
    return m.build_coil(ns=2, na=turns, pa_par=6, nb=turns, pb_par=2, **KW)


def core_for(kind, g):
    res = {"type": "residual", "length": 10e-6}
    gp = ([{"type": "subtractive", "length": g}, dict(res), dict(res)] if kind == "centre"
          else [{"type": "additive", "length": g} for _ in range(3)])
    return P.calculate_core_data({"functionalDescription": {"type": "two-piece set", "shape": m.SHAPE, "material": "N97",
                                                            "numberStacks": 1, "gapping": gp}}, False)


def names(coil):
    return [f["name"] for f in coil["functionalDescription"]]


def reduced(L, nm, sec):
    """(Lopen, Lsc, turns ratio) of the paralleled primary and secondary sec: 'S1' or 'both' halves in parallel"""
    T = {"PA": 0, "PB": 0, "S1": 1, "S2": 1}
    keep = [i for i, n in enumerate(nm) if sec == "both" or n != "S2"]
    C = np.array([[1.0 if T[nm[i]] == j else 0.0 for j in range(2)] for i in keep])
    Li = C.T @ np.linalg.inv(L[np.ix_(keep, keep)]) @ C
    R = np.linalg.inv(Li)
    return R[0, 0], R[0, 0] - R[0, 1] ** 2 / R[1, 1], math.sqrt(R[0, 0] / R[1, 1]), R


def gap_for(coil, kind, target):
    gs = np.array([1.0, 1.7, 2.8]) * 1e-3 * (1.0 if kind == "centre" else 0.55)
    ls = [reduced(m.inductance_matrix({"core": core_for(kind, g), "coil": coil}, 200e3), names(coil), "S1")[0] for g in gs]
    return float(np.exp(np.interp(-math.log(target), -np.log(ls), np.log(gs))))


# ---------------------------------------------------------------- currents
def llc_wave(lopen, lsc, n, io, vdc, vo, rsr, f0):
    import spice_llc as S
    c = dict(S.BASE, lopen=lopen, lsc=lsc, n=n, io=io, vdc=vdc, vo=vo, rsr=rsr, f0=f0)
    r = S.solve(c)
    f = r["f"]
    for o in ("method=gear reltol=1e-3", "method=trap reltol=1e-3", "method=gear reltol=3e-3"):
        for csn in (0, 5e-9, 20e-9):
            with tempfile.TemporaryDirectory() as d:
                t = S.deck(c, f, meas=3, opts=o, csn=csn).replace(".end\n", f""".control
set wr_vecnames
set wr_singlescale
run
wrdata {d}/w i(Vi1) v(w) v(r1) v(s2) v(r2)
quit
.endc
.end
""")
                Path(d, "c.cir").write_text(t)
                subprocess.run(["ngspice", "-b", d + "/c.cir"], capture_output=True, timeout=100, stdin=subprocess.DEVNULL)
                files = list(Path(d).glob("w*"))
                if not files:
                    continue
                x = np.loadtxt(files[0], skiprows=1)
            tend = (0.25 + c["periods"]) / f
            if x[-1, 0] > tend - 0.01 / f:
                tt = tend - 1 / f + np.arange(NPT) / NPT / f
                g = [np.interp(tt, x[:, 0], x[:, i]) for i in range(1, 6)]
                s1, s2 = (g[1] - g[2]) / 5e-3, (g[3] - g[4]) / 5e-3
                if abs(np.mean(s1 + s2) - r["io"]) > 0.03 * r["io"]:
                    continue        # this solver setting did not reproduce the solved point
                return dict(f=f, solved=r["solved"], ip=g[0], S1=-s1, S2=s2, vm=n * g[1], io=float(np.mean(s1 + s2)))
    raise RuntimeError("LLC waveform")


def dab_wave(R2, n0, io, vdc, vo, f, rp=0.86 + 0.5, rs=2 * 1.3e-3 + 5e-3):
    h = np.arange(1, 2 * NH, 2)
    w = 2 * np.pi * f * h
    t = np.arange(NPT) / NPT / f

    def trap(te):       # +-1 square wave, edges te long, centred at t = 0
        return 4 / (np.pi * h) * np.sinc(h * f * te) / 1j
    Zi = [np.linalg.inv(1j * x * R2 + np.diag([rp, rs])) for x in w]
    v1 = vdc / 2 * trap(150e-9)

    def go(ph):
        v2 = vo * trap(20e-9) * np.exp(-1j * h * ph)
        I = np.array([Zi[k] @ np.array([v1[k], v2[k]]) for k in range(len(h))])
        return I, v2, -0.5 * np.sum((I[:, 1] * np.conj(v2)).real) / vo
    a, b = -0.3, 1.4
    for _ in range(50):
        c = (a + b) / 2
        a, b = (c, b) if go(c)[2] < io else (a, c)
    I, v2, out = go(c)
    E = np.exp(1j * np.outer(w, t))
    vm = (v2 - I[:, 1] * rs) @ E
    return dict(f=f, solved=True, ip=(I[:, 0] @ E).real, is_=(I[:, 1] @ E).real, vm=(vm.real) * n0, io=float(out),
                phi=math.degrees(c))


def split(L, nm, ip, s1, s2, f):
    """winding currents (into the dot); the primary portions share by equal voltage, per harmonic"""
    cur = {"PA": ip, "S1": s1, "S2": s2}
    if "PB" not in nm:
        return cur
    Z = {k: np.fft.rfft(v) for k, v in (("p", ip), ("S1", s1), ("S2", s2))}
    ia = np.zeros_like(Z["p"])
    a, b, x, y = (nm.index(k) for k in ("PA", "PB", "S1", "S2"))
    ra, rb = 0.24, 0.90
    for k in range(1, len(ia)):
        jw = 2j * np.pi * f * k
        A = jw * (L[a, a] - 2 * L[a, b] + L[b, b]) + ra + rb
        rhs = (jw * (L[b, b] - L[a, b]) + rb) * Z["p"][k] + jw * ((L[b, x] - L[a, x]) * Z["S1"][k] + (L[b, y] - L[a, y]) * Z["S2"][k])
        ia[k] = rhs / A
    cur["PA"] = np.fft.irfft(ia, NPT)
    cur["PB"] = ip - cur["PA"]
    return cur


# ---------------------------------------------------------------- losses
def mkf_losses(mag, f, cur, vm, lopen, fringing=True):
    t = np.arange(NPT + 1) / NPT / f
    cl = lambda v: np.append(v, v[0])  # noqa: E731
    P.set_settings({"inputsTrimHarmonics": False, "harmonicAmplitudeThresholdQuickMode": False,
                    "magneticFieldIncludeFringing": fringing})
    step = 2
    exc = [{"name": k, "frequency": f, "current": {"waveform": {
        "data": list(map(float, (cl(cur[k]) * (-1 if k[0] == "S" else 1))[::step])), "time": list(map(float, t[::step]))}}}
        for k in names(mag["coil"])]
    wl = P.calculate_winding_losses(mag, {"name": "x", "conditions": {"ambientTemperature": 40.0},
                                          "excitationsPerWinding": exc}, 100.0)
    P.reset_settings()
    if not isinstance(wl, dict):
        raise RuntimeError(str(wl)[:300])
    per = {}
    for k, p in zip(names(mag["coil"]), wl["windingLossesPerWinding"]):
        g = lambda q: sum((p.get(q) or {}).get("lossesPerHarmonic") or [])  # noqa: E731
        per[k] = dict(dc=(p.get("ohmicLosses") or {}).get("losses", 0.0), skin=g("skinEffectLosses"), prox=g("proximityEffectLosses"))
    return per


def core_loss(mag, turns, f, vm):
    import run_tr2 as r1
    t = np.arange(NPT + 1) / NPT / f
    v = np.append(vm, vm[0])
    v = v - v[:-1].mean()
    lam = np.concatenate([[0], np.cumsum(0.5 * (v[1:] + v[:-1]) * np.diff(t))])
    bpk = 0.5 * np.ptp(lam) / turns / AE
    lm = reduced(m.inductance_matrix(mag, 200e3), names(mag["coil"]), "S1")[0]
    c = r1.core_losses(mag["core"], mag["coil"], f, t, v, lm)
    return bpk, c.get("IGSE"), c.get("Bpk_T")


class Field:
    """B per ampere of each winding in the window section with the gap (finite differences)"""

    def __init__(self, coil, kind, g, h=0.05e-3, pad=4e-3, end=False):
        nx, ny = int(round((fd.XA + pad) / h)), int(round(2 * (fd.YB + pad) / h))
        x, y = (np.arange(nx) + .5) * h, -(fd.YB + pad) + (np.arange(ny) + .5) * h
        X, Y = np.meshgrid(x, y, indexing="ij")
        fer = (X < fd.XC) & (abs(Y) < fd.YB) | (abs(Y) >= fd.YW) & (abs(Y) < fd.YB) & (X < fd.XA) | \
            (X >= fd.XO) & (X < fd.XA) & (abs(Y) < fd.YB)
        if end:         # section through an end turn: only the leg and yoke faces, no outer leg, no gap
            fer = (X < fd.XC) & (abs(Y) < fd.YB)
            g = 0.0
        gap = abs(Y) < g / 2
        fer &= ~(gap & ((X < fd.XC) if kind == "centre" else True))
        nu = np.where(fer, 1 / (MU0 * fd.MUR), 1 / MU0)
        lu = spla.splu(assemble(nu, h, nx, ny, end))
        self.x, self.y, self.B = x, y, {}
        self.turns = coil["turnsDescription"]
        self.len = {k: 0.0 for k in names(coil)}
        self.L = {}
        for k in names(coil):
            J = np.zeros((nx, ny))
            for t in self.turns:
                if t["winding"] != k:
                    continue
                par = {f_["name"]: f_["numberParallels"] for f_ in coil["functionalDescription"]}[k]
                (cx, cy), (dx, dy) = t["coordinates"][:2], t["dimensions"]
                M = (abs(X - cx) < dx / 2) & (abs(Y - cy) < dy / 2)
                J[M] += 1 / par / (M.sum() * h * h)
            A = lu.solve(-J.ravel()).reshape(nx, ny)
            self.B[k] = (np.gradient(A, h, axis=1), -np.gradient(A, h, axis=0))
            self.L[k] = A
        self.par = {f_["name"]: f_["numberParallels"] for f_ in coil["functionalDescription"]}
        from scipy.interpolate import RegularGridInterpolator as RGI
        o = names(coil)
        self.M = np.array([[sum(t["length"] / self.par[j] * float(RGI((x, y), self.L[i])(t["coordinates"][:2])[0])
                                for t in self.turns if t["winding"] == j) for j in o] for i in o])
        self.M = (self.M + self.M.T) / 2
        self.L = {}

    def loss(self, f, cur, length=lambda x: x, strand=None):
        """proximity loss per winding: strands in the transverse field, exact round-wire solution.
        length: part of the turn in this section; strand: replace the copper by litz of this strand diameter"""
        H = {k: np.fft.rfft(v) / NPT * 2 for k, v in cur.items()}
        out = {k: 0.0 for k in cur}
        from scipy.interpolate import RegularGridInterpolator as RGI
        for k in cur:
            ns, d = STRANDS[k[0]]
            litz = ns > 1
            pts, wt = [], []
            for t in self.turns:
                if t["winding"] != k:
                    continue
                (cx, cy), (dx, dy) = t["coordinates"][:2], t["dimensions"]
                o = np.linspace(-0.4, 0.4, 5) if litz else [0.0]
                for a in o:
                    for b in o:
                        pts.append((cx + a * dx, cy + b * dy))
                        wt.append(length(t["length"]) * (ns / 25 if litz else 1))
            pts, wt = np.array(pts), np.array(wt)
            G = {w: [RGI((self.x, self.y), c)(pts) for c in self.B[w]] for w in cur}
            if strand:
                wt, d = wt * (d / strand) ** 2, strand
            for n in range(1, NH):
                w0 = 2 * np.pi * f * n
                bx, by = (sum(H[w][n] * G[w][i] for w in cur) for i in (0, 1))
                b2 = abs(bx) ** 2 + abs(by) ** 2
                z = d / 2 * np.sqrt(-1j * w0 * MU0 / RHO)
                q = np.pi * w0 * MU0 * (d / 2) ** 2 * abs((jv(2, z) / jv(0, z)).imag) / MU0 ** 2
                out[k] += float(np.sum(q * b2 * wt))
        return out


def assemble(nu, h, nx, ny, end=False):
    import scipy.sparse as sp
    idx = np.arange(nx * ny).reshape(nx, ny)
    D = np.zeros((nx, ny))
    r, c, v = [], [], []
    for ax in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[ax], b[ax] = slice(None, -1), slice(1, None)
        a, b = tuple(a), tuple(b)
        g = 2 * nu[a] * nu[b] / (nu[a] + nu[b]) / h / h
        r += [idx[a].ravel(), idx[b].ravel()]
        c += [idx[b].ravel(), idx[a].ravel()]
        v += [g.ravel()] * 2
        D[a] -= g
        D[b] -= g
    for s in ((0, slice(None)), (-1, slice(None)), (slice(None), 0), (slice(None), -1)):
        if not (end and s[0] == 0):     # end section: field parallel to the wall inside the ferrite
            D[s] -= 2 * nu[s] / h / h
    r.append(idx.ravel()); c.append(idx.ravel()); v.append(D.ravel())
    return sp.csc_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(nx * ny,) * 2)


# n = 32: symmetric leakage and the plain turns ratio, the assumption of spice_llc.py (frequencies as there);
# otherwise the coupling of the MKF model (more output voltage, so a higher frequency)
DESIGNS = {
    "LLC flat 64T n32": dict(conv="LLC", build="flat", turns=64, lopen=320e-6, n=32.0),
    "LLC flat 64T model ratio": dict(conv="LLC", build="flat", turns=64, lopen=320e-6),
    "LLC sandwich 64T n32": dict(conv="LLC", build="sandwich", turns=64, lopen=320e-6, lsc=60e-6, n=32.0),
    "DAB flat 60T, one litz": dict(conv="DAB", build="flat", turns=60, lopen=215e-6, sec="S1"),
    "DAB flat 60T, two litz": dict(conv="DAB", build="flat", turns=60, lopen=215e-6, sec="both"),
}
LOADS = (0.0, 5.0, 10.0, 15.0)
RSR = 1.3e-3


def design(a):
    name, kind, loads = a
    d = DESIGNS[name]
    m.load()
    coil, rep = coil_for(d["build"], d["turns"])
    nm, sec = names(coil), d.get("sec", "S1")
    g = gap_for(coil, kind, d["lopen"])
    mag = {"core": core_for(kind, g), "coil": coil}
    L = m.inductance_matrix(mag, 200e3)
    lo, lsc, n, R2 = reduced(L, nm, sec)
    res = dict(gap_mm=g * 1e3, Lopen=lo * 1e6, Lsc=lsc * 1e6, ratio=n, stack_mm=rep["stack_mm"],
               rdc=[float(x) for x in P.calculate_dc_resistance_per_winding(coil, 100.0)], points=[])
    fld, fend = Field(coil, kind, g), Field(coil, kind, g, end=True)
    fl = reduced(fld.M, nm, sec)
    res["fd"] = dict(Lopen=fl[0] * 1e6, Lsc=fl[1] * 1e6, ratio=fl[2])
    lin = 2 * fd.DEPTH
    # what an LCR meter on the primary reads at 200 kHz (sine, 1 A rms), secondary open / one half (or the DAB
    # secondary) shorted: resistance from the end-turn estimate, copper at 100 C
    ph = np.sqrt(2) * np.cos(2 * np.pi * np.arange(NPT) / NPT)
    res["lcr"] = {}
    for lab in ("open", "short"):
        i2 = 0 * ph if lab == "open" else -ph * R2[0, 1] / R2[1, 1]
        s1, s2 = (i2, 0 * i2) if sec == "S1" else (i2 / 2, i2 / 2)
        cur = split(L, nm, ph, s1, s2, 200e3)
        mg = split(L, nm, ph + (s1 + s2) * 2 / d["turns"], 0 * ph, 0 * ph, 200e3)
        bal = {k: cur[k] - mg[k] for k in cur}
        x = [fld.loss(200e3, cur, lambda q: lin), fend.loss(200e3, bal, lambda q: q - lin), fld.loss(200e3, mg, lambda q: q - lin)]
        ds = sum(v["dc"] + v["skin"] for v in mkf_losses(mag, 200e3, cur, ph, lo).values())
        res["lcr"][lab] = dict(R_end=sum(sum(q.values()) for q in x) + ds, R_mkf=sum(
            sum(v.values()) for v in mkf_losses(mag, 200e3, cur, ph, lo).values()), dc_skin=ds)
    for io in loads:
        if d["conv"] == "LLC":
            ls = d.get("lsc", lsc)      # another leakage: keep the open-circuit ratio M / L1 of the model
            if io == 0:
                continue            # no operating point in the control range in this model
            w = llc_wave(lo, ls, d.get("n") or n * math.sqrt((1 - ls / lo) / (1 - lsc / lo)), io, 400.0, 6.4, RSR,
                         ({5.0: 211e3, 10.0: 205e3, 15.0: 201e3} if d.get("n") else {5.0: 317e3, 10.0: 277e3, 15.0: 257e3})[io])
            s1, s2 = w["S1"], w["S2"]
        else:
            w = dab_wave(R2, n, io, 400.0, 6.4, 200e3)
            s1, s2 = (w["is_"], 0 * w["is_"]) if sec == "S1" else (w["is_"] / 2, w["is_"] / 2)
        cur = split(L, nm, w["ip"], s1, s2, w["f"])
        per = mkf_losses(mag, w["f"], cur, w["vm"], lo)
        nof = mkf_losses(mag, w["f"], cur, w["vm"], lo, fringing=False)
        if name.endswith("one litz"):
            per.pop("S2"), nof.pop("S2")
        fdl = {k: v for k, v in fld.loss(w["f"], cur).items() if k in per}
        # better estimate: window field for the 14.4 mm inside the core; outside it the load currents in the end
        # section, plus the magnetizing part (gap field) as in the window
        im = w["ip"] + (s1 + s2) * 2 / d["turns"]
        mg = split(L, nm, im, 0 * im, 0 * im, w["f"])
        bal = {k: cur[k] - mg[k] for k in cur}

        def three_d(strand=None):
            a = fld.loss(w["f"], cur, lambda x: lin, strand)
            b = fend.loss(w["f"], bal, lambda x: x - lin, strand)
            c = fld.loss(w["f"], mg, lambda x: x - lin, strand)
            return {k: a[k] + b[k] + c[k] for k in per}
        fd3, fd3l = three_d(), three_d(0.1e-3)
        bpk, pc, bm = core_loss(mag, d["turns"], w["f"], w["vm"])
        rms = {k: float(np.sqrt(np.mean(v ** 2))) for k, v in cur.items()}
        res["points"].append(dict(io=w["io"], f=w["f"], solved=w["solved"], phi=w.get("phi"), i1=float(np.sqrt(np.mean(w["ip"] ** 2))),
                                  isec=float(np.sqrt(np.mean((s1 + s2) ** 2))), rms=rms, impk=float(np.ptp(im) / 2), bpk=bpk,
                                  bmkf=bm, core=pc, mkf=per, mkf_nofringe=nof, fd_prox=fdl, fd_end=fd3, fd_end_litz=fd3l))
    return name, kind, res


def show(name, kind, r):
    print("%s, %s gap %.2f mm: Lopen %.0f Lsc %.0f uH ratio %.1f stack %.2f mm Rdc %s" % (
        name, kind, r["gap_mm"], r["Lopen"], r["Lsc"], r["ratio"], r["stack_mm"], ["%.4f" % x for x in r["rdc"]]))
    print("  FD matrix: Lopen %(Lopen).0f Lsc %(Lsc).0f uH ratio %(ratio).1f" % r["fd"])
    print("  LCR at 200 kHz, ohm (end-turn estimate / MKF): " + ", ".join(
        "%s %.1f / %.1f" % (k, v["R_end"], v["R_mkf"]) for k, v in r["lcr"].items()))
    for p in r["points"]:
        s = lambda d: sum(sum(x.values()) for x in d.values())  # noqa: E731
        ds = sum(x["dc"] + x["skin"] for x in p["mkf"].values())
        dc0 = sum(x["dc"] for x in p["mkf"].values())
        print("  %4.1f A %3.0f kHz%s I1 %.2f Is %.1f Im pk %.2f B %.0f mT | MKF winding %.2f (dc %.2f, no fringing %.2f) core %.2f |"
              " total with end turns %.2f |"
              " FD prox %.2f vs MKF prox %.2f; with end turns %.2f, 0.1 mm litz %.2f %s %s" % (
                  p["io"], p["f"] / 1e3, "" if p["solved"] else " NOT SOLVED", p["i1"], p["isec"], p["impk"], p["bpk"] * 1e3,
                  s(p["mkf"]), dc0, s(p["mkf_nofringe"]), p["core"], sum(p["fd_end"].values()) + ds + p["core"],
                  sum(p["fd_prox"].values()), s(p["mkf"]) - ds, sum(p["fd_end"].values()), sum(p["fd_end_litz"].values()),
                  "" if p["phi"] is None else "phi %.1f" % p["phi"],
                  {k: "%.2f/%.2f" % (p["fd_prox"][k], p["mkf"][k]["prox"]) for k in p["mkf"]}), flush=True)


if __name__ == "__main__":
    todo = [(n, k, LOADS) for n in DESIGNS for k in ("spacer", "centre")]
    if len(sys.argv) > 1:
        todo = [("DAB flat 60T, two litz", "spacer", (15.0,)), ("LLC flat 64T", "spacer", (15.0,))]
    res = {}
    with ProcessPoolExecutor(10) as ex:
        for n, k, r in ex.map(design, todo):
            show(n, k, r)
            sys.stdout.flush()
            res[n + " / " + k] = r
    if len(sys.argv) == 1:
        (HERE / "out" / "om_losses.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
