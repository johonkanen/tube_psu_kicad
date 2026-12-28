#!/usr/bin/env python3
"""Board of the revision after 5.2, made from the 5.2 board: old PFC out, sockets of the plug-in PFC board in.

    tools/p2k/bin/kipy tools/rev53/build_board.py OUT.kicad_pcb [--no-route]      (called by build_board.sh)

Reads kicad_next/tube_psu_5_2.kicad_pcb (never written) and the netlist of kicad_5_3. Coordinates in mm as on the board, y to the south.
The PFC board stands along x = 1.1 ... 2.7 (side B = west) from y = -37 to 17; a point u on it is y = -37 + u here. Its header pins hang at
x = -0.15 (power) and x = 0.035 / -1.235 (signals, odd / even row)."""
import collections
import math
import os
import subprocess
import sys
import tempfile

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "p2k")]
sys.dont_write_bytecode = True
from p2k.sexpr import find, find_all, parse  # noqa: E402
from parts import ADDED, CHANGED, REFIT, REMOVED  # noqa: E402

F, I1, I2, I3, I4, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
b = pcbnew.LoadBoard(os.path.join(ROOT, "kicad_next", "tube_psu_5_2.kicad_pcb"))
P = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))  # noqa: E731
XY = lambda v: (ToMM(v.x), ToMM(v.y))  # noqa: E731

# ---- netlist of the new schematic -------------------------------------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as t:
    subprocess.run([os.path.join(ROOT, "tools", "p2k", "bin", "kicad-cli"), "sch", "export", "netlist", "-o", t + "/n",
                    os.path.join(ROOT, "kicad_5_3", "tube_psu_5_3.kicad_sch")], check=True, capture_output=True)
    root = parse(open(t + "/n").read())
LINK, FIELDS, SHEET = {}, {}, {}
for c in find_all(find(root, "components"), "comp"):
    r = find(c, "ref")[1]
    LINK[r] = find(find(c, "sheetpath"), "tstamps")[1] + find(c, "tstamps")[1]
    SHEET[r] = {find(x, "name")[1]: (find(x, "value") or [0, ""])[1] for x in find_all(c, "property")}
    FIELDS[r] = {find(x, "name")[1]: (x[2] if len(x) > 2 else "") for x in find_all(find(c, "fields"), "field")}
PAD_NET = {(find(p, "ref")[1], find(p, "pin")[1]): find(n, "name")[1] for n in find_all(find(root, "nets"), "net") for p in find_all(n, "node")}

# ---- parts out, nets renamed ------------------------------------------------------------------------------------------------------------
fps = {f.GetReference(): f for f in b.GetFootprints()}
gone = [fps.pop(r) for r in [*REMOVED, *REFIT]]
heir = collections.defaultdict(collections.Counter)                                 # old net -> new nets of its kept pads
for r, f in fps.items():
    for p in f.Pads():
        if p.GetNetname() and (r, p.GetNumber()) in PAD_NET and r != "DB1":
            heir[p.GetNetname()][PAD_NET[r, p.GetNumber()]] += 1
REDRAWN = {"PFC_PWM1", "PFC_PWM2", "PFC_I1_MEAS", "PFC_I2_MEAS"}                    # nets that go elsewhere now
b.SetFileName(sys.argv[1])
nets = {}
for n in sorted(set(PAD_NET.values())):
    nets[n] = b.FindNet(n)
    if nets[n] is None:
        nets[n] = pcbnew.NETINFO_ITEM(b, n)
        b.Add(nets[n])
drop, keep = [], []
for it in list(b.GetTracks()) + [z for z in b.Zones() if not z.GetIsRuleArea()]:
    n = it.GetNetname()
    if not n:
        continue
    if n in REDRAWN or not heir[n]:
        drop.append(it)
        continue
    new = heir[n].most_common(1)[0][0]
    if len(heir[n]) > 1 and n != "GND":                                             # J2-40 left GND
        sys.exit(f"net {n} is split: {dict(heir[n])}")
    if it.Type() != pcbnew.PCB_ZONE_T and n in ("AC1", "AC2", "Net-(R47-Pad2)", "Net-(R50-Pad2)"):
        drop.append(it)                                                             # mains tracks: drawn again below
        continue
    keep.append((it, new))
