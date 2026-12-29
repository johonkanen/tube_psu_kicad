"""Checks and picture for place_board.py: courtyards, outline, bars and height, voltage spacing between parts, loops."""
import subprocess
import sys

import pcbnew
from pcbnew import ToMM

GAP_A = 3.0                                                   # bar height; the plate is about 4.0 mm away (bar + die + pad)
STOPS_U = ((19.5, 25.0), (27.5, 32.0))                        # insulating hard stops on the bars: no part of side A may stand there
BARS = ((28.45, 31.45), (20.55, 23.55))                       # 3.0 mm wide: 0.4 mm to the pads of the capacitors between them
BAR_GAP, HOLE_GAP, FLOAT_OUT, FLOAT_IN = 0.38, 0.25, 1.0, 0.5   # bar to live pads, copper to a screw hole, copper to the unconnected mounting pins of L1
BAR_U = (15.8, 36.0)
# net -> (group, highest voltage above GND). Groups at one potential need no distance among themselves
CELL = {"11": "C1P", "21": "C2P", "31": "SW", "32": "C2N", "22": "C1N"}
VOLT = {"DC+": 400, "C1P": 400, "C2P": 400, "SW": 400, "BAL3": 400, "C2N": 267, "C1N": 133, "AC1": 400, "AC2": 400, "GND": 0, "sig": 15}
NEXT = {frozenset(p) for p in (("DC+", "C1P"), ("C1P", "C2P"), ("C2P", "SW"), ("SW", "C2N"), ("C2N", "C1N"), ("C1N", "GND"), ("C2P", "C2N"),
                              ("C2P", "BAL3"), ("SW", "BAL3"), ("BAL3", "C2N"))}      # not C1P - C1N: that is CF1, 267 V
LOW = {"EPC2019": 0.82, "SI8271GB-IS": 1.75, "IPL60R065P7AUMA1": 1.1, "ACS733KLATR-20AB-T": 2.65, "SN74LVC2G00DCUR": 0.9}
HEIGHT = {"R_0402": 0.4, "C_0402": 0.55, "R_0603": 0.55, "C_0603": 0.9, "R_1206": 0.65, "C_1206": 1.6, "C_1210": 2.0, "VSSOP": 1.1, "SOT-23": 1.45, "SOT-363": 1.1}


def group(net, mod):
    n = net.split("/")[-1]
    for c, node in CELL.items():
        if n in (f"G{c}", f"VDD{c}"):
            return node
    refs = mod.NETS.get(net, [])
    if n in ("G12", "G42", "LFL_DRV") or any(r == "DRV12" and p in "67" for r, p in refs):       # gate circuits of Q12 and Q42: their source is GND
        return "GND"
    snub = [r for r, _ in refs if r in ("R1", "R2", "R3")]
    if snub and len(refs) == 2 and n not in VOLT:              # joint of a snubber: near its switching node
        return {"R1": "C1N", "R2": "C2N", "R3": "SW"}[snub[0]]
    for ref, pin in refs:                                      # nets without a name: by the part they hang on
        if ref.startswith("DRV") and ref[3:] in CELL and pin in "678":
            return CELL[ref[3:]]
        if ref == "DRV41" and pin in ("14", "15", "16"):
            return "AC2"
        if ref == "D41" and pin == "C":
            return "AC2"
    if n in ("G41", "LFH_DRV"):
        return "AC2"
    if n == "L_IN":
        return "AC1"
    if n in VOLT:
        return n
    chain = {"R501": "C1P", "R511": "C2P", "R504": "C1N", "R514": "C2N", "R521": "DC+"}
    for ref, _ in refs:                                        # first joint of a measuring chain 2/3, second 1/3 of the voltage
        if ref in chain and len(refs) == 2:
            return chain[ref] + "*2/3"
        if ref in ("R503", "R513", "R506", "R516", "R523") and len(refs) == 2:
            return {"R503": "C1P", "R513": "C2P", "R506": "C1N", "R516": "C2N", "R523": "DC+"}[ref] + "*1/3"
    if n == "" or n.startswith("unconnected"):
        return None
    return "sig"


