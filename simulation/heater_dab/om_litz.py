#!/usr/bin/env python3
"""TR2 rewound with 0.1 mm litz, whole primary first, secondary on top, for the 13.2 nF (4 x 3.3 nF C0G) of the 5.2
board. Step 1: which litz fits, and the leakage (one half shorted) against the insulation thickness between the
windings. Step 2: frequency range and transformer loss with the leakage set to about 60 uH."""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import om_losses as O
from om_losses import m, P

PORTION = m.strand_portion
SERVE = 0.06e-3          # assumed serving / tolerance on the bundle diameter


def use(np_, ns_, ds=0.1e-3, jacket=0.0):
    """replace the primary wire by np_ x 0.1 and the secondary by ns_ x ds litz in the TR2 model; jacket: added to the
    secondary diameter (triple insulation)"""
    m.load()
    base = P.find_wire_by_name("Litz 30x0.1 - Grade 1 - Unserved")
    b2 = P.find_wire_by_name("Litz 30x0.2 - Grade 1 - Unserved") if ds == 0.2e-3 else base
    if not isinstance(base, dict) or "strand" not in base:
        raise RuntimeError("litz wire: %s" % str(base)[:200])
    w = {}
    for key, n, d, bb in (("AWG30", np_, 0.1e-3, base), ("LITZ35", ns_, ds, b2)):
        x = json.loads(json.dumps(bb))
        x["name"] = "Litz %dx%.1f" % (n, d * 1e3)
        x["numberConductors"] = n
        x["outerDiameter"] = {"nominal": P.get_wire_outer_diameter_bare_litz(d, n, 1, "IEC 60317") + SERVE + (jacket if key == "LITZ35" else 0.0)}
        w[key] = json.dumps(x)
    m._wire_json = lambda name: w[name]
    O.STRANDS.update(P=(np_, 0.1e-3), S=(ns_, ds))


def coil(turns, ins, thk):
    return m.build_coil(ns=2, na=turns, pa_par=1, nb=0, tape_layers=0, extra_gap=ins, pitch_factor=1.0, litz_thk=thk,
                        sec_order="bifilar", radial_width=4.7e-3)


def geom(a):
    np_, ns_, thk, turns = a
    use(np_, ns_)
    out = []
    for ins in (0.1e-3, 0.4e-3, 0.8e-3):
        try:
            c, r = coil(turns, ins, thk)
        except ValueError as e:
            out.append((ins, None, str(e)))
            continue
        L = m.inductance_matrix({"core": O.core_for("spacer", 0.88e-3), "coil": c}, 200e3)
        x = O.reduced(L, O.names(c), "S1")
        out.append((ins, r["stack_mm"], x[1] * 1e6, x[0] * 1e6))
    return a, m.wire_od("AWG30") * 1e3, r["PA"]["layers"] if "r" in dir() else None, r["S"]["axial_extent_mm"] if "r" in dir() else None, out


def secondary(a):
    """leakage and stack against the insulation for one secondary wire: pressed flat, round, or triple insulated"""
    label, ns_, thk, jacket, turns = a
    use(20, ns_, jacket=jacket)
    h = thk or m.wire_od("LITZ35")
    out = []
    for ins in (0.1e-3, 0.2e-3, 0.3e-3, 0.4e-3, 0.6e-3):
        try:
            c, r = coil(turns, ins, thk)      # thk None: round bundle, h high and h wide
        except ValueError as e:
            out.append("ins %.1f: %s" % (ins * 1e3, e))
            continue
        x = O.reduced(m.inductance_matrix({"core": O.core_for("spacer", 1.0e-3), "coil": c}, 200e3), O.names(c), "S1")
        out.append("ins %.1f: stack %.2f Lsc %.1f (width %.1f)" % (
            ins * 1e3, r["stack_mm"], x[1] * 1e6, r["S"]["axial_extent_mm"]))
    return "%d T, secondary %dx0.1 %s, height %.2f mm: " % (turns, ns_, label, h * 1e3) + "; ".join(out)


