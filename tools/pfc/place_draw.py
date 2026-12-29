"""Picture of the placement, called by place_check.py (system python)."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

COL = {"DC+": "#c0392b", "C1P": "#e67e22", "C2P": "#e0b000", "SW": "#8e44ad", "BAL3": "#b48ad0", "C2N": "#2e9e5b", "C1N": "#1f9ea8", "AC1": "#d6308a", "AC2": "#7a4a2b", "GND": "#333333", "sig": "#3a78c2", None: "#aaaaaa"}
d = json.load(sys.stdin)
fig, ax = plt.subplots(1, 2, figsize=(24, 11.2))
for a, s, t in zip(ax, "BA", ("Side B (front), facing west", "Side A (back), facing the plate, seen through the board from side B")):
    a.add_patch(Polygon([(0, d["V_MIN"]), (d["L"], d["V_MIN"]), (d["L"], d["V_TAB"]), (d["L_TAB"], d["V_TAB"]), (d["L_TAB"], d["H"]), (0, d["H"])], fc="#f6f6f2", ec="k", lw=1.5))
    if s == "A":
        for v0, v1 in d["BARS"]:
            a.add_patch(Rectangle((d["BAR_U"][0], v0), d["BAR_U"][1] - d["BAR_U"][0], v1 - v0, fc="#bcd", ec="#567", ls="--", alpha=.5))
            for u0, u1 in d["STOPS_U"]:
                a.add_patch(Rectangle((u0, v0), u1 - u0, v1 - v0, fc="none", ec="#567", hatch="///", lw=.5, alpha=.7))
    for q in d["SCREWS"]:
        a.add_patch(plt.Circle(q, 1.6, fc="white", ec="k", lw=1.2, zorder=5))
        if s == "B":
            a.add_patch(plt.Circle(q, 2.75, fc="none", ec="k", ls="--", lw=1, zorder=5))
    for p in d["parts"]:
        mine = p["side"] == s
        for b, g, thru in p["pads"]:
            if mine or thru:
                a.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc=COL[g.split("*")[0] if g else None], ec="none", alpha=.85 if mine else .45))
        if mine:
            u0, v0, u1, v1 = p["box"]
            a.add_patch(Rectangle((u0, v0), u1 - u0, v1 - v0, fc="none", ec="#999" if p["dnp"] else "k", lw=.7, ls=":" if p["dnp"] else "-"))
            w, h = u1 - u0, v1 - v0
            a.text((u0 + u1) / 2, (v0 + v1) / 2, p["ref"], ha="center", va="center", fontsize=min(9, 2.6 + 1.6 * max(w, h) ** .8), rotation=90 if h > 1.3 * w else 0, color="k",
                   bbox=dict(fc="white", ec="none", alpha=.6, pad=.3))
    a.set(xlim=(-1, 56), ylim=(-1, 47), aspect="equal", title=t, xlabel="u [mm]", ylabel="v [mm] above the main board")
fig.legend(handles=[Rectangle((0, 0), 1, 1, fc=c, label=n or "no net") for n, c in COL.items()], loc="lower center", ncol=11)
plt.tight_layout(rect=(0, .03, 1, 1))
plt.savefig(sys.argv[1], dpi=70)