for it, new in keep:
    it.SetNet(nets[new])
for it in drop + gone:
    b.Delete(it)
print(f"removed {len(gone)} parts, {len(drop)} pieces of copper")


def link(ref, f):
    f.SetPath(pcbnew.KIID_PATH(LINK[ref]))
    f.SetSheetname(SHEET[ref].get("Sheetname", f.GetSheetname()))
    f.SetSheetfile(SHEET[ref].get("Sheetfile", f.GetSheetfile()))
    for p in f.Pads():
        k = (ref, p.GetNumber())
        if k in PAD_NET:
            p.SetNet(nets[PAD_NET[k]])


for ref, value, fpid in [(r, v[0], v[1]) for r, v in ADDED.items()] + [(r, CHANGED[r][0], f) for r, f in REFIT.items()]:
    lib, name = fpid.split(":")
    d = os.path.join(ROOT, "lib", lib + ".pretty")
    f = pcbnew.FootprintLoad(d if os.path.isdir(d) else os.path.join(os.environ["KICAD_MOUNT"], "share", "kicad", "footprints", lib + ".pretty"), name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(value)
    f.Reference().SetLayer(pcbnew.F_Fab)                                            # no silkscreen, as on 5.2
    for k, v in FIELDS[ref].items():
        if k not in ("Footprint", "Datasheet"):
            f.SetField(k, v)
            next(x for x in f.GetFields() if x.GetName() == k).SetVisible(False)
    b.Add(f)
    fps[ref] = f
H9, fps_h7 = (13.0, 12.0), fps["H7"]
for r, f in fps.items():
    if r in LINK:
        link(r, f)


for r, (value, code, *_rest) in CHANGED.items():
    fps[r].SetValue(value)
    fps[r].SetField("LCSC", code)


def put(ref, x, y, rot=0, bottom=False, west=None):
    """Origin of ref to x, y; west: this pad looks west"""
    f = fps[ref]
    if bottom != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(P(x, y))
    f.SetOrientationDegrees(rot)
    if west and f.FindPadByNumber(west).GetPosition().x > FromMM(x):
        f.SetOrientationDegrees(rot + 180)


# ---- sockets: y = -37 + u of the header pin 1 on the PFC board ------------------------------------------------------------------------------
put("J11", -.15, -35.57)
put("J12", -.15, -27.32)
put("J13", -.15, -19.07)
put("J14", -.15, 4.68)
put("J15", .035, -13.485)
# ---- parts in the way ---------------------------------------------------------------------------------------------------------------------
put("C117", -9.924, -28.486, -90)
put("C64", -14.5, -37.5, 180)                                                       # AC2 - GND, old L2 area
put("C66", -7.5, 9.1, 90)                                                           # AC1 - GND, under the inductor (17 mm above the board)
put("DB1", -4.7, -42.5, 90)                                                         # AC pins south, DC+ / GND north
put("R47", -3.5, 11.0, 0, True, west="1")
put("R50", 3.2, 2.9, 0, True, west="1")
for r, x, y, pad in (("R71", 5.4, -9.95, "1"), ("R69", 10.6, -5.55, "2"), ("R164", 9.6, -8.7, "1"), ("C79", 3.6, -3.325, "1"),
                     ("R165", 3.4, -1.55, "1"), ("R166", 3.4, -.05, "1"), ("R167", 6.9, -.05, "1")):
    put(r, x, y, 0, True, west=pad)
put("R168", 36.1, -12.0, 90, True)
if XY(fps["R168"].FindPadByNumber("1").GetPosition())[1] < -12:
    fps["R168"].SetOrientationDegrees(270)


# ---- hole for the south bracket of the cooling plate: at H7 its foot would stand where the PFC board stands ----------------------------------
f = pcbnew.FootprintLoad(os.path.join(ROOT, "lib", "tube_psu_next.pretty"), "MountingHole_3.0mm_NPTH")
f.SetFPID(pcbnew.LIB_ID("tube_psu_next", "MountingHole_3.0mm_NPTH"))
f.SetReference("H9"), f.SetValue(fps_h7.GetValue()), f.SetAttributes(fps_h7.GetAttributes()), f.SetPosition(P(*H9))
f.Reference().SetLayer(pcbnew.F_Fab), f.Reference().SetVisible(fps_h7.Reference().IsVisible())
b.Add(f)


# ---- copper -------------------------------------------------------------------------------------------------------------------------------
def track(net, layer, w, *pts):
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*p)), t.SetEnd(P(*q)), t.SetWidth(FromMM(w)), t.SetLayer(layer), t.SetNet(nets[net])
        b.Add(t)


