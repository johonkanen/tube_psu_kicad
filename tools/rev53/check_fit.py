#!/usr/bin/env python3
"""Does the PFC board fit on the main board: heights, neighbours, bare copper across the gap, plate and brackets (python3 + shapely).

Main-board coordinates x, y (mm) and z above it. The PFC board stands at x 1.1 (side B, west) ... 2.7 (side A), y = -37 + u, z = v."""
import ast
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN, PFC = os.path.join(ROOT, "kicad_5_3", "tube_psu_5_3.kicad_pcb"), os.path.join(ROOT, "kicad_pfc", "pfc_plugin.kicad_pcb")
# from the makers' drawings: socket height, header: tail axis to the face that meets the socket, pin length
SOCKET = {"J11": 5.7, "J12": 5.7, "J13": 5.7, "J14": 5.7, "J15": 4.3}
HEAD = {"J1": (3.18, 4.0), "J2": (3.18, 4.0), "J3": (3.18, 4.0), "J4": (3.18, 4.0), "J5": (2.2, 4.0)}
PAIR = {"J1": "J11", "J2": "J12", "J3": "J13", "J4": "J14", "J5": "J15"}
WEST, EAST = 1.1, 2.7                                        # faces of the PFC board
HIGH = {"DC+", "AC1", "AC2"}
AIR = 1.5                                                    # bare copper of the PFC board to high voltage of the main board and back; the main board itself keeps 1.2
# cooling plate and its L brackets (plan section 5); legs on the east face, H4: foot west under the plate, H9: foot east
sys.path.insert(0, os.path.join(ROOT, "tools", "pfc"))
sys.dont_write_bytecode = True
import plate  # noqa: E402

PLATE = (plate.X0, plate.Y0, plate.X1, plate.Y1)
FOOT = plate.FOOT                                            # nylon stud from below, no head on top
SCREW, STUD = 5.6 / 2, 1.5


def dump(path):
    import pcbnew
    mm = lambda v: v / 1e6  # noqa: E731
    b = pcbnew.LoadBoard(path)
    ring = lambda o: [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]  # noqa: E731
    g = dict(pads=[], fps={}, cu=[], edge=[])
    for f in b.GetFootprints():
        lay = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        c = f.GetCourtyard(lay)
        x = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        g["fps"][f.GetReference()] = dict(bottom=f.IsFlipped(), x=mm(f.GetPosition().x), y=mm(f.GetPosition().y), box=[mm(x.GetLeft()), mm(x.GetTop()), mm(x.GetRight()), mm(x.GetBottom())])
        for p in f.Pads():
            for l, n in ((pcbnew.F_Cu, "F"), (pcbnew.B_Cu, "B")):
                if p.IsOnLayer(l) and p.GetNetname():
                    s = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(s, l, 0, 5000, pcbnew.ERROR_OUTSIDE)
                    g["pads"].append(dict(ref=f.GetReference(), num=p.GetNumber(), net=p.GetNetname().split("/")[-1], side=n, tht=bool(p.GetDrillSizeX()), ring=ring(s.Outline(0))))
    for t in b.GetTracks():
        if t.IsOnLayer(pcbnew.F_Cu):
            s = pcbnew.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(s, pcbnew.F_Cu, 0, 5000, pcbnew.ERROR_OUTSIDE)
            g["cu"].append((t.GetNetname().split("/")[-1], ring(s.Outline(0))))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.F_Cu):
            s = z.GetFilledPolysList(pcbnew.F_Cu)
            g["cu"] += [(z.GetNetname().split("/")[-1], ring(s.Outline(i))) for i in range(s.OutlineCount())]
    json.dump(g, sys.stdout)
    sys.stdout.flush()
    os._exit(0)


if "--dump" in sys.argv:
    dump(sys.argv[-1])                                       # in KiCad's Python, which has no shapely
from shapely.geometry import Point, Polygon, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

