#!/usr/bin/env python3
"""Cooling plate as it fits on the 5.3 board: temperature with heat spreading in the sheet (finite differences, 2 mm grid).

    python3 simulation/pfc_fc/plate_2d.py

The plate stands at x 6.7-8.7 from y -69.2 (4 mm from the isolated UART) to 18.5, so 87.7 mm. Heat enters where the two bars (six EPC2019) and Q7 / Q19
touch it. Same losses and film coefficients as plate_thermal.py. Counted as lost: 75 % of the west face behind the PFC board, 50 % of the
east face beside the bulk capacitors (7.4 mm away, 45 mm high)."""
import os
import sys

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "pfc"))
import plate  # noqa: E402
import plate_thermal as p  # noqa: E402
from fet_frequency_study import losses  # noqa: E402

L, D, K, TA, Z0 = (plate.Y1 - plate.Y0) / 1e3, 2e-3, 150., 70., plate.Z0 / 1e3


def run(H, t, fins, P, scale=1., eps=.85):
    """fins: number, length up the plate, depth, all above z = 48 mm. scale: every thermal resistance times this"""
    nx, ny, dT = int(L / D), int(H / D), 40.
    X, Y = (np.arange(nx) + .5) * D, (np.arange(ny) + .5) * D + Z0          # Y: height above the board
    at = lambda y0, y1, z0, z1: ((X > (y0 + 69.2) / 1e3) & (X < (y1 + 69.2) / 1e3))[:, None] & ((Y > z0 / 1e3) & (Y < z1 / 1e3))[None, :]  # noqa: E731
    pf, src = p.tot(losses("EPC2019", 300e3, 33e-6, P, 230.)), np.zeros((nx, ny))
    fet = at(-21.2, -1, 20.5, 24) | at(-21.2, -1, 28, 32)
    src[fet] += (pf + p.PSLOW_540 * (P / 540) ** 2) / fet.sum()
    for y in plate.FET.values():
        q = at(y - 5, y + 5, 5, 20)
        src[q] += p.PDAB_400 * (P / 540) ** 2 / 2 / q.sum()
    west, east = at(-37, 17, 0, 45), at(-36.5, 15.6, 0, 45)
    for _ in range(6):
        Ts, T0 = 273 + TA + dT, 273 + TA
        hr, hc = eps * .5 * 5.67e-8 * (Ts ** 2 + T0 ** 2) * (Ts + T0), 1.42 * (dT / H) ** .25
        g = (hc + hr) * D * D * (2 - .75 * west - .5 * east)
        if fins:
            g[:, (Y > .048) & (Y < .048 + fins[1])] += 2 * fins[0] * fins[2] * fins[1] * hc * .8 / (nx * round(fins[1] / D))
        g /= scale
        A, n = lil_matrix((nx * ny,) * 2), lambda i, j: i * ny + j
        for i in range(nx):
            for j in range(ny):
                A[n(i, j), n(i, j)] += g[i, j]
                for a, c in ((i + 1, j), (i, j + 1)):
                    if a < nx and c < ny:
                        for u, v, s in ((n(i, j), n(i, j), 1), (n(a, c), n(a, c), 1), (n(i, j), n(a, c), -1), (n(a, c), n(i, j), -1)):
                            A[u, v] += s * K * t
        T = spsolve(A.tocsr(), src.ravel()).reshape(nx, ny)
        dT = (T.mean() + dT) / 2
    hot = TA + T[fet].max()
    return hot, hot + pf / 6 * p.R_FET[p.PAD] * scale


print("at 70 C ambient, 300 kHz, 33 uH: plate behind the FETs / junction (limit 150), in brackets with every thermal resistance 30 % higher")
for name, *a in (("45 mm high, flat", .045, 2e-3, None), ("75 mm, flat", .075, 2e-3, None), ("75 mm, 8 fins 26 x 20 mm above the capacitors", .075, 2e-3, (8, .026, .020)),
                 ("90 mm, flat", .090, 2e-3, None), ("90 mm, 8 fins 40 x 20 mm above the capacitors", .090, 2e-3, (8, .040, .020))):
    print(f"  88 x {name:50s}" + "   ".join(f"{P:.0f} W: {a0:.0f} / {a1:.0f} ({b1:.0f})" for P, (a0, a1), (_, b1) in ((P, run(*a, P), run(*a, P, 1.3)) for P in (350., 540.))))
print("surface of the 90 mm plate, 350 W: " + ", ".join(f"{n} {run(.090, 2e-3, None, 350., 1., e)[1]:.0f} ({run(.090, 2e-3, None, 350., 1.3, e)[1]:.0f})" for n, e in (("black anodised", .85), ("bare aluminium", .08))))