def via(net, *pts, d=.6, h=.3):
    for p in pts:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(*p)), v.SetDrill(FromMM(h)), v.SetWidth(FromMM(d)), v.SetNet(nets[net])
        b.Add(v)


def poly(*pts):
    s = pcbnew.SHAPE_POLY_SET()
    s.NewOutline()
    for p in pts:
        s.Append(P(*p))
    return s


box = lambda x0, y0, x1, y1: poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))  # noqa: E731
Z = {z.GetZoneName(): z for z in b.Zones()}


def reshape(name, plus=(), minus=(), new=None):
    z = Z[name]
    o = pcbnew.SHAPE_POLY_SET(z.Outline()) if new is None else new
    for s in minus:
        o.BooleanSubtract(s)
    for s in plus:
        o.BooleanAdd(s)
    if o.OutlineCount() != 1:
        areas = [o.Outline(i).Area() / 1e12 for i in range(o.OutlineCount())]
        print(f"{name}: {o.OutlineCount()} pieces {[round(a, 1) for a in areas]}, largest kept")
        big = areas.index(max(areas))
        for i in reversed(range(o.OutlineCount())):
            if i != big:
                o.DeletePolygon(i)
    z.SetOutline(o)
    z.thisown = o.thisown = False
    z.UnFill()


for n in ("Proteus F.Cu pour 8", "Proteus B.Cu pour 11"):                              # GND round DRV2, no pad on it any more
    b.Delete(Z.pop(n))


