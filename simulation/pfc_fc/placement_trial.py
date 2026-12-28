#!/usr/bin/env python3
"""FIRST trial, with blocks for the small parts and the inductor terminals mirrored. Replaced by tools/pfc/place_board.py.
Placement trial of the plug-in PFC board: real part outlines (courtyards), both sides, with checks and a picture.
Board coordinates [mm]: u along the plate (u = KiCad y + 37), v = height above the main board. Side A faces the plate
through two 3 mm aluminium bars, side B faces west."""
import sys
L, H = 50.0, 45.0
L_TAB, V_TAB = 54.2, 10.0        # above v = 10 mm the board is wider (carries the inductor); below it is the foot of bracket H7
GAP_A = 3.0                      # bar height = room for parts on side A
X_PLATE, T_PCB = 6.72, 1.6       # plate west face in KiCad x; board thickness
XB = X_PLATE - GAP_A - T_PCB     # KiCad x of side B
P = []                           # name, side, u, v, w, h (centre, courtyard), height, domain, kind

def add(n, s, u, v, w, h, z, dom, kind): P.append(dict(n=n, s=s, u=u, v=v, w=w, h=h, z=z, dom=dom, kind=kind))

V0, UQ = 26.0, (17.75, 26.25, 33.65)             # axis of the leg, columns of cells 1..3
HI, LO = ("c1p", "c2p", "sw"), ("gnd", "c1n", "c2n")   # source nodes of the high and low FETs
for k in range(3):
    for sg, tag, dom in ((1, "H", HI[k]), (-1, "L", LO[k])):
        add(f"Q{k+1}{tag}", "A", UQ[k], V0 + sg*3.95, 1.5, 3.1, 0.82, dom, "fet")
        add(f"Rg{k+1}{tag}", "A", UQ[k], V0 + sg*7.3, 3.6, 1.5, 0.5, dom, "rc")
        add(f"DRV{k+1}{tag}", "A", UQ[k], V0 + sg*11.9, 5.4, 7.4, 1.75, "iso", "drv")
        if not (k == 0 and tag == "L"):
            add(f"PS{k+1}{tag}", "B", UQ[k] + (0.4 if k == 2 else 0), V0 + sg*12.0, 5.0, 8.8, 1.1, "iso", "sup")
# capacitors: 2 on side A, 1 behind on side B
for n, us, ub, w, z in (("Cbus", (12.0, 15.1), 13.6, 3.0, 2.0), ("CF1", (20.4, 23.5), 22.0, 3.0, 2.0), ("CF2", (28.65, 31.15), 29.9, 2.3, 1.6)):
    for j, u in enumerate(us): add(f"{n}{'ab'[j]}", "A", u, V0, w, 4.6, z, "cap", "cap")
    add(n + "c", "B", ub, V0, w, 4.6, z, "cap", "cap")
add("Cbus 2.2u", "B", 14.6, 13.9, 5.6, 7.0, 2.5, "cap", "cap")
# start-up clamps, footprints only
add("TVS 1H", "B", 16.9, 30.95, 7.2, 4.6, 2.3, "cap", "tvs"); add("TVS 1L", "B", 16.9, 20.6, 7.2, 4.6, 2.3, "cap", "tvs")
# slow leg, sensor, inductor
add("LF_H", "A", 5.0, 32.0, 8.6, 8.8, 1.0, "dc", "slow"); add("LF_L", "A", 5.0, 20.0, 8.6, 8.8, 1.0, "ac2", "slow")
add("UCC21520", "B", 5.6, 24.0, 10.8, 11.7, 2.65, "iso", "drv"); add("boot + Rg", "B", 5.0, 34.0, 8.6, 6.5, 2.5, "ac2", "rc")
# Coilcraft AGP2923-333KL: 27.43 x 16.97 mm, 23.75 mm high, two flat terminals and four mounting pins through the board
IU, IV = 45.4, 31.2
add("AGP2923 33 uH", "B", IU, IV, 16.97, 27.43, 23.75, "sw", "ind")
add("Lsw", "A", IU - 2.615, IV + 8.255, 1.54, 4.83, 2.2, "sw", "pin"); add("Lac", "A", IU + 2.615, IV - 8.255, 1.54, 4.83, 2.2, "li", "pin")
for a in (-1, 1):
    for b in (-1, 1): add("m", "A", IU + a*5.69, IV + b*7.95, 2.24, 2.24, 2.2, "float", "pin")