kipy = os.path.join(ROOT, "tools", "p2k", "bin", "kipy")
jobs = [subprocess.Popen([kipy, os.path.abspath(__file__), "--dump", p], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for p in (MAIN, PFC)]
main, pfc = (json.loads(j.communicate()[0].strip().split("\n")[-1]) for j in jobs)
bad = []
z_of = lambda y: 100 - y  # noqa: E731

print("heights (PFC board 0.5 mm above the main board):")
for h, s in PAIR.items():
    v = min(z_of(sum(q[1] for q in p["ring"]) / len(p["ring"])) for p in pfc["pads"] if p["ref"] == h)
    gap, pin = v - HEAD[h][0] - SOCKET[s], HEAD[h][1]
    print(f"  {h} in {s}: header hangs {gap:+.2f} mm over the socket, {pin - max(gap, 0):.2f} of {pin:.1f} mm of pin inside")
    if not -.05 <= gap <= .4:
        bad.append(f"{h} / {s}: {gap:+.2f} mm between header and socket")

west = {r: f for r, f in pfc["fps"].items() if not f["bottom"]}
bodies = {s: main["fps"][s]["box"] for s in SOCKET}
near = []
for r, f in west.items():
    u0, u1, v0 = f["box"][0] - 137, f["box"][2] - 137, z_of(f["box"][3])
    if r in HEAD or r.startswith(("TP", "H")):
        continue
    for s, q in bodies.items():
        if v0 < SOCKET[s]:                                                      # courtyards: 0.25 mm of air on each side
            d = max(q[1] - u1, u0 - q[3])
            near.append((d, r, s))
            if d < 0:
                bad.append(f"{r} on side B stands {-d:.2f} mm in the courtyard of socket {s}")
print("parts between the sockets, nearest: " + ", ".join(f"{r} to {s} {d:.2f} mm" for d, r, s in sorted(near)[:3]) + " (courtyards)")

cu = {}
for n, ring in main["cu"] + [(p["net"], p["ring"]) for p in main["pads"] if p["side"] == "F"]:
    if len(ring) > 2:
        cu.setdefault(n, []).append(Polygon(ring).buffer(0))
strip = box(-8, -40, 12, 20)
cu = {n: unary_union(v).intersection(strip) for n, v in cu.items()}
low = unary_union([g for n, g in cu.items() if n not in HIGH])
res = []
live = lambda n: n in HIGH or n in ("SW", "L_IN") or n.startswith(("C1P", "C1N", "C2P", "C2N"))  # noqa: E731
for p in pfc["pads"]:
    ys, vs = [q[0] - 137 for q in p["ring"]], [z_of(q[1]) for q in p["ring"]]
    x = WEST if p["side"] == "F" else EAST
    line = box(x - 1e-3, min(ys), x + 1e-3, max(ys))
    if min(vs) > 6:
        continue
    if not live(p["net"]):
        for n in HIGH:
            if not cu[n].is_empty:
                res.append(((line.distance(cu[n]) ** 2 + min(vs) ** 2) ** .5, f"{p['ref']}-{p['num']} [{p['net']}]", n))
    else:
        res.append(((line.distance(low) ** 2 + min(vs) ** 2) ** .5, f"{p['ref']}-{p['num']} [{p['net']}]", "low voltage"))
print("bare copper across the gap, nearest: " + "; ".join(f"{a} to {b} {d:.2f} mm" for d, a, b in sorted(res)[:4]))
bad += [f"{a} is {d:.2f} mm from {b} copper of the main board (needs {AIR})" for d, a, b in sorted(res) if d < AIR]

board = box(WEST, -37, EAST, 17.2)                                              # with its tab
parts = [(r, f["box"]) for r, f in pfc["fps"].items() if f["bottom"] and z_of(f["box"][3]) < 12]
top = {r: f for r, f in main["fps"].items() if not f["bottom"] and not r.startswith(("H4", "H7", "H9"))}
for h, foot in FOOT.items():
    x, y = main["fps"][h]["x"], main["fps"][h]["y"]
    f, s = box(*foot), Point(x, y).buffer(STUD)
    lowpart = box(WEST, -37, EAST, 13)                                          # under the tab there is room (z 10.4)
    d = {"PFC board": min(f.distance(lowpart), s.distance(lowpart))}
    for r, q in parts:
        y0, y1 = q[0] - 137, q[2] - 137
        d["PFC " + r] = f.distance(box(EAST, y0, EAST + 1.8, y1))               # parts on side A: up to 1.8 mm high (SO-8)
    for r, q in top.items():
        d[r] = min(f.distance(box(*q["box"])), s.distance(box(*q["box"])))
    k = sorted(d, key=d.get)[:3]
    print(f"bracket at {h}: " + ", ".join(f"{r} {d[r]:.2f} mm" for r in k))
    if not f.buffer(-.8).contains(s) or d[k[0]] < .05:                 # courtyards: 0.25 mm more to the bodies
        bad.append(f"bracket at {h}: {k[0]} {d[k[0]]:.2f} mm")
s7 = main["fps"]["H7"]
print(f"H7: a 5.6 mm screw head would stand {SCREW - ((s7['x'] - EAST) ** 2 + (s7['y'] - 13) ** 2) ** .5:.2f} mm in the PFC board: leave the hole empty")
on = [r for r, f in top.items() if box(*PLATE).intersects(box(*f["box"]))]
print("parts in the strip of the plate:", ", ".join(on) or "none")
if set(on) - {"C73", "Q7", "Q19"}:                                              # Q7, Q19 are screwed to it; C73: courtyard 0.13 mm in, body 0.9 mm away
    bad.append(f"plate stands on {on}")
# holes of the plate drawing against the two boards
src = ast.parse(open(os.path.join(ROOT, "tools", "pfc", "place_check.py")).read())     # needs KiCad's Python, so only its constants
val = {n.targets[0].id: ast.literal_eval(n.value) for n in src.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("BARS", "BAR_U", "STOPS_U")}
pad = lambda b, r, n: [sum(q[i] for q in p["ring"]) / len(p["ring"]) for p in b["pads"] if (p["ref"], p["num"]) == (r, n) for i in (0, 1)]  # noqa: E731
want = [(f"{r} pin 2", y, pad(main, r, "2")[1]) for r, y in plate.FET.items()]
want += [(f"stud {h} {'xy'[i]}", plate.STUD[h][i], main["fps"][h]["xy"[i]]) for h in FOOT for i in (0, 1)]
want += [(f"PEEK screw {r} {n}", a, b) for r, y in zip(("H1", "H2"), plate.PEEK_Y) for n, a, b in (("y", y, pfc["fps"][r]["x"] - 137), ("z", plate.PEEK_Z, z_of(pfc["fps"][r]["y"])))]
want += [(f"bar z {k}", z + s, v) for k, (z, q) in enumerate(zip(plate.BAR_Z, sorted(val["BARS"]))) for s, v in zip((-1.5, 1.5), q)]
want += [("bar y", y, u - 37) for y, u in zip(plate.BAR_Y, val["BAR_U"])] + [("hard stop y", y, u - 37) for a, b in zip(plate.STOP_Y, val["STOPS_U"]) for y, u in zip(a, b)]
wrong = [f"plate drawing: {n} {a:.2f}, board {b:.2f}" for n, a, b in want if abs(a - b) > .011]
print(f"plate drawing against the boards: {len(want) - len(wrong)} of {len(want)} positions agree")
bad += wrong
print("\n".join(bad) if bad else "fit checks passed")
sys.exit(bool(bad))