def zone(net, layer, shape, name, prio=70):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer), z.SetNet(nets[net]), z.SetZoneName(name), z.SetAssignedPriority(prio), z.SetLocalClearance(FromMM(.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL), z.SetMinThickness(FromMM(.25)), z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetOutline(shape)
    shape.thisown = False
    b.Add(z)


# mains: AC2 in the north (was AC1), AC1 in the south (was AC2)
reshape("Proteus F.Cu pour 33", new=poly(
    (-19, -23.5), (-19, -33), (-16.2, -35.6), (-16.2, -39.3), (-12.8, -39.3), (-12.8, -35.2), (-10.6, -33), (-5, -33), (-4, -34), (-4, -40.3), (-.9, -40.3), (-.9, -37),
    (.4, -36.9), (.9, -36.4), (.9, -31.9), (-1.5, -31.9), (-6.4, -27), (-7.4, -26), (-7.4, -23.5)))
reshape("Proteus F.Cu pour 34", new=poly(
    (-19, -12.4), (-7.6, -12.4), (-7.6, -4.4), (-9.8, -2.6), (-9.8, 1), (-8.6, 2.4), (-4.4, 3.5), (.75, 3.5), (.75, 7.2), (-.2, 8.15), (-4.6, 8.4), (-6, 10.6), (-9, 10.6), (-19, 1)))
track("AC1", B, 2, (-9.924, -5.986), (-5, -10.9), (-5, -34), (-6.9, -35.9), (-6.9, -37))
via("AC1", (-6.9, -35.8), (-6.9, -37), d=1, h=.5)
zone("AC1", F, box(-8.2, -39.9, -6, -35), "DB1 AC1")
# mains voltage divider
track("AC2", B, .3, (-17.8, -24.9), (-15.5, -22.6), (-15.5, 6.2), (-10, 11.7), (-5.2, 11.7), (-4.5, 11))
track(PAD_NET["R47", "2"], B, .3, (-2.5, 11), (-1.15, 9.65), (.6, 9.55), (2.4, 9.15), (3.9, 8.7))
track("AC1", B, .5, (-.15, 4.68), (.67, 3.86), (1.25, 3.28), (1.8, 2.9))
track(PAD_NET["R50", "2"], B, .3, (4.2, 2.9), (4.2, 4.0), (3.3, 4.9), (3.3, 6.05))
# DC+: from J12 straight east into the pour with C73; the old arm to DB1 and SICD2 goes
reshape("Proteus F.Cu pour 29", minus=[box(1.5, -15.6, 8.905, -1), box(.8, -25.4, 5.2, -21)], plus=[box(-1.4, -28.6, 14.6, -25.4), box(-1.4, -25.5, .8, -24.2), box(5.2, -25.5, 14.6, -21.5), box(-3.2, -47.4, 2, -44.8)])
# GND: J13 on both outer layers and on the planes, which now reach under J15
Z["Proteus F.Cu pour 31"].SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
reshape("Proteus F.Cu pour 31", new=box(-2.2, -20.1, 6.1, -10.8))
reshape("Proteus B.Cu pour 24", new=box(-2.6, -21.4, 14.42, 1.9))
for n in ("S2_In1_GND_1", "S2_In4_GND_1"):
    reshape(n, plus=[box(-3.2, -21.6, 2.1, 2.2), box(-9, -2.4, -3.1, .6)])
zone("GND", F, box(-8.4, -47.2, -5.4, -42.8), "DB1 GND")
via("GND", (-7.25, -43.4), (-6.2, -43.4), (-7.25, -44.2), (-6.3, -44.15))
# pins that a person has to solder: spokes instead of full copper
for ref in ("J13", "J15"):
    for p in fps[ref].Pads():
        if p.GetNetname() == "GND":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            p.SetLocalThermalSpokeWidthOverride(FromMM(1.2 if ref == "J13" else .4)), p.SetThermalGap(FromMM(.25))
# H9: free of copper as far as a 6 mm head and 1.7 mm more, the tap of the mains divider passes west of it
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True), z.SetZoneName("mounting hole H9 pour keep-out"), z.SetLayerSet(pcbnew.LSET.AllCuMask(6))
z.SetDoNotAllowZoneFills(True), z.SetDoNotAllowTracks(False), z.SetDoNotAllowVias(False), z.SetDoNotAllowPads(False), z.SetDoNotAllowFootprints(False)
o = poly(*[(H9[0] + 4.7 * math.cos(k * math.pi / 24), H9[1] + 4.7 * math.sin(k * math.pi / 24)) for k in range(48)])
z.SetOutline(o)
o.thisown = False
b.Add(z)
for t in list(b.GetTracks()):
    (x0, y0), (x1, y1) = XY(t.GetStart()), XY(t.GetEnd())
    if t.GetLayer() == I2 and t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == PAD_NET["R51", "2"]:
        q = [(9.35, 10.25) if (round(x, 1), round(y, 1)) == (9.7, 10.6) else (9.35, 14.25) if (round(x, 1), round(y, 1)) == (9.7, 14.6) else (x, y) for x, y in ((x0, y0), (x1, y1))]
        t.SetStart(P(*q[0])), t.SetEnd(P(*q[1]))
    elif t.GetNetname() == "GND" and math.hypot((x0 + x1) / 2 - H9[0], (y0 + y1) / 2 - H9[1]) < 4.7:
        b.Delete(t)
# 420 V: 651 Vrms against primary GND with the totem pole, 13.0 mm. Planes and 3.3 V under C98 go back
hv = pcbnew.SHAPE_POLY_SET()
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == "420V":
            p.TransformShapeToPolygon(hv, F, 0, 5000, pcbnew.ERROR_OUTSIDE)
for t in b.GetTracks():
    if t.GetNetname() == "420V":
        t.TransformShapeToPolygon(hv, t.GetLayer(), 0, 5000, pcbnew.ERROR_OUTSIDE)
for z in b.Zones():
    if z.GetNetname() == "420V":
        hv.BooleanAdd(pcbnew.SHAPE_POLY_SET(z.Outline()))