add("ACS733", "A", 42.7, 15.2, 11.7, 10.5, 2.65, "iso", "sig")          # current pins right, signal pins left
# flying-capacitor sensing: chains of 3 x 1206
for n, u, v, d in (("Rs c1p", 22.0, 38.0, "c1p"), ("Rs c2p", 30.15, 38.0, "c2p"), ("Rs c1n", 22.0, 16.8, "c1n"), ("Rs c2n", 30.15, 15.0, "c2n")):
    add(n, "B", u, v, 2.3, 13.0, 0.6, d, "sense")
add("Rs DC+", "A", 7.0, 5.6, 13.4, 2.3, 0.6, "dc", "sense")
for n, u in (("OPA 1+2", 18.8), ("OPA 3+4", 24.3), ("CMP 1+2", 29.8), ("CMP 3+4", 35.3), ("CMP 5+6", 40.8)): add(n, "A", u, 3.3, 5.4, 3.6, 1.1, "sig", "sig")   # VSSOP-8
add("RC", "A", 39.45, 31.4, 2.8, 4.8, 0.8, "sig", "rc"); add("input RC", "A", 25.6, 43.6, 22.0, 1.6, 0.6, "sig", "rc")
add("logic", "B", 38.36, 11.3, 3.6, 5.4, 1.1, "sig", "sig"); add("LDO", "A", 38.8, 27.0, 3.6, 3.4, 1.45, "sig", "sig")
# connector: right-angle headers, plastic resting on the sockets of the main board
#   power, one 1x2 header per net: PZ254R-11-02P-A40 (4 mm pins) in HC-PM254-5.0H-1x2PZ (5.0 mm high), holes at v = 9.1
#   signals: X1321WR-2x12J-C40D18 (4 mm pins) in X1321FVS-2x12-C43D48 (4.3 mm high), holes at v = 6.3 and 7.6
for n, u, d in (("AC2", 2.7, "ac2"), ("DC+", 10.95, "dc"), ("GND", 19.2, "gnd"), ("AC1", 45.2, "ac1")):
    add(n, "B", u, 5.0, 5.08, 9.95, 4.0, d, "conn"); add(n + " pins", "A", u, 9.1, 4.24, 1.7, 1.4, d, "pin")
add("signals 2x12", "B", 30.5, 4.1, 16.24, 8.1, 4.0, "sig", "conn"); add("signal pins", "A", 30.5, 6.94, 15.0, 2.3, 0.4, "sig", "pin")

BARS = [(V0 + sg*4.45, 4.3) for sg in (1, -1)]   # bar centre and width, u 14.5 ... 36.5
BAR_U = (15.8, 36.0)
SAME = ({"ac1", "li"},)                          # the two ends of the current sensor

def gap(a, b):
    return max(abs(a["u"]-b["u"]) - (a["w"]+b["w"])/2, abs(a["v"]-b["v"]) - (a["h"]+b["h"])/2)
def hv_part(a):
    """A sensing chain drops its voltage along its length: only the half at the high-voltage end counts as high voltage"""
    if a["kind"] != "sense": return a
    b = dict(a)
    if a["w"] > a["h"]: b["w"] = a["w"]/2; b["u"] = a["u"] - a["w"]/4                     # DC+ chain: high end on the left
    else: b["h"] = a["h"]/2; b["v"] = a["v"] + (-1 if a["v"] > V0 else 1)*a["h"]/4        # others: high end towards the FETs
    return b
def checks():
    bad = []
    for i, a in enumerate(P):
        if a["u"]-a["w"]/2 < 0 or a["v"]-a["h"]/2 < 0 or a["v"]+a["h"]/2 > H or a["u"]+a["w"]/2 > (L_TAB if a["v"]-a["h"]/2 >= V_TAB else L): bad.append(f"outside the board: {a['n']}")
        if a["s"] == "A" and a["z"] > GAP_A - 0.3: bad.append(f"too high for side A: {a['n']}")
        for b in P[i+1:]:
            if a["s"] != b["s"]: continue
            g = gap(a, b)
            if g < 0: bad.append(f"overlap {a['n']} / {b['n']} {g:.2f}")
            hv = {"dc", "ac1", "li", "ac2", "sw", "c1p", "c2p", "c1n", "c2n"}
            gh = gap(hv_part(a), hv_part(b))
            if (a["dom"] == "sig" and b["dom"] in hv) or (b["dom"] == "sig" and a["dom"] in hv):
                if gh < 2.5: bad.append(f"signal to high voltage < 2.5: {a['n']} / {b['n']} {gh:.2f}")
            elif a["dom"] in hv and b["dom"] in hv and a["dom"] != b["dom"] and g < 1.0 and a["kind"] != "fet" and b["kind"] != "fet":
                bad.append(f"high voltage < 1.0: {a['n']} / {b['n']} {g:.2f}")
            if {a["dom"], b["dom"]} in SAME: continue
            if a["kind"] == b["kind"] == "pin" and a["dom"] != b["dom"] and "float" not in (a["dom"], b["dom"]) and g < (1.0 if {a["dom"], b["dom"]} == {"gnd", "sig"} else 4.0):
                bad.append(f"connector pads < 4.0: {a['n']} / {b['n']} {g:.2f}")
    # C117 (27 x 12 mm) and DB1 (9.7 x 7.6 mm) must fit into the freed L2 area, 33.5 x 21.9 mm
    if 12.0 + 7.6 + 1.0 > 21.9 or 27.0 > 33.5: bad.append("C117 + DB1 do not fit into the L2 area")
    for v, w in BARS:                                       # bars must clear every side A part except FETs and gate parts
        bar = dict(u=sum(BAR_U)/2, v=v, w=BAR_U[1]-BAR_U[0], h=w)
        for a in P:
            if a["s"] == "A" and a["kind"] != "fet" and a["z"] > 0.6 and gap(bar, a) < 0: bad.append(f"bar touches {a['n']} {gap(bar, a):.2f}")
    return bad
