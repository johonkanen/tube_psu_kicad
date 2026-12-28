#!/usr/bin/env python3
"""Inductance of the three commutation loops from the filled copper of the board.

    tools/p2k/bin/kipy tools/pfc/export_copper.py copper.json && python3 simulation/pfc_fc/loop_inductance.py copper.json

Thin-sheet filament model at high frequency (current set by inductance only): B.Cu and In4 as grids of cells, 1 A impressed through the
high-side FET. FETs and the two 1210 capacitors of side A are shorts: the FET a sheet over its pads at 0.2 mm, the capacitor a strip at
0.4 mm over the board. Not counted: third capacitors on side B (they lower the value), package and capacitor inductance beyond these
strips. In4 carries only the eddy currents; every net on it is separate."""
import json
import sys

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from shapely import contains_xy
from shapely.geometry import Polygon
from shapely.ops import unary_union

A = 0.4                                                                   # grid [mm]
SH = [dict(p, poly=Polygon(p["rings"][0], p["rings"][1:]).buffer(0)) for p in json.load(open(sys.argv[1]))]
UQ = (17.75, 26.25, 33.15)
CAPS = {"DC+": (11.20, 14.41), "C1P": (20.85, 24.07), "C2P": (28.30, 30.61)}
WC = {"DC+": 2.7, "C1P": 2.7, "C2P": 1.8}
CELLS = [("DC+", "C1P", "C1N", "GND", 0), ("C1P", "C2P", "C2N", "C1N", 1), ("C2P", "SW", "SW", "C2N", 2)]


def kernel(nmax, dzs, a):
    """Mutual inductance [nH] of two square cells carrying current along x, averaged over their widths: table [dz][dx][dy]"""
    q = (np.arange(60) + .5) / 60                                         # width difference, triangular weight, dense near 0
    s = q ** 2
    w = (1 - s) * 2 * q / 60
    dx = np.arange(nmax) * a
    f = lambda z, r: z * np.arcsinh(z / r) - np.sqrt(z * z + r * r)       # noqa: E731
    T = {}
    for dz in dzs:
        t = np.zeros((nmax, nmax))
        for sg in (1, -1):
            r = np.sqrt((np.arange(nmax)[:, None] * a + sg * s * a) ** 2 + dz ** 2) + 1e-9
            z = dx[:, None, None]
            m = f(z + a, r) - 2 * f(z, r) + f(z - a, r)
            t += (m * w).sum(-1) / 1
        T[round(dz, 3)] = 0.1 * t                                          # mu0 / 4 pi = 0.1 nH/mm
    return T


def loop(k, h, plane=True, a=A):
    hi, src, lo, ret, q = CELLS[k]
    nets = {hi, src, lo, ret}
    u0, u1 = {0: (9.6, 26.0), 1: (17.0, 33.4), 2: (25.4, 36.6)}[k]
    v0, v1 = 19.6, 32.4
    us, vs = np.arange(u0 + a / 2, u1, a), np.arange(v0 + a / 2, v1, a)
    X, Y = np.meshgrid(us, vs, indexing="ij")
    own = lambda n, lay: (lambda p: contains_xy(p, X, Y))(unary_union([s["poly"] for s in SH if s["net"] == n and s["layer"] == lay]))  # noqa: E731
    nid, sheets = [0], []

    def sheet(mask, z, ids=None):
        i = -np.ones(X.shape, int)
        i[mask] = np.arange(mask.sum()) + nid[0]
        nid[0] += int(mask.sum())
        sheets.append((i, z))
        return i

    fet = (abs(X - UQ[q]) < .55) & (Y > 28.2) & (Y < 31.6)                 # the interleaved fingers under the driven FET would short the port
    B = {n: sheet(own(n, "B.Cu") & ~fet, 0.0) for n in nets}
    if plane:
        for n in ("GND", "C1P", "C1N", "C2P", "C2N", "SW"):
            m = own(n, "In4.Cu")
            if m.any():
                sheet(m, -h)
    br = []                                                                # from, to, x index, y index, z, direction
    for i, z in sheets:
        for ax in (0, 1):
            p, n = (i[:-1], i[1:]) if ax == 0 else (i[:, :-1], i[:, 1:])
            for x, y in zip(*np.where((p >= 0) & (n >= 0))):
                br.append((p[x, y], n[x, y], x, y, z, ax))

    def bridge(na, nb, mask, z, ax):
        """strip at height z over mask, tied to the copper of both nets where they overlap"""
        i = -np.ones(X.shape, int)
        both = mask & ((B[na] >= 0) | (B[nb] >= 0))
        i[both] = np.where(B[na] >= 0, B[na], B[nb])[both]
        free = mask & ~both
        i[free] = np.arange(free.sum()) + nid[0]
        nid[0] += int(free.sum())
        out = []
        for x2 in (0, 1):
            p, n = (i[:-1], i[1:]) if x2 == 0 else (i[:, :-1], i[:, 1:])
            fr = free[:-1] | free[1:] if x2 == 0 else free[:, :-1] | free[:, 1:]
            for x, y in zip(*np.where((p >= 0) & (n >= 0) & fr)):
                out.append((p[x, y], n[x, y], x, y, z, x2))
        return out

    for top, bot in ((hi, ret), (src, lo)):
        if top != bot:
            for uc in CAPS[top]:
                br += bridge(top, bot, (abs(X - uc) < WC[top] / 2) & (abs(Y - 26) < 1.6), 0.4, 1)
    low = bridge(lo, ret, (abs(X - UQ[q]) < 1.0) & (Y > 21.2) & (Y < 23.5), 0.2, 0)
    high = bridge(hi, src, (abs(X - UQ[q]) < 1.0) & (Y > 28.5) & (Y < 31.0), 0.2, 0)
    # port: a cut through the middle of the high-side sheet, where nothing else crosses
    cut = np.argmin(abs(us - UQ[q]))
    br += low + high
    nn = nid[0]
    P, N, IX, IY, Z, D = (np.array(c) for c in zip(*br))
    nb = len(br)
    zs = sorted({round(abs(p - q_), 3) for p in set(Z) for q_ in set(Z)})
    T = kernel(max(X.shape) + 2, zs, a)
    L = np.zeros((nb, nb))
    zk = np.round(np.abs(Z[:, None] - Z[None]), 3)
    dx, dy = np.abs(IX[:, None] - IX[None]), np.abs(IY[:, None] - IY[None])
    for z in zs:
        for ax in (0, 1):
            m = (zk == z) & (D[:, None] == ax) & (D[None] == ax)
            L[m] = T[z][dx[m], dy[m]] if ax == 0 else T[z][dy[m], dx[m]]
    portset = np.zeros(nb, bool)
    portset[nb - len(high):] = True
    portset &= (D == 0) & (IX == cut)
    # the port branches get a common voltage of 1: solve L x = A^T phi + e, A x = 0
    M = np.zeros((nn, nb))
    M[P, np.arange(nb)] -= 1
    M[N, np.arange(nb)] += 1
    e = portset.astype(float)
    c = cho_factor(L + 1e-7 * np.eye(nb))
    LiM, Lie = cho_solve(c, M.T), cho_solve(c, e)
    S = M @ LiM
    S += 1e-9 * np.trace(S) / nn * np.eye(nn)
    x = Lie - LiM @ np.linalg.solve(S, M @ Lie)
    return 1 / (e @ x), nb


