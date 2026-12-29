#!/usr/bin/env python3
"""Placement of the PFC plug-in board with every part of the schematic: writes the placed board and checks it.

    tools/p2k/bin/kipy tools/pfc/place_board.py --out FILE.kicad_pcb [--png FILE]

First step of tools/pfc/build_board.sh, which writes kicad_pfc/pfc_plugin.kicad_pcb.

Coordinates [mm]: u along the plate, v height above the main board, as in PFC_FC_PLAN.md section 5; KiCad x = 100 + u, y = 100 - v.
Front (F.Cu) = side B, facing west, with the connectors and the inductor. Back (B.Cu) = side A, facing the heatsink plate.
Everything is drawn as seen from side B. Orientation of a part: (pads, direction): the centre of these pads points that way."""
import os
import subprocess
import sys
import tempfile

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "p2k")]
from p2k.sexpr import find, find_all, parse  # noqa: E402
from parts import PARTS  # noqa: E402

SCH = os.path.join(ROOT, "kicad_pfc", "pfc_plugin.kicad_sch")
MOUNT = os.environ["KICAD_MOUNT"]
L, H, L_TAB, V_TAB, V_MIN = 50.0, 45.0, 54.2, 10.4, 0.5
DIR = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}
fps, board = {}, pcbnew.CreateEmptyBoard()


LINK, FIELDS = {}, {}


def netlist():
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "n.net")
        subprocess.run([os.path.join(ROOT, "tools", "p2k", "bin", "kicad-cli"), "sch", "export", "netlist", "-o", f, SCH], check=True, capture_output=True)
        root = parse(open(f).read())
    for c in find_all(find(root, "components"), "comp"):
        LINK[find(c, "ref")[1]] = find(find(c, "sheetpath"), "tstamps")[1] + find(c, "tstamps")[1]
        FIELDS[find(c, "ref")[1]] = {find(x, "name")[1]: (x[2] if len(x) > 2 else "") for x in find_all(find(c, "fields"), "field")}
    return {find(n, "name")[1]: [(find(p, "ref")[1], find(p, "pin")[1]) for p in find_all(n, "node")] for n in find_all(find(root, "nets"), "net")}


NETS = netlist()
PAD_NET = {rp: n for n, ps in NETS.items() for rp in ps}