def volt(g):
    b, _, f = g.partition("*")
    return VOLT[b] * (eval(f) if f else 1)


def need(a, b):
    """Distance [mm] wanted between two groups: signals 2.5 to more than 200 V and 1.0 below, power 1.0, neighbouring cell nodes 0.5"""
    if a == b:
        return 0
    if a.split("*")[0] == b.split("*")[0]:                     # joints of one measuring chain: 1/3 of the voltage across each resistor
        return 0.5 if abs(volt(a) - volt(b)) <= 150 else 1.0
    if (a + b).count("*2/3") == 1 and (a + b).count("*") == 1 and frozenset(x.split("*")[0] for x in (a, b)) in NEXT:
        return 0.5                                             # first joint of a chain to the neighbouring cell node: 133 V at most in every switching state
    if "sig" in (a, b):
        v = max(volt(a), volt(b))
        return 0 if {a, b} == {"sig", "GND"} else 2.5 if v > 200 else 1.0
    if frozenset((a, b)) in NEXT or max(volt(a), volt(b)) <= 150:
        return 0.5
    return 1.0


def boxgap(a, b):
    dx, dy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 or dy < 0 else (dx * dx + dy * dy) ** .5


def height(mod, ref):
    p = mod.PARTS[ref]
    if p["mpn"] in LOW:
        return LOW[p["mpn"]]
    n = p["footprint"].split(":")[1]
    return next((h for k, h in HEIGHT.items() if n.startswith(k)), None)


def padbox(mod, p):
    b = p.GetBoundingBox()
    (u0, v1), (u1, v0) = mod.uv(b.GetOrigin()), mod.uv(b.GetEnd())
    return u0, v0, u1, v1