def margins(mg):
    """keep the primary `mg` away from both flanges (margin tape); the secondary is centred anyway"""
    m.strand_portion = lambda n, t, p, x, y0, y1, pf, *w: PORTION(n, t, p, x, y0 + mg, y1 - mg, pf, *w)


def margin_fit(a):
    np_, ns_, turns, mg, ins = a
    use(np_, ns_)
    margins(mg)
    try:
        c, r = coil(turns, ins, None)
    except ValueError as e:
        return "%s: %s" % (a, e)
    x = O.reduced(m.inductance_matrix({"core": O.core_for("spacer", 1.0e-3), "coil": c}, 200e3), O.names(c), "S1")
    w = r["S"]["axial_extent_mm"]
    return ("primary %dx0.1 (OD %.2f), secondary %dx0.1, %d T, %d layers of %d, margin %.1f, ins %.2f: stack %.2f Lsc %.1f, creepage "
            "primary margin + secondary side %.1f mm" % (np_, m.wire_od("AWG30") * 1e3, ns_, turns, r["PA"]["layers"],
            r["PA"]["turns_per_layer"], mg * 1e3, ins * 1e3, r["stack_mm"], x[1] * 1e6, mg * 1e3 + (15.8 - w) / 2))


def margin_loss(a):
    """as final(), margin tape build with a round secondary, one load point"""
    np_, ns_, mg, ins, plain, io = a
    use(np_, ns_)
    margins(mg)
    O.RSR = 19.5e-3
    O.coil_for = lambda b, t: coil(t, ins, None)
    d = dict(conv="LLC", build="", turns=66, lopen=320e-6)
    if plain:
        d["n"] = 33.0
    tag = "margin tape %dx0.1 / %dx0.1, %s ratio, %.0f A" % (np_, ns_, "plain" if plain else "model", io)
    O.DESIGNS = {tag: d}
    return O.design((tag, "spacer", (io,)))


def final(a):
    """losses at 400 V / 6.4 V with the 5.2 rectifier FETs (19.5 mohm hot, assumed)"""
    turns, ins, kind, plain, tag = a
    use(20, 140)
    O.RSR = 19.5e-3
    O.coil_for = lambda b, t: coil(t, ins, 1.25e-3)
    d = dict(conv="LLC", build="", turns=turns, lopen=320e-6)
    if plain:
        d["n"] = turns / 2.0
    O.DESIGNS = {tag: d}
    return O.design((tag, kind, (5.0, 10.0, 15.0)))


def rng(a):
    """frequency for 6.4 V"""
    import spice_llc as S
    tag, lo, lsc, n, vdc, io, f0 = a
    r = S.solve(dict(S.BASE, lopen=lo, lsc=lsc, n=n, vdc=vdc, io=io, vo=6.4, rsr=19.5e-3, f0=f0))
    return a, r["f"] / 1e3, r["io"], r["solved"], r["v_on"], r["i1pk"]


