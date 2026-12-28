#!/usr/bin/env python3
"""heater_dab.png from out/*.csv and out/run/wave_wave.dat (run run_heater_dab.py first)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

H = Path(__file__).resolve().parent
O = H / "out"
INK, MUTED = "#191919", "#666666"
C = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": "#cccccc", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec",
                     "axes.titlelocation": "left", "axes.titlesize": 10})


def rows(name):
    return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(O / (name + ".csv")))]


def loss(r):
    return r["p_pfet"] + r["p_wind"] + r["p_sfet"] + r["p_hard"]


fig, ax = plt.subplots(2, 2, figsize=(11, 7.4), constrained_layout=True)
a = ax[0, 0]
fr = [r for r in rows("freq") if r["dtp"] == 250e-9]
f = [r["fsw"] / 1e3 for r in fr]
a.axhspan(20, 30, color="#f0f0f0", zorder=0)
a.text(152, 28.3, "20–30° target", color=MUTED)
for key, c, n in (("phi_eff", C[0], "at the bridge voltages"), ("phi_cmd", C[1], "gate command")):
    y = [r[key] for r in fr]
    a.plot(f, y, color=c, lw=2, marker="o", ms=5, label=n)
a.set(title="Phase shift at 15 A, 60 µH, 400 V → 6.4 V", xlabel="switching frequency, kHz", ylabel="degrees")
a.legend(frameon=False, loc="upper left")

a = ax[0, 1]
ld, op, pk = rows("load"), rows("options"), rows("pick")
sel = [("today's FET, 320 µH, 300 kHz", [r for r in ld if r["fsw"] == 300e3 and r["dtp"] == 250e-9]),
       ("today's FET, 320 µH, 150 kHz", [r for r in ld if r["fsw"] == 150e3 and r["dtp"] == 250e-9]),
       ("600 mΩ FET, 320 µH, 200 kHz", [r for r in pk if r["lopen"] == 320e-6]),
       ("600 mΩ FET, 160 µH, 300 kHz", [r for r in pk if r["lopen"] == 160e-6])]
for (n, s), c in zip(sel, C):
    a.plot([r["iload"] for r in s], [loss(r) for r in s], color=c, lw=2, marker="o", ms=5, label=n)
a.set(title="Simulated loss (no core, gate or real ac winding loss)", xlabel="load, A", ylabel="W", ylim=(0, None))
a.legend(frameon=False)

w = np.array([[float(x) for x in l.split()] for l in (O / "run/wave_wave.dat").read_text().splitlines()])
t = (w[:, 0] - w[0, 0]) * 1e6
a = ax[1, 0]
a.plot(t, w[:, 4], color=C[0], lw=2, label="half bridge")
a.plot(t, w[:, 5], color=C[1], lw=2, label="secondary bridge × 32")
a.set(title="300 kHz, 15 A, 600 mΩ FET, 320 µH: winding voltages", xlabel="µs", ylabel="V", ylim=(-330, 330))
a.legend(frameon=False, loc="upper right", ncols=2)
a = ax[1, 1]
a.plot(t, w[:, 1], color=C[0], lw=2, label="primary")
a.plot(t, w[:, 2], color=C[1], lw=2, label="secondary / 32")
a.plot(t, w[:, 3], color=C[2], lw=2, label="magnetizing")
a.set(title="Same point: currents", xlabel="µs", ylabel="A", ylim=(-1.15, 1.15))
a.legend(frameon=False, loc="upper right", ncols=3)
fig.savefig(H / "heater_dab.png", dpi=130)
