#!/usr/bin/env python3
"""Trim of the TR2 leakage: k of the primary turns (in series, 20 x 0.1 litz) moved from the last inner layer to on top
of the secondary or beside it. MKF leakage with one secondary half shorted, 2-D finite differences as a check."""
from concurrent.futures import ProcessPoolExecutor

import om_litz as Z
import om_losses as O
from om_losses import m


def one(a):
    turns, ins, k, place = a
    Z.use(20, 140)
    c, r = Z.coil(turns, ins, 1.25e-3)
    pa = [t for t in c["turnsDescription"] if t["winding"] == "PA"]
    s = [t for t in c["turnsDescription"] if t["winding"] != "PA"]
    od, xs = pa[0]["dimensions"][0], s[0]["coordinates"][0]
    half = r["S"]["axial_extent_mm"] / 2e3
    for i, t in enumerate(pa[len(pa) - k:] if k else []):
        side = 1 if i % 2 else -1
        if place == "top":
            x, y = xs + 1.25e-3 / 2 + 0.06e-3 + od / 2, (i - (k - 1) / 2) * od
        else:
            x, y = xs, side * (half + 0.2e-3 + od / 2 + (i // 2) * od)
        t["coordinates"] = [x, y]
        t["length"] = m.turn_length(x, c["bobbin"])
    core = O.core_for("spacer", 0.95e-3)
    L = m.inductance_matrix({"core": core, "coil": c}, 200e3)
    lo, ls, n, _ = O.reduced(L, O.names(c), "S1")
    f = O.reduced(O.Field(c, "spacer", 0.95e-3, h=0.1e-3).M, O.names(c), "S1")
    stack = r["stack_mm"] + (0.06 + od * 1e3 if place == "top" and k else 0)
    return a, ls * 1e6, f[1] * 1e6, lo * 1e6, (ls and (1 - ls / lo) ** 0.5 / n), stack


if __name__ == "__main__":
    jobs = [(t, i, k, p) for t, i in ((64, 0.8e-3), (66, 0.8e-3), (66, 0.4e-3)) for p in ("beside", "top") for k in (0, 2, 4, 6, 8)]
    with ProcessPoolExecutor(8) as ex:
        last = None
        for a, ls, lf, lo, g, st in ex.map(one, jobs):
            if (a[0], a[1], a[3]) != last:
                print("%d T total, insulation %.1f mm, k turns %s the secondary:" % (a[0], a[1] * 1e3, a[3]))
                last = (a[0], a[1], a[3])
            print("   k %d: Lsc MKF %.1f, FD %.1f uH, Lopen %.0f, open ratio 1:%.1f, stack %.2f mm" % (a[2], ls, lf, lo, 1 / g, st), flush=True)
