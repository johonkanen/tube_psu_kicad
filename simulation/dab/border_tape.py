#!/usr/bin/env python3
"""TR3 option B with 3 mm border (margin) tape in the 12.4 mm chamber: fit, leakage and phase shift.
Served litz 135 x 0.071 on both windings, both tight against the divider (or the tape). Leakage = MKF value times the
end-turn factor of fd_leakage.py ("best" of DAB_TRANSFORMER.md); phase shift at 400 W, 400 V -> 420 V, 140 kHz."""
import math
from concurrent.futures import ProcessPoolExecutor

import om_dab as D
import run_dab as R

S = "Litz 135x0.071 - Grade 1 - Single Served"
T = next(iter(D.TIW_LITZ))
CASES = [("TIW secondary, no tape", 20, 21, T, 0.0, 0.0), ("served, no tape", 20, 21, S, 0.0, 0.0),
         ("served, 3 mm at the outer flange", 20, 21, S, 0.0, 3.0), ("served, 3.5 mm at the outer flange", 20, 21, S, 0.0, 3.5),
         ("served, 3 mm at the divider", 20, 21, S, 3.0, 0.0), ("served, 3 mm at the divider", 19, 20, S, 3.0, 0.0),
         ("TIW secondary, 3 mm at the outer flange", 20, 21, T, 0.0, 3.0)]


def one(a):
    tag, np_, ns, ws, inner, outer = a
    w = R.windings_new(np_, ns, S, ws, align="div", tpl=(7, 7))
    y0, y1 = w[1]["y"]
    w[1]["y"] = (y0 + inner * 1e-3, y1 - outer * 1e-3)
    c, rep = D.build_coil(w)
    q = rep["windings"][1]
    mkf = D.leakage_sc(D.inductance_matrix({"core": D.make_core("new", "none", 0.0), "coil": c}, R.F_MAIN))
    l = mkf * R.er_factor(c)[0]
    p = 200.0 * 210.0 * np_ / ns / (2 * math.pi * R.F_MAIN * l)
    phi = math.pi / 2 * (1 - math.sqrt(1 - 4 * R.POUT / p / math.pi))
    return "%-40s %d:%d  sec %d layers of %d, %.2f mm of 6.1%s; Lsc %.1f uH (MKF %.1f), %.1f deg at 400 W" % (
        tag, np_, ns, q["layers"], q["turns_per_layer"], q["build_with_tape_mm"], "" if q["fits"] else " DOES NOT FIT",
        l * 1e6, mkf * 1e6, math.degrees(phi))


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        print("\n".join(ex.map(one, CASES)))