def main(mod):
    bad, fps, side = [], mod.fps, mod.SIDE
    cy = {r: mod.court(f) for r, f in fps.items()}
    refs = sorted(fps)
    thru = [(r, padbox(mod, p), p.GetNumber()) for r in refs for p in fps[r].Pads() if p.GetDrillSizeX() > 0]
    for i, a in enumerate(refs):
        c = cy[a]
        over = {"L1": 1.2}.get(a, 0)                          # the inductor stands over the upper edge a little
        if a[0] != "J" and (c[0] < 0 or c[1] < mod.V_MIN or c[3] > mod.H + over or c[2] > (mod.L_TAB + (.3 if a == "L1" else 0) if c[1] >= mod.V_TAB - .01 else mod.L)):
            bad.append(f"outside the board: {a} {[round(x, 1) for x in c]}")
        for b in refs[i + 1:]:
            if side[a] == side[b] and boxgap(c, cy[b]) < -0.02:
                bad.append(f"courtyards overlap: {a} / {b} {boxgap(c, cy[b]):.2f}")
        for r, bx, num in thru:
            if r != a and side[r] != side[a] and boxgap(c, bx) < 0:
                bad.append(f"pin {r}.{num} comes out under {a} {boxgap(c, bx):.2f}")
        if side[a] == "A":
            h = height(mod, a)
            if h is None:
                bad.append(f"no height known: {a}")
            elif h > GAP_A - .3:
                bad.append(f"too high for side A: {a}")
            elif h > 0.6 and not (a[0] == "Q" and a[1] in "123"):
                for v0, v1 in BARS:
                    g = boxgap((BAR_U[0], v0, BAR_U[1], v1), c)
                    if g < 0:
                        bad.append(f"bar touches {a} {g:.2f}")
            for u0, u1 in STOPS_U:
                for v0, v1 in BARS:
                    if boxgap((u0, v0, u1, v1), c) < 0:
                        bad.append(f"hard stop of the bar on {a}")
    # screws: hole and head
    for h in mod.SCREWS:
        for r in refs:
            for p in fps[r].Pads():
                x = padbox(mod, p)
                d = boxgap((*h, *h), x)
                if d < 1.6 + HOLE_GAP - .005:
                    bad.append(f"screw hole {h}: {r}.{p.GetNumber()} {d - 1.6:.2f} mm from the edge")
            if side[r] == "B" and boxgap((*h, *h), cy[r]) < 2.75:
                bad.append(f"head of screw {h} over {r} {boxgap((*h, *h), cy[r]) - 2.75:.2f}")
    # bars: live pads beside them; pads without a net that are metal in the board
    for r in refs:
        for p in fps[r].Pads():
            x = padbox(mod, p)
            if side[r] == "A" and p.GetNetname() and not (r[0] == "Q" and r[1] in "123") and r[:2] not in ("R1", "R2", "R3", "C1", "C2", "C3") or r in ("C1", "C2"):
                g = min(boxgap((BAR_U[0], v0, BAR_U[1], v1), x) for v0, v1 in BARS)
                if g < BAR_GAP:
                    bad.append(f"bar {g:.2f} mm from {r}.{p.GetNumber()}")
            if not p.GetNetname() and p.GetDrillSizeX():
                for q in refs:
                    if q == r:                                 # the maker's own pin pattern
                        continue
                    for o in fps[q].Pads():
                        if o.GetNetname() and (side[q] == side[r] or o.GetDrillSizeX()) and boxgap(x, padbox(mod, o)) < FLOAT_OUT - .005:
                            bad.append(f"mounting pin of {r} {boxgap(x, padbox(mod, o)):.2f} mm from {q}.{o.GetNumber()}")
    # voltage spacing, pad to pad on the same side (through pins on both)
    pads = []
    for r in refs:
        for p in fps[r].Pads():
            if p.GetNumber() and p.GetNetname():
                g = group(p.GetNetname(), mod)
                if g:
                    pads.append((r, p.GetNumber(), g, padbox(mod, p), "AB" if p.GetDrillSizeX() > 0 else side[r]))
    worst = {}
    for i, a in enumerate(pads):
        for b in pads[i + 1:]:
            if a[0] == b[0] or not set(a[4]) & set(b[4]):
                continue
            n = need(a[2], b[2])
            if n:
                d = boxgap(a[3], b[3])
                k = (a[0], b[0])
                if d < n - 0.005 and (k not in worst or d - n < worst[k][0]):
                    worst[k] = (d - n, f"{a[0]}.{a[1]} ({a[2]}) / {b[0]}.{b[1]} ({b[2]}): {d:.2f} mm, wanted {n}")
    bad += ["spacing " + t for _, t in sorted(worst.values())]
    print(f"{len(refs)} parts, {len(pads)} pads, {len([r for r in refs if side[r] == 'A'])} on side A, {len([r for r in refs if side[r] == 'B'])} on side B")
    for s in "AB":
        print(f"side {s}: courtyards {sum((cy[r][2] - cy[r][0]) * (cy[r][3] - cy[r][1]) for r in refs if side[r] == s):.0f} mm2 of {mod.L * mod.H:.0f}")
    print("\n".join(bad) if bad else "all placement checks passed")
    if "--png" in sys.argv:
        draw(mod, cy, sys.argv[sys.argv.index("--png") + 1])
    return bool(bad)


def draw(mod, cy, path):
    """Hands the geometry to the system python (matplotlib is not in the KiCad python)"""
    import json
    import os
    d = dict(L=mod.L, H=mod.H, L_TAB=mod.L_TAB, V_TAB=mod.V_TAB, V_MIN=mod.V_MIN, BARS=BARS, BAR_U=BAR_U, STOPS_U=STOPS_U, SCREWS=mod.SCREWS, parts=[
        dict(ref=r, side=mod.SIDE[r], box=cy[r], dnp=mod.PARTS[r]["status"] == "dnp",
             pads=[(padbox(mod, p), group(p.GetNetname(), mod) if p.GetNetname() else None, p.GetDrillSizeX() > 0) for p in f.Pads() if p.IsOnCopperLayer()]) for r, f in mod.fps.items()])
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "LD_LIBRARY_PATH")}
    subprocess.run(["/usr/bin/python3", "-B", os.path.join(mod.HERE, "place_draw.py"), path], input=json.dumps(d), text=True, check=True, env=env)