def ranges(k, builds):
    out = []
    for tag, lo, lsc, n in builds:
        for v, df in ((380.0, 0.9), (400.0, 1.0), (420.0, 1.1)):
            for io, di in ((1.0, 1.15), (5.0, 1.08), (15.0, 1.0)):
                out.append((tag, lo, lsc, n, v, io, k * df * di))
    return out


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "fit":
        c = [(n, 140, 1.25e-3, 64) for n in (20, 30, 40, 50)] + [(20, 140, 1.25e-3, 66), (20, 200, 1.25e-3, 64)]
        with ProcessPoolExecutor(6) as ex:
            for a, od, nl, ax, o in ex.map(geom, c):
                print("primary %dx0.1 (OD %.2f, %s layers) %d T, secondary %dx0.1 (4 wires %.1f mm of 15.8):" % (
                    a[0], od, nl, a[3], a[1], ax or 0),
                    "; ".join("ins %.1f: %s" % (x[0] * 1e3, "stack %.2f Lsc %.0f Lo %.0f" % x[1:] if x[1] else x[2]) for x in o), flush=True)
    if step == "secondary":
        c = [("pressed flat", 140, 1.25e-3, 0, 66), ("round", 140, None, 0, 66)]
        c += [("triple insulated (0.1 mm jacket assumed)", n, None, 0.2e-3, t) for n in (100, 80) for t in (66, 64)]
        with ProcessPoolExecutor(3) as ex:
            print("\n".join(ex.map(secondary, c)))
    if step == "margin":
        c = [(*b, i) for b in ((10, 140, 66, 3.0e-3), (10, 140, 64, 3.8e-3), (10, 100, 66, 3.3e-3), (12, 100, 64, 3.3e-3))
             for i in (0.17e-3, 0.3e-3, 0.4e-3)]
        with ProcessPoolExecutor(4) as ex:
            print("\n".join(ex.map(margin_fit, c)), flush=True)
    if step == "margin_loss":
        jobs = [(10, 100, 3.3e-3, 0.4e-3, pl, io) for pl in (True, False) for io in (5.0, 10.0, 15.0)]
        res = {}
        with ProcessPoolExecutor(6) as ex:
            for n, k, r in ex.map(margin_loss, jobs):
                O.show(n, k, r)
                res[n + " / " + k] = r
        (O.HERE / "out" / "om_litz_margin.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    if step == "margin_range":
        r = json.loads((O.HERE / "out" / "om_litz_margin.json").read_text())
        a = next(iter(r.values()))
        jobs = [(t, a["Lopen"] * 1e-6, a["Lsc"] * 1e-6, n, v, io, k * df) for t, n, k in (("plain", 33.0, 180e3), ("model", a["ratio"], 210e3))
                for v, df in ((380.0, 0.9), (420.0, 1.15)) for io in (5.0, 15.0)]
        with ProcessPoolExecutor(8) as ex:
            for a, f, io, ok, von, pk in ex.map(rng, jobs):
                print("margin tape, %s ratio, %.0f V, %.0f A: %.0f kHz%s" % (a[0], a[4], a[5], f, "" if ok and von < 60 else
                      " (%s, Vds at turn-on %.0f V)" % ("ok" if ok else "NOT SOLVED", von)))
    if step == "loss":
        jobs = [(t, 0.8e-3, k, pl, "litz %d T %s" % (t, "plain ratio" if pl else "model ratio"))
                for t in (64, 66) for pl in (True, False) for k in ("spacer", "centre")]
        res = {}
        with ProcessPoolExecutor(8) as ex:
            for n, k, r in ex.map(final, jobs):
                O.show(n, k, r)
                res[n + " / " + k] = r
        (O.HERE / "out" / "om_litz.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    if step == "range":
        r = json.loads((O.HERE / "out" / "om_litz.json").read_text())
        g = lambda k: (r[k]["Lopen"] * 1e-6, r[k]["Lsc"] * 1e-6)  # noqa: E731
        a, b = r["litz 64 T model ratio / spacer"], r["litz 66 T model ratio / spacer"]
        jobs = ranges(185e3, [("present, plain ratio", 320e-6, 60e-6, 32.0), ("litz 64 T, plain ratio", *g("litz 64 T plain ratio / spacer"), 32.0),
                              ("litz 66 T, plain ratio", *g("litz 66 T plain ratio / spacer"), 33.0)])
        jobs += ranges(235e3, [("present, model ratio", 320e-6, 60e-6, 27.3), ("litz 64 T, model ratio", a["Lopen"] * 1e-6, a["Lsc"] * 1e-6, a["ratio"]),
                               ("litz 66 T, model ratio", b["Lopen"] * 1e-6, b["Lsc"] * 1e-6, b["ratio"])])
        tab = {}
        with ProcessPoolExecutor(12) as ex:
            for a, f, io, ok, von, pk in ex.map(rng, jobs):
                tab.setdefault(a[0], []).append("%.0fV/%.0fA %.0f%s" % (a[4], a[5], f, "" if ok and von < 60 else " (%s Vds %.0f V)" % ("ok" if ok else "NOT SOLVED", von)))
        for k, v in tab.items():
            print("%-24s kHz: " % k + ", ".join(v))