def main_board():
    """What stands in the way on the 5.2 main board (KiCad x / y / height)"""
    out = []
    for n, x0, x1, y0, y1, z in (("C117", -11.3, 0.7, -30.7, -3.7, 99), ("DB1", -1.3, 8.3, -15.9, -8.4, 1.5), ("C66", -15.6, -10.1, -17.2, -3.8, 99)):
        hit = [a["n"] for a in P if a["s"] == "B" and a["v"]-a["h"]/2 < z and XB - a["z"] < x1 + 0.5 and a["u"]+a["w"]/2-37 > y0 and a["u"]-a["w"]/2-37 < y1]
        if hit: out.append(f"{n}: {', '.join(hit)}")
    return out
def loops():
    for k, (l, r) in enumerate((("Cbusb", "CF1a"), ("CF1b", "CF2a"), ("CF2b", None))):
        d = {a["n"]: a for a in P}; h = 2*3.95; w = (d[r]["u"] if r else d["Q3H"]["u"]) - d[l]["u"]
        yield f"cell {k+1}: commutation loop {w:.1f} x {h:.1f} mm, {2*(w+h):.0f} mm long"
def draw(path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Polygon, Rectangle
    col = dict(pin="#b8b8d8", fet="#d1495b", rc="#c9c9c9", drv="#4c78a8", sup="#72b7b2", cap="#e0a030", slow="#a05195", sig="#8fb573", ind="#8c8c8c", sense="#d9b38c", conn="#5b5b5b", tvs="#ffffff")
    fig, ax = plt.subplots(2, 1, figsize=(11, 20))
    for a, s, t in zip(ax, "AB", ("Side A, facing the plate (seen through the board from side B)", "Side B, facing west")):
        a.add_patch(Polygon([(0, 0), (L, 0), (L, V_TAB), (L_TAB, V_TAB), (L_TAB, H), (0, H)], fc="#f6f6f2", ec="k", lw=1.5))
        if s == "A":
            for v, w in BARS: a.add_patch(Rectangle((BAR_U[0], v-w/2), BAR_U[1]-BAR_U[0], w, fc="#bcd", ec="#567", ls="--", alpha=.6))
        for q in P:
            if q["s"] != s: continue
            a.add_patch(Rectangle((q["u"]-q["w"]/2, q["v"]-q["h"]/2), q["w"], q["h"], fc=col[q["kind"]], ec="k", lw=.7, alpha=.9))
            a.text(q["u"], q["v"], q["n"], ha="center", va="center", fontsize=8.5, rotation=90 if q["h"] > 1.6*q["w"] else 0, color="w" if q["kind"] in ("fet", "drv", "slow", "conn") else "k")
        a.set(xlim=(-1, 56), ylim=(-1, 46), aspect="equal", title=t, xlabel="u [mm]  (KiCad y = u - 37)", ylabel="v [mm] above the main board")
    plt.tight_layout(); plt.savefig(path, dpi=75)
if __name__ == "__main__":
    b = checks(); print("\n".join(b) if b else "all checks passed")
    for s in "AB": print(f"side {s}: {sum(a['w']*a['h'] for a in P if a['s'] == s and a['kind'] != 'ind'):.0f} of {L*H:.0f} mm2 used")
    print("\n".join(loops())); print(f"side B at KiCad x {XB:.1f}; in the way on the main board:"); print("   " + "\n   ".join(main_board() or ["nothing"]))
    if len(sys.argv) > 1: draw(sys.argv[1])