def load():
    items = {}
    for n in NETS:
        items[n] = pcbnew.NETINFO_ITEM(board, n)
        board.Add(items[n])
    have = set()
    for ref, p in PARTS.items():
        lib, name = p["footprint"].split(":")
        d = os.path.join(ROOT, "lib", lib + ".pretty")
        fp = pcbnew.FootprintLoad(d if os.path.isdir(d) else os.path.join(MOUNT, "share", "kicad", "footprints", lib + ".pretty"), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(p["value"])
        fp.Reference().SetLayer(pcbnew.F_Fab)                          # no silkscreen text, as on 5.2
        fp.SetDNP(p["status"] == "dnp")
        fp.SetExcludedFromBOM(p["status"] == "dnp")
        fp.SetPath(pcbnew.KIID_PATH(LINK[ref]))
        for k, v in FIELDS[ref].items():
            if k not in ("Footprint", "Datasheet"):
                fp.SetField(k, v)
                next(f for f in fp.GetFields() if f.GetName() == k).SetVisible(False)
        have |= {(ref, pad.GetNumber()) for pad in fp.Pads()}
        for pad in fp.Pads():
            if (ref, pad.GetNumber()) in PAD_NET:
                pad.SetNet(items[PAD_NET[ref, pad.GetNumber()]])
        board.Add(fp)
        fps[ref] = fp
    lost = sorted(set(PAD_NET) - have)
    if lost:
        raise SystemExit(f"schematic pins without a pad: {lost}")


def uv(p):
    return ToMM(p.x) - 100, 100 - ToMM(p.y)


def court(fp):
    """Courtyard box u0 v0 u1 v1 (all courtyards here are rectangles turned by 90 degree steps)"""
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    bs = []
    for g in fp.GraphicalItems():
        if g.GetLayer() == layer:
            b = g.GetBoundingBox()                                     # with the line width: take it off
            b.Inflate(-(g.GetWidth() // 2))
            bs.append((*uv(b.GetOrigin()), *uv(b.GetEnd())))
    u0, v1, u1, v0 = min(b[0] for b in bs), max(b[1] for b in bs), max(b[2] for b in bs), min(b[3] for b in bs)
    return u0, v0, u1, v1


SIDE = {}


def put(ref, side, u, v, pads=None, way=None, box=True):
    """Place ref with the middle of its courtyard (box) or its origin at u, v"""
    fp = fps[ref]
    assert ref not in SIDE, ref
    SIDE[ref] = side
    if side == "A":
        fp.Flip(VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if pads:
        want, best = DIR[way], None
        for rot in (0, 90, 180, 270):
            fp.SetOrientationDegrees(rot)
            c = court(fp)
            ps = [uv(p.GetPosition()) for p in fp.Pads() if p.GetNumber() in pads]
            s = sum((x - (c[0] + c[2]) / 2) * want[0] + (y - (c[1] + c[3]) / 2) * want[1] for x, y in ps) / len(ps)
            if best is None or s > best[0] + 1e-6:
                best = (s, rot)
        fp.SetOrientationDegrees(best[1])
    fp.SetPosition(VECTOR2I(FromMM(100 + u), FromMM(100 - v)))
    if box:
        c = court(fp)
        fp.Move(VECTOR2I(FromMM(u - (c[0] + c[2]) / 2), FromMM((c[1] + c[3]) / 2 - v)))
    return court(fp)


def size(ref):
    c = court(fps[ref])
    return c[2] - c[0], c[3] - c[1]


def row(side, uc, v, refs, first_near=None):
    """Small parts side by side, standing upright, centred on uc. first_near = (ref, pad): start at the end where this pad is.
    refs = [(ref, pads, way)]"""
    if first_near:
        x = uv(next(p for p in fps[first_near[0]].Pads() if p.GetNumber() == first_near[1]).GetPosition())[0]
        if x > uc:
            refs = refs[::-1]
    w = [min(size(r[0])) if r[2] in ("up", "down") else max(size(r[0])) for r in refs]
    u = uc - sum(w) / 2
    for (r, pads, way), x in zip(refs, w):
        put(r, side, u + x / 2, v, pads or ["1"], way or "left")
        u += x + 0.005


def pack(side, box, refs, top=True):
    """Shelves in box = (u0, v0, u1, v1), parts lying flat, in the order given; an entry (ref, "v") stands upright, (ref, "r") is turned round"""
    u0, v0, u1, v1 = box
    u, v, h = u0, v1 if top else v0, 0
    for e in refs:
        r, upright, back = (e[0], e[1] == "v", e[1] == "r") if isinstance(e, tuple) else (e, False, False)
        w, t = sorted(size(r), reverse=not upright)
        if upright and w == t:
            pass
        if u + w > u1 + 1e-6 and u > u0:
            v += -h if top else h
            u, h = u0, 0
        c = (u + w / 2, v - t / 2 if top else v + t / 2)
        if (c[1] - t / 2 < v0 - 1e-6) or (c[1] + t / 2 > v1 + 1e-6):
            raise SystemExit(f"region {side} {box}: no room for {r} ({w:.2f} x {t:.2f}, at {u:.2f}, {v:.2f}) and what follows")
        pads, way = longest(r, upright)
        put(r, side, *c, pads, {"left": "right", "right": "left", "up": "down", "down": "up"}[way] if back else way)
        u, h = u + w + 0.01, max(h, t + 0.01)


def longest(r, upright):
    """Pads and direction that lay the long side of the courtyard flat (or upright)"""
    fp = fps[r]
    fp.SetOrientationDegrees(0)
    c = court(fp)
    ps = [(uv(p.GetPosition()), p.GetNumber()) for p in fp.Pads() if p.GetNumber()]
    flat = c[2] - c[0] >= c[3] - c[1]
    k = 0 if flat else 1
    m = (c[k] + c[k + 2]) / 2
    lo = [n for q, n in ps if q[k] < m - 0.1]
    return lo, "down" if upright else "left"


UQ, V0 = {"1": 17.75, "2": 26.25, "3": 33.15}, 26.0
IU, IV = 45.7, 31.8
SCREWS = ((17.65, V0), (33.4, V0))                                          # M3, PEEK: between the bars, at the columns of cells 1 and 3


def place():
    for c in ("11", "12", "21", "22", "31", "32"):
        u, high = UQ[c[0]], c[1] == "1"
        s, out, inn = (1, "up", "down") if high else (-1, "down", "up")
        put(f"Q{c}", "A", u, V0 + s * 3.95, ["1", "2"], out)
        put(f"DRV{c}", "A", u, V0 + s * 11.2, ["5", "6", "7", "8"], inn)
        # between driver and gate: G-S resistor beside pin 5, off and on resistors, supply capacitors beside pin 8
        row("A", u, V0 + s * 6.56, [(f"R{c}3", "1", inn), (f"R{c}2", "1", out), (f"R{c}1", "1", out), (f"C{c}3", "1", out), (f"C{c}4", "1", out)], (f"DRV{c}", "5"))
        if c == "12":                                                   # side A has no room beside J3: on side B under the driver
            put("R124", "B", 19.60, 11.5, ["1"], "down"), put("R125", "B", 20.55, 11.5, ["1"], "down")
            put("C121", "B", 20.75, 13.45, ["1"], "down"), put("C122", "B", 19.38, 14.9, ["1"], "left")
            continue
        row("A", u, V0 + s * 15.84, [(f"R{c}4", "1", out), (f"R{c}5", "1", out), (f"C{c}1", "1", inn), (f"C{c}2", "1", inn)], (f"DRV{c}", "1"))
        if c != "12":
            us = u + {"3": 0.6, "2": 0 if high else 0.3, "1": 0}[c[0]]
            put(f"PS{c}", "B", us, 39.75 if high else 13.47, list("123456"), out)
            row("B", us, 43.66 if high else 9.57, [(f"C{c}5", "1", "right" if high else "left"), (f"C{c}6", "1", "down")])     # 5 V beside pin 2
            # pad 1 of the 22 uF beside pins 7 and 8 and above pin 8 of the driver
            caps = [(f"C{c}8", "1", "left" if high else "right"), (f"C{c}7", "1", "down")]
            row("B", us - (0 if c == "11" else .44 if c == "21" else .17 if high else .1), 35.8 if high else 17.42, caps)
    # capacitors of the cells: two beside each other between the FETs, the third behind them
    for refs, us, ub, top, bot in ((("C1", "C2", "C3"), (11.2, 14.41), 13.2, "DC+", "GND"), (("C5", "C6", "C7"), (20.85, 24.07), 22.1, "C1P", "C1N"),
                                   (("C8", "C9", "C10"), (28.3, 30.61), 29.4, "C2P", "C2N")):
        for r, u, sd in zip(refs, (*us, ub), "AAB"):
            put(r, sd, u, V0 + (0.65 if r == "C3" else 0), ["1"], "up" if PAD_NET[r, "1"] == top else "down")
    put("C4", "B", 14.75, 13.3, ["1"], "left")
    # balancing resistors, clamps and snubber places on side B
    for c, u, v in (("11", 17.75, 31.95), ("21", 26.25, 31.95), ("31", 32.29, 31.95), ("12", 16.8, 20.7), ("22", 25.9, V0), ("32", 32.65, 20.7)):
        put(f"R{c}6", "B", u, v, ["1"], "up")
    put("D1", "B", 13.3, 33.0, ["1"], "up")
    put("D2", "B", 13.4, 20.4, ["1"], "up")
    put("R2", "B", UQ["2"] + .25, 22.4, ["1"], "right"), put("C12", "B", UQ["2"] + .25, 19.4, ["1"], "left")
    for r, c, u in (("R1", "C11", 18.67), ("R3", "C13", 34.52)):                       # under the screw heads: joint at the top
        put(c, "B", u, 21.4, ["1"], "up"), put(r, "B", u + 1.46, 21.4, ["1"], "down")
    # high-voltage ends of the measuring chains at the FETs
    for refs, u, v, s in ((("R501", "R502", "R503"), 22.0, 33.0, 1), (("R511", "R512", "R513"), 29.75, 33.0, 1), (("R504", "R505", "R506"), 23.15, 20.9, -1), (("R514", "R515", "R516"), 30.1, 20.9, -1)):
        for k, r in enumerate(refs):
            put(r, "B", u, v + s * 4.57 * k, ["1"], "down" if s > 0 else "up")
    for k, r in enumerate(("R521", "R522", "R523")):
        put(r, "A", 2.7 + 4.57 * k, 4.8, ["1"], "left")
    # slow leg
    put("Q41", "A", 5.0, 30.0, list("1234"), "down")
    put("Q42", "A", 5.0, 20.4, list("1234"), "down")
    put("DRV41", "B", 5.6, 24.0, [str(k) for k in range(1, 9)], "down")
    put("C41", "B", 2.7, 31.3, ["1"], "left")
    put("R45", "B", 2.1, 33.25, ["2"], "left")
    put("R47", "B", 5.1, 33.25, ["1"], "left")
    put("R41", "B", 2.9, 35.2, ["2"], "left")
    put("D41", "B", 4.1, 40.0, ["A"], "right")
    put("C42", "B", 9.6, 40.0, ["1"], "left")
    put("C43", "B", 9.6, 42.05, ["1"], "left")
    put("C46", "B", 9.48, 30.7, ["1"], "left")                          # 15 V beside pins 9 and 11 of the driver
    for r, u, v, p in (("C44", 3.70, 17.27, "1"), ("C45", 6.75, 17.27, "2"), ("R44", 5.90, 15.8, "2"), ("R46", 9.05, 15.8, "2"),
                       ("R48", 9.05, 14.33, "1"), ("R42", 2.10, 15.8, "1"), ("R43", 2.10, 14.33, "1")):
        put(r, "B", u, v, [p], "left")                                  # logic side of the driver, gate resistors at the gate of Q42
    # inductor, sensor, connectors
    put("L1", "B", IU, IV, ["2"], "up")
    put("U1", "A", 44.05, 15.35, ["1", "2", "3", "4", "5", "6", "7", "8"], "left")
    for j, u in (("J1", 2.7), ("J2", 10.95), ("J3", 19.2), ("J4", 42.95)):
        put(j, "B", u, 9.08, box=False)
    put("J5", "B", 30.5, 6.5, box=False)
    put("C17", "B", 36.85, 10.2, ["1"], "down")                             # beside J5, not between the sockets
    pack("B", (47.04, 0.6, 50.0, 7.3), ["C19", "C18", "R509", "C503", "R519", "C513"])
    # signals
    pack("A", (14.4, 0.6, 49.8, 5.98), [("U51", "r"), ("U52", "r"), ("U61", "r"), ("U63", "r"), "D61", "D63", ("R607", "v"), ("R606", "v"),             # pin 8 at the top, its capacitor over it
                                         ("C531", "v"), "R507", "R508", ("C532", "v"), "R517", "R518", ("C604", "v"), "R524", "R525", ("C606", "v"), "R604", "R605",
                                         ("C601", "v"), ("C602", "v"), ("C603", "v"), ("R603", "v"), ("R601", "v"), ("R602", "v")], False)
    pack("A", (15.7, 6.05, 22.4, 8.0), ["C501", "C502", "C511", "C512", "C521"], False)
    put("C14", "A", 50.9, 11.6, ["1"], "up")                                     # beside pins 15 and 16 of the sensor
    pack("A", (50.1, 12.6, 54.1, 21.55), ["R9", "R10", "R6", "C16", "R4", "R5", "R7", "R8"])
    pack("A", (39.3, 28.9, 54.2, 34.2), ["U67", "U65", "U64", "U66", ("C611", "r"), "C610", "C612", "C607", "C608", "C609", "R621"])
    put("R623", "A", 53.6, 37.2, ["1"], "down")
    put("R625", "A", 53.6, 35.2, ["1"], "down")                                 # at the gate that drives it
    pack("A", (38.6, 36.24, 44.3, 38.2), ["R622", "R626"], False)                # the enables leave upwards
    # comparator U62 right of the mains copper, its capacitors under it
    pack("B", (37.95, 13.1, 44.35, 17.6), [("R610", "v"), ("R611", "v"), ("R614", "v"), ("R615", "v"), "R612", "R616"])
    put("U62", "B", 47.58, 15.85, list("5678"), "left")
    put("D62", "B", 52.48, 15.65, ["3"], "down")
    row("B", 47.6, 13.18, [(r, "1", "up") for r in ("C605", "C616", "C615", "C613", "C614")])
    put("R617", "B", 49.15, 11.4, ["1"], "left"), put("R613", "B", 52.15, 11.4, ["1"], "left")
    for k in range(12):                                                           # test pads
        put(f"TP{k + 1}", "B", *((14.45 + 1.3 * (k % 2), 1.3 + 1.35 * (k // 2)) if k < 8 else (46.4, 1.3 + 1.3 * (k - 8))))


def outline():
    pts = [(0, V_MIN), (L, V_MIN), (L, V_TAB), (L_TAB, V_TAB), (L_TAB, H), (0, H)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(VECTOR2I(FromMM(100 + a[0]), FromMM(100 - a[1])))
        s.SetEnd(VECTOR2I(FromMM(100 + b[0]), FromMM(100 - b[1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(FromMM(0.1))
        board.Add(s)


def screws():
    for k, (u, v) in enumerate(SCREWS):
        fp = pcbnew.FootprintLoad(os.path.join(ROOT, "lib", "pfc_plugin.pretty"), "Screw_M3_PEEK")
        fp.SetFPID(pcbnew.LIB_ID("pfc_plugin", "Screw_M3_PEEK"))
        fp.SetReference(f"H{k + 1}"), fp.SetValue("M3 PEEK")
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.SetPosition(VECTOR2I(FromMM(100 + u), FromMM(100 - v)))
        board.Add(fp)


load()
place()
screws()
missing = set(PARTS) - set(SIDE)
if missing:
    raise SystemExit(f"not placed: {sorted(missing)}")
outline()
board.SetCopperLayerCount(6)
OUT = sys.argv[sys.argv.index("--out") + 1]
pcbnew.SaveBoard(OUT, board)
import place_check  # noqa: E402
sys.exit(place_check.main(sys.modules[__name__]))
