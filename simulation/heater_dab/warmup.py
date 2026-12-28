#!/usr/bin/env python3
"""LLC frequency and loss at a 20 A output limit while the output rises, and filament warm-up at a current limit.
Filament (assumed): R ~ T^1.47 (cold = hot/7), radiation ~ T^4, heat capacity set for 11 s to 90 % of the final
resistance on a stiff 6.4 V supply."""
from concurrent.futures import ThreadPoolExecutor

from spice_llc import BASE, NEW, solve

TH, T0, RH = 1100.0, 293.0, 6.4 / 15


def warm(ilim, cth, vset=6.4, dt=2e-3, tmax=200.0):
    """(time to 90 % resistance, time to 4.5 V, first voltage)"""
    T, t, t45, v0 = T0, 0.0, None, None
    while t < tmax:
        r = RH * (T / TH) ** 1.47
        v = min(vset, ilim * r)
        v0 = v0 or v
        t45 = t45 if t45 is not None or v < 4.5 else t
        if r > 0.9 * RH:
            return t, t45, v0
        T += dt / cth * (v * v / r - vset ** 2 / RH * (T ** 4 - T0 ** 4) / (TH ** 4 - T0 ** 4))
        t += dt
    return None, t45, v0


if __name__ == "__main__":
    lo, hi = 0.01, 20.0
    for _ in range(30):
        c = (lo + hi) / 2
        lo, hi = (c, hi) if (warm(1e9, c)[0] or 1e9) < 11.0 else (lo, c)
    print("heat capacity %.2f J/K" % c)
    for i in (1e9, 60.0, 40.0, 30.0, 20.0, 17.0):
        t, t45, v0 = warm(i, c)
        print("limit %6s A: starts at %.1f V, 4.5 V after %.1f s, 90 %% resistance after %s s" % (
            "none" if i > 1e6 else "%.0f" % i, v0, t45 if t45 is not None else -1, "%.1f" % t if t else ">200"))
    pts = [(tag, v, f) for tag in ("now", "new SR") for v, f in ((0.6, 640e3), (1.2, 600e3), (3.0, 450e3), (6.4, 185e3))]
    def one(p):
        o = dict(BASE, **(NEW if p[0] != "now" else {}), vo=p[1], io=20.0, f0=p[2], periods=150)
        try:
            return solve(o, tol=0.4)
        except RuntimeError as e:
            return str(e)
    with ThreadPoolExecutor(4) as ex:
        for p, r in zip(pts, ex.map(one, pts)):
            print("LLC %-6s Vo %.1f V 20 A: " % p[:2] + (r if isinstance(r, str) else
                  "f %.0f kHz  Io %.1f%s  loss %.1f W  I1 %.2f/%.2f A  Vds on %.0f V" % (
                      r["f"] / 1e3, r["io"], "" if r["solved"] else " (NOT SOLVED)", r["loss"], r["i1rms"], r["i1pk"], r["v_on"])))