hv.Simplify()
hv.Inflate(FromMM(13.05), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
for n in ("S2_In1_GND_1", "S2_In4_GND_1", "S2_In3_15V_1"):
    reshape(n, minus=[hv])
for t in list(b.GetTracks()):
    (x0, y0), (x1, y1), n = XY(t.GetStart()), XY(t.GetEnd()), t.GetNetname()
    isvia = t.Type() == pcbnew.PCB_VIA_T
    if isvia and (n == "+3V3" and abs(x0 - 58.33) + abs(y0 + 29.376) < .02 or n == "GND" and abs(x0 - 58.323) + abs(y0 + 28.226) < .02):
        b.Delete(t)
    elif not isvia and (n == "+3V3" and t.GetLayer() == I2 and abs(max(x0, x1) - 58.33) < .02 and min(y0, y1) < -29.3 or n == "GND" and t.GetLayer() == F and abs(y0 + 28.226) + abs(y1 + 28.226) < .02 and 58 < min(x0, x1) < 58.5):
        b.Delete(t)
for t in b.GetTracks():
    if t.GetNetname() == "+3V3" and t.GetLayer() == I2 and t.Type() != pcbnew.PCB_VIA_T and abs(XY(t.GetStart())[1] + 26.87) + abs(XY(t.GetEnd())[1] + 26.87) < .03 and max(XY(t.GetStart())[0], XY(t.GetEnd())[0]) > 55:
        (t.SetStart if t.GetStart().x > t.GetEnd().x else t.SetEnd)(P(52.2, -26.875))
track("+3V3", F, .3, (58.33, -29.376), (56.5, -28.9), (53.2, -28.6), (52.2, -27.6), (52.2, -26.9))
via("+3V3", (52.2, -26.9))
track("GND", F, .4, (59.62, -28.226), (56.6, -28.2), (53.8, -27.6), (53.2, -27.6))
via("GND", (53.2, -27.6), d=.5)
# TX / RX pass between J11 and J12
for net, x, y in (("TX", 8.3, 0), ("RX", 8.0, 0)):
    segs = [t for t in b.GetTracks() if t.GetNetname().endswith(net) and t.GetLayer() == I3 and max(t.GetStart().x, t.GetEnd().x) < FromMM(8.5) and -36.5 < max(XY(t.GetStart())[1], XY(t.GetEnd())[1]) < -31.2
            and max(t.GetStart().x, t.GetEnd().x) > FromMM(-10)]
    ends = collections.Counter(tuple(round(v, 4) for v in XY(q)) for t in segs for q in (t.GetStart(), t.GetEnd()))
    p, q = sorted(k for k, v in ends.items() if v == 1)
    w, name = ToMM(segs[0].GetWidth()), segs[0].GetNetname()
    for t in segs:
        b.Delete(t)
    lane = -31.0 if net == "TX" else -30.3
    track(name, I3, w, p, (p[0], lane - .7), (p[0] + .7, lane), (q[0] - (lane - q[1]) if lane > q[1] else q[0] - (q[1] - lane), lane), q)
    print(net, "from", p, "to", q)

# stubs that led to removed parts
LEFT = [(F, 6.8, -10.0, 7.6, -9.2), (F, 6.8, -15.1, 7.6, -14.3), (B, -14, -20.2, -5.4, -14.0)]             # pad crosses of DB1, C64 and C66 at their old places


def prune():
    by, n = collections.defaultdict(list), 0
    for t in b.GetTracks():
        by[t.GetNetname()].append(t)
    pads = collections.defaultdict(list)
    for f in b.GetFootprints():
        for p in f.Pads():
            pads[p.GetNetname()].append(p)
    zones = collections.defaultdict(list)
    for z in b.Zones():
        if not z.GetIsRuleArea():
            zones[z.GetNetname()].append(z)
    for t in list(by["+1V65_BIAS"]):                                                    # the trunk over the old shunt amplifiers: laid again below
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == I2 and 20.9 < XY(t.GetStart())[0] < 28.6 and -13.9 < XY(t.GetStart())[1] < 4.6:
            by["+1V65_BIAS"].remove(t)
            b.Delete(t)
            n += 1
    for net, ts in by.items():
        for t in list(ts):
            (x0, y0), (x1, y1) = XY(t.GetStart()), XY(t.GetEnd())
            cross = t.Type() != pcbnew.PCB_VIA_T and .07 < t.GetLength() / 1e6 < .08 and not any(p.HitTest(t.GetStart(), FromMM(.1)) or p.HitTest(t.GetEnd(), FromMM(.1)) for p in pads[net])
            if cross and -20 < x0 < 38 and -40 < y0 < 18 or any(t.GetLayer() == l and a <= min(x0, x1) and max(x0, x1) <= c and d <= min(y0, y1) and max(y0, y1) <= e for l, a, d, c, e in LEFT) and t.Type() != pcbnew.PCB_VIA_T:
                ts.remove(t)
                b.Delete(t)
                n += 1
        while True:
            out = []
            for t in ts:
                x, y = XY(t.GetPosition())
                if not (-20 < x < 36.5 and -40 < y < 18):
                    continue
                isvia = t.Type() == pcbnew.PCB_VIA_T
                on = [F, I1, I2, I3, I4, B] if isvia else [t.GetLayer()]
                near = lambda q, o: any(o.IsOnLayer(k) for k in on) and o.HitTest(q, FromMM(.02))  # noqa: E731, B023
                for q in [t.GetPosition()] if isvia else [t.GetStart(), t.GetEnd()]:
                    if not (any(o is not t and near(q, o) for o in ts) or any(near(q, o) for o in pads[net]) or any(z.GetFirstLayer() in on and z.Outline().Contains(q) for z in zones[net])):
                        out.append(t)
                        break
            for t in out:
                ts.remove(t)
                b.Delete(t)
            n += len(out)
            if not out:
                break
    print(f"{n} pieces of stubs removed")


for t in list(b.GetTracks()):                                                       # 15 V branch and vias that only led to DRV2
    x, y = XY(t.GetPosition())
    if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == "15V" and t.GetLayer() == B and (
            all(12.5 < u < 30.6 and 8 < v < 18 for u, v in (XY(t.GetStart()), XY(t.GetEnd()))) or all(36.8 < u < 38.1 and 4.55 < v < 14.3 for u, v in (XY(t.GetStart()), XY(t.GetEnd())))):
        b.Delete(t)
        continue
    if t.Type() == pcbnew.PCB_VIA_T and any(t.GetNetname() == n and abs(x - u) + abs(y - v) < .02 for n, u, v in (("15V", 13.2, 8.75), ("15V", 14.04, 10.6), ("15V", 14.05, 10.6), ("15V", 32.1, 15.5), ("15V", 36.9, 14.1))):
        b.Delete(t)
for t in list(b.GetTracks()):                                                       # the piece that stays ends in the pad of R142
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == B and t.GetNetname() == "15V" and abs(XY(t.GetStart())[0] - 37.8) + abs(XY(t.GetEnd())[0] - 36.66) < .02:
        t.SetStart(P(37.24, 4.64))
prune()
if "--no-route" not in sys.argv:
    import signals
    for t in list(b.GetTracks()):                                                   # C63, C11: this part goes to the bottom; GND via in the way of J2-31
        isvia, (x, y), (x1, y1) = t.Type() == pcbnew.PCB_VIA_T, XY(t.GetStart()), XY(t.GetEnd())
        n = t.GetNetname()
        if n == "Net-(C63-Pad1)" and t.GetLayer() == I2 and not isvia and min(y, y1) > -12.3 and 28 < x < 29.7:
            b.Delete(t)
        elif n == "Net-(C11-Pad1)" and not isvia and t.GetLayer() == I2 and abs(x - 30.4) < .01 and abs(x1 - 30.4) < .01:
            track(n, I2, .2, (30.4, 5.6), (30.4, max(y, y1)))
            b.Delete(t)
        elif isvia and (n == "Net-(C11-Pad1)" and abs(x - 30.4) + abs(y + 2.8) < .02 or n == "Net-(C63-Pad1)" and abs(x - 29.6) + abs(y + 12.2) < .02 or n == "GND" and abs(x - 32.009) + abs(y + 2.979) < .02):
            b.Delete(t)
    signals.run(dict(track=track, via=via, F=F, I2=I2, I3=I3, B=B, pad=lambda r, n: XY(fps[r].FindPadByNumber(n).GetPosition())))
    import route
    route.run(b, nets, PAD_NET, track, via, os.path.dirname(os.path.abspath(sys.argv[1])))
pcbnew.SaveBoard(sys.argv[1], b)
sys.stdout.flush()
os._exit(0)                                                                         # the Python bindings crash when they clean up