def check():
    """Straight strip 40 x 4 mm from the same kernel against the closed formula, and the pair of strips 0.4 mm apart against mu0 h l / w"""
    n, m, a = 100, 10, 0.4
    T = kernel(n + 1, (0.0, 0.4), a)
    x, y = [g.ravel() for g in np.meshgrid(np.arange(n), np.arange(m), indexing="ij")]
    K = [t[abs(x[:, None] - x[None]), abs(y[:, None] - y[None])] for t in (T[0.0], T[0.4])]
    out = []
    for k in (K[0], 2 * (K[0] - K[1])):                                    # current free to spread over the width, equal along the length
        G = np.zeros((m, m))
        for i in range(m):
            for j in range(m):
                G[i, j] = k[np.ix_(y == i, y == j)].sum()
        out.append(1 / np.linalg.solve(G, np.ones(m)).sum())
    print(f"check: strip 40 x 4 mm {out[0]:.1f} nH (formula {0.2 * 40 * (np.log(2 * 40 / 4) + .5):.1f}); pair 0.4 mm apart {out[1]:.2f} nH (below the parallel-plate {1.2566 * .4 * 40 / 4:.2f} because of the edges)")


check()
for h, t in ((0.11, "0.10 mm prepreg"), (0.22, "0.21 mm prepreg"), (0.11, "no copper on In4")):
    r = [loop(k, h, not t.startswith("no")) for k in range(3)]
    print(f"{t:18s} " + "  ".join(f"cell {k + 1}: {l:5.2f} nH" for k, (l, _) in enumerate(r)) + f"   ({max(n for _, n in r)} branches)")
if "--grid" in sys.argv:
    print("grid 0.33 mm        " + "  ".join(f"cell {k + 1}: {loop(k, .11, True, .33)[0]:5.2f} nH" for k in range(3)))

# capacitance the plane adds: overlap of B.Cu with other nets on In4, 0.10 mm, er 4.1; each node steps by 133 V, C*V^2 per up and down
STEPS = {"C1P": 1, "C1N": 1, "C2P": 2, "C2N": 2, "SW": 3, "DC+": 0, "GND": 0}
top = {n: unary_union([s["poly"] for s in SH if s["net"] == n and s["layer"] == "B.Cu"]) for n in STEPS}
inn = {n: unary_union([s["poly"] for s in SH if s["net"] == n and s["layer"] == "In4.Cu"]) for n in STEPS}
tot = 0
for n in STEPS:
    if STEPS[n]:
        c = 8.854e-3 * 4.1 / .1 * sum(top[n].intersection(inn[m]).area for m in STEPS if m != n)      # pF
        p = c * 1e-12 * 133.3 ** 2 * 300e3 * STEPS[n]
        tot += p
        print(f"{n}: {c:4.0f} pF to other nets on In4, at most {p:.2f} W")
print(f"together at most {tot:.2f} W at 300 kHz (hard switching)")
