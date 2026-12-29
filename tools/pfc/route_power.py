#!/usr/bin/env python3
"""Power copper: the three switching cells with gate circuits and isolated supplies, the slow leg, the mains path, feeds to the connectors.

    tools/p2k/bin/kipy tools/pfc/route_power.py PLACED.kicad_pcb OUT.kicad_pcb

Coordinates u, v as in place_board.py. Layers: B.Cu cells and gate circuits; In4 (0.1 mm under B.Cu) GND under the commutation loops
and an island at source potential under each gate circuit; F.Cu third capacitors, balancing resistors, supplies, SW to the inductor;
In2 DC+; In1 GND only at the bus capacitor, the connector and the slow-leg driver (none under the switching nodes); none on In3.
AC2 runs on In2 and In3 from Q41/Q42 to J1: on the outer layers the source of Q42 and the driver are in the way."""
import os
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import spacing_rules  # noqa: E402

b = pcbnew.LoadBoard(sys.argv[1])
LAY = {n: b.GetLayerID(n) for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")}
F, I1, I2, I3, I4, B = LAY
PADS, NETS = {}, {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNumber():
            PADS.setdefault((fp.GetReference(), p.GetNumber()), p)
            pin = (fp.GetReference(), p.GetNumber())
            if p.GetNetname() and pin not in NETS.setdefault(p.GetNetname(), []):
                NETS[p.GetNetname()].append(pin)
VEC = lambda u, v: VECTOR2I(FromMM(100 + u), FromMM(100 - v))  # noqa: E731
UQ, V0 = {"1": 17.75, "2": 26.25, "3": 33.15}, 26.0


def net(ref, pin):
    return PADS[ref, pin].GetNetname()


N = {k: net(*p) for k, p in {"DC+": ("C1", "1"), "GND": ("C1", "2"), "C1P": ("C5", "1"), "C1N": ("C5", "2"), "C2P": ("C8", "1"), "C2N": ("C8", "2"), "SW": ("L1", "2")}.items()}
code = {n: b.FindNet(n) for n in NETS}


def track(n, layer, w, *pts):
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(VEC(*p)), t.SetEnd(VEC(*q)), t.SetWidth(FromMM(w)), t.SetLayer(LAY[layer]), t.SetNet(code[N.get(n, n)])
        b.Add(t)


def via(n, *pts, d=0.5, h=0.3):
    for p in pts:
        t = pcbnew.PCB_VIA(b)
        t.SetPosition(VEC(*p)), t.SetWidth(FromMM(d)), t.SetDrill(FromMM(h)), t.SetNet(code[N.get(n, n)])
        b.Add(t)


def zone(n, layer, pts, prio=1, name=""):
    z = pcbnew.ZONE(b)
    z.SetLayer(LAY[layer])
    z.SetNet(code[N.get(n, n)])
    o = z.Outline()
    o.NewOutline()
    for p in pts:
        o.Append(VEC(*p))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(FromMM(0.15))
    z.SetMinThickness(FromMM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if layer in (F, B) else pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefSpokeWidth(FromMM(0.8))
    z.SetThermalReliefGap(FromMM(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name or f"{n.split('/')[-1]} {layer}")
    b.Add(z)


def box(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def turn(pts, uc):
    """Point reflection: the low side of each cell is the high side turned by 180 degrees"""
    return [(2 * uc - u, 2 * V0 - v) for u, v in pts]


# ---- side A, power -------------------------------------------------------------------------------------------------------------
def node(ua, ub):
    """Copper between the source of the FET at ua and the drain of the FET at ub, with the strip up to pin 5 of the driver at ua"""
    return [(ua + .65, 27.3), (ua + 1.05, 26.9), (ub - 1.2, 26.9), (ub - .8, 27.3), (ub - .8, 28.8), (ub - .65, 29.0), (ub - .65, 30.72), (ub - 1.0, 31.1), (ub - 2.8, 31.1),
            (ub - 2.8, 31.45), (ua + 3.45, 31.45), (ua + 3.45, 35.7), (ua + 2.45, 35.7), (ua + 2.45, 31.45), (ua + .65, 31.45)]


zone("DC+", B, [(1.2, 29.2), (1.2, 34.3), (12.0, 34.3), (12.0, 36.2), (14.6, 36.2), (14.9, 34.3), (14.9, 31.1), (16.75, 31.1), (17.1, 30.72), (17.1, 29.0), (16.95, 28.8), (16.95, 27.3), (16.55, 26.9),
                (9.6, 26.9), (9.6, 28.5), (8.9, 29.2)])
zone("GND", B, [(9.65, 25.1), (16.7, 25.1), (17.1, 24.7), (17.1, 20.55), (15.3, 20.55), (15.3, 16.3), (9.7, 16.3), (9.7, 11.0), (0.6, 11.0), (0.6, 18.75), (9.65, 18.75)])
zone("C1P", B, node(UQ["1"], UQ["2"]))
zone("C1N", B, turn(node(UQ["1"], UQ["2"]), 22.0))
zone("C2P", B, node(UQ["2"], UQ["3"]))
zone("C2N", B, turn(node(UQ["2"], UQ["3"]), 29.7))
zone("SW", B, [(33.8, 31.45), (35.6, 31.45), (35.6, 35.7), (36.35, 35.7), (36.35, 27.4), (36.9, 26.2), (37.3, 25.4), (37.3, 21.6), (36.7, 20.9), (34.15, 20.9), (33.8, 21.28), (33.8, 23.0), (33.95, 23.2),
                (33.95, 28.4), (33.8, 28.6)])                                                  # wider beside the screw hole

# ---- FETs and gate circuits: the same copper six times --------------------------------------------------------------------------
SRC = {"11": "C1P", "21": "C2P", "31": "SW", "12": "GND", "22": "C1N", "32": "C2N"}
DRN = {"11": "DC+", "21": "C1P", "31": "C2P", "12": "C1N", "22": "C2N", "32": "SW"}
for c in SRC:
    s = 1 if c[1] == "1" else -1
    at = lambda *pts: [(UQ[c[0]] + s * x, V0 + s * y) for x, y in pts]  # noqa: E731
    src, drn, gate = SRC[c], DRN[c], net(f"Q{c}", "1")
    for y in (4.55, 3.35):
        track(drn, B, .33, *at((-.25, y), (-.95, y)))
    for y, w in ((5.15, .33), (3.95, .33), (2.75, .33)):
        track(src, B, w, *at((.22, y), (.95, y)))
    track(src, B, .3, *at((-.15, 2.75), (.22, 2.75)))
    track(gate, B, .25, *at((-.24, 5.2), (-.24, 5.5), (-.01, 6.05)))
    track(gate, B, .3, *at((-.01, 6.05), (1.88, 6.05)))
    track(net(f"DRV{c}", "7"), B, .3, *at((-.5, 8.1), (-.5, 7.85), (-.01, 7.25), (-.01, 7.07)))
    track(net(f"DRV{c}", "6"), B, .4, *at((.7, 8.1), (.7, 7.7), (.93, 7.35), (.93, 7.07)))
    track(net(f"DRV{c}", "8"), B, .5, *at((-1.9, 8.3), (-1.87, 7.04), (-.94, 7.04)))
    track(src, B, .5, *at((-1.87, 6.08), (-.94, 6.08)))
    track(src, B, .5, *at((1.9, 8.3), (1.88, 7.07), (2.8, 7.07)))
    track(src, B, .6, *at((1.9, 8.9), (2.8, 8.9)))
    via(src, *at(*([(-1.87 if c != "31" else -1.77, 6.08)] if c not in ("12", "32") else []), (-.94, 6.08)))      # supply capacitors to the source island; R1 and R3 stand over the outer one
    n = {"11": 8, "21": 6, "31": 1, "12": 3, "22": 8, "32": 6}[c]
    via(src, *at(*[(.82 + .55 * k, 5.15) for k in range(n)]))                       # source: gate return and way to side B
via("SW", *[(34.52 + .525 * k, 31.15) for k in range(4)])

# ---- In4: GND under the loops, islands at source potential under the gate circuits ----------------------------------------------------
zone("GND", I4, [(9.7, 8.4), (9.7, 10.6), (0.6, 10.6), (0.6, 18.9), (9.7, 18.9), (9.7, 44.7), (38.2, 44.7), (38.2, 43.0), (53.8, 43.0), (53.8, 28.3), (39.3, 28.3), (39.3, 21.4), (38.0, 20.9), (38.0, 10.2), (39.3, 9.9), (39.3, 5.7), (46.2, 5.7), (46.2, 27.4), (53.8, 27.4),
                (53.8, 10.8), (49.6, 10.8), (49.6, 0.9), (13.8, 0.9), (13.8, 8.4)], 0, "GND")
for n, *q in (("C1P", 15.2, 30.8, 23.5, 36.8), ("C2P", 23.9, 30.8, 30.4, 36.8), ("SW", 30.8, 30.8, 36.4, 36.8), ("C1N", 20.3, 15.2, 28.65, 21.2), ("C2N", 29.05, 15.2, 35.8, 21.2)):
    zone(n, I4, box(*q), 3)

# ---- side B, power --------------------------------------------------------------------------------------------------------------
zone("DC+", F, [(12.15, 32.65), (12.15, 36.4), (14.6, 36.4), (14.6, 33.97), (19.07, 33.97), (19.07, 32.85), (14.6, 32.85), (14.4, 32.65)])
zone("C1P", F, [(12.15, 29.25), (12.15, 31.35), (19.6, 31.35), (19.6, 32.1), (23.2, 32.1), (23.6, 33.97), (27.57, 33.97), (27.57, 32.85), (23.63, 32.85), (23.63, 28.9), (23.35, 28.3), (23.35, 26.9),
                (20.65, 26.9), (20.65, 28.6), (20.1, 29.25)])
zone("C1N", F, [(12.2, 21.5), (12.2, 23.95), (19.1, 23.95), (20.2, 25.1), (27.0, 25.1), (27.0, 23.98), (24.5, 23.7), (24.5, 21.4), (25.1, 21.1), (25.1, 20.5), (21.7, 20.5), (21.7, 20.1), (19.7, 20.1), (19.7, 21.1), (20.95, 21.1),
                (20.95, 23.05), (17.8, 23.05), (17.8, 21.5)])                                 # with R126, R1 and clamp D2
zone("GND", F, box(11.85, 24.6, 14.55, 25.75))
zone("GND", F, [(15.1, 18.6), (15.1, 20.9), (15.3, 21.1), (19.15, 21.1), (19.15, 20.1), (17.8, 20.0), (17.8, 18.6)])
zone("C2P", F, [(24.93, 29.5), (28.4, 29.5), (28.4, 26.9), (30.35, 26.9), (30.7, 27.3), (30.7, 30.9), (30.63, 31.4), (30.63, 32.85), (33.2, 32.85), (33.2, 33.97), (31.38, 33.97), (31.38, 33.35), (28.87, 33.35), (28.87, 32.0), (27.57, 31.05), (24.93, 31.05)])
zone("C2N", F, [(26.6, 28.02), (27.85, 28.02), (27.85, 25.1), (30.3, 25.1), (30.7, 24.6), (30.7, 21.65), (31.2, 21.15), (35.0, 21.1), (35.0, 18.9), (33.6, 18.9), (33.6, 18.6), (31.55, 18.6), (31.55, 20.5), (28.5, 20.5), (28.5, 21.65), (26.9, 21.65),
                (26.9, 23.1), (27.5, 23.5), (27.5, 26.6), (26.6, 26.9)])
zone("SW", F, [(34.2, 28.6), (33.7, 30.2), (33.7, 31.35), (36.35, 31.4), (47.2, 39.5), (47.2, 42.8), (49.43, 42.8), (49.43, 38.06), (48.28, 38.06), (37.43, 29.96), (37.3, 29.2), (37.3, 20.1), (35.55, 20.1), (35.55, 21.1), (36.8, 21.1), (36.8, 23.05),
               (35.6, 23.4), (35.6, 28.4)])
track(net("R316", "2"), F, .25, (32.29, 30.49), (31.35, 29.6), (31.35, 24.6), (32.0, 23.2), (32.65, 22.16))            # R316 to R326, past the screw hole

# snubber joints, their GND / source ends into the pads of the supply capacitors on side A
for r, u in (("R1", 18.67), ("R3", 34.52)):
    track(net(r, "2"), F, .25, (u, 22.175), (u + 1.46, 22.175))
track(net("R2", "2"), F, .25, (25.8, 22.0), (26.3, 21.6), (26.3, 20.1), (25.8, 19.6))      # between two vias of the source row
# feeds
zone("DC+", I2, box(9.0, 8.3, 14.0, 28.8))                                    # In3 is only 0.11 mm away: 0.3 mm or more beside the PWM lanes
zone("GND", I1, [(9.7, 8.4), (9.7, 10.6), (0.6, 10.6), (0.6, 20.9), (9.7, 20.9), (9.7, 44.7), (36.9, 44.7), (36.9, 41.6), (15.2, 41.6), (15.2, 17.0), (21.6, 17.0), (21.6, 8.4)])
zone("DC+", F, [(8.9, 8.3), (8.9, 9.9), (11.3, 10.7), (11.3, 16.0), (13.1, 16.0), (13.1, 8.3)])
zone("GND", F, [(16.4, 16.0), (18.2, 16.0), (18.2, 10.6), (21.3, 9.9), (21.3, 8.3), (17.1, 8.3), (17.1, 10.0), (16.4, 10.6)])
via("DC+", *[(u, 27.85) for u in (11.9, 12.5, 13.1, 13.7)], (12.5, 34.7), (13.1, 35.6), (13.5, 34.7), (12.5, 33.4), (13.5, 33.4))
via("GND", *[(u, 24.85) for u in (11.9, 12.5, 13.1, 13.7)], (12.7, 18.5), (13.4, 18.5), (14.1, 18.5), (12.7, 19.2), (14.1, 19.2), (17.11, 12.0), (17.11, 12.8), (16.8, 14.5), (17.6, 14.5), (17.2, 15.2))
zone("GND", I1, [(37.9, 10.6), (37.9, 20.0), (53.8, 20.0), (53.8, 10.8), (49.6, 10.8), (49.6, 10.6)], 0, "GND under comparator U62")     # shields it from the mains copper on side A
via("GND", (50.5, 17.255), d=.4, h=.2)                                                # pin 4 of U62, pin 11 of U1
track("GND", F, .3, (49.7, 16.825), (50.5, 17.255))

# ---- isolated supplies: pins 7, 8 and 9-12, output capacitors, vias in the driver's pins 8 and 5 ------------------------------------
for c, off, d in (("11", 0, .17), ("21", 0, -.25), ("31", .6, 0)):                                     # d: capacitors that much further right
    at = lambda *pts: [(UQ[c[0]] + off + x, V0 + y) for x, y in pts]  # noqa: E731
    vdd, src, u = net(f"DRV{c}", "8"), SRC[c], UQ[c[0]]
    zone(vdd, F, at((-1.78, 11.65), (-.75, 11.65), (-.75, 10.9), (-1.11 + d, 10.5), (-1.11 + d, 9.07), (-2.11 + d, 9.07), (-2.11 + d, 10.5), (-1.78, 10.9)), 5)
    track(vdd, F, .3, *at((-1.5, 9.15), (-1.2, 8.7), (1.2, 8.7), (1.5 + d, 9.2)))
    zone(src, F, at((-.48, 11.65), (2.35 + d, 11.65), (2.35 + d, 9.1), (1.95 + d, 9.1), (1.95 + d, 9.85), (.79 + d, 9.85), (.79 + d, 9.07), (-.21 + d, 9.07), (-.21 + d, 10.5), (-.25, 10.85), (-.48, 10.85)), 5, f"{src} supply")
    via(src, *at((2.17 + d if c == "21" else 2.2 + d, 9.3)), d=.4, h=.2)
    if c == "31":
        via(vdd, (31.85, 35.3), d=.4, h=.2)
        track(vdd, B, .3, (31.85, 35.3), (31.3, 35.3))
    else:
        via(vdd, (u - 1.8, 35.3))
for c, us, tab, vv in (("22", 26.55, 24.0, 28.16), ("32", 33.75, 31.0, 35.2)):
    vdd, src = net(f"DRV{c}", "8"), SRC[c]
    zone(vdd, F, [(us + .78, 15.57), (us + 1.8, 15.57), (us + 1.92, 16.6), (us + 1.92, 17.22), (us + .9, 17.3), (us + .9, 18.15), (us - .1, 18.15), (us - .1, 16.7), (us + .78, 16.6)], 5)
    zone(src, F, [(us + .48, 15.57), (us - 1.78, 15.57), (us - 1.78, 16.0), (tab, 16.0), (tab, 16.85), (us - 2.01, 16.85), (us - 2.01, 18.15), (us - 1.01, 18.15), (us - 1.01, 16.4), (us + .48, 16.4)], 5, f"{src} supply")
    q = us + 1.61
    track(src, F, .5, (q, 17.95), (q - .35, 18.6), (q - .7, 19.2))
    via(vdd, (vv, 16.85))
    via(src, (UQ[c[0]] - 1.91 + (.3 if c == "32" else 0), 16.45))

# ---- slow leg -------------------------------------------------------------------------------------------------------------------
LFH, LFL, G41, G42, VDDA, DK = net("DRV41", "15"), net("DRV41", "10"), net("Q41", "1"), net("Q42", "1"), net("DRV41", "16"), net("D41", "C")
N["AC2"], N["AC1"], N["L_IN"] = net("J1", "1"), net("J4", "1"), net("L1", "1")
zone("AC2", B, [(1.2, 19.8), (8.6, 19.8), (8.6, 24.55), (7.2, 25.0), (7.0, 25.6), (7.0, 27.6), (1.2, 27.6)])
via("AC2", *[(1.9 + .72 * k, v) for v in (23.25, 24.0) for k in range(8)])
for lay in (I2, I3):
    zone("AC2", lay, box(0.6, 8.0, 8.4, 24.9))
# bootstrap supply and gate of Q41 on side B; the gate crosses under the DC+ copper on In3
zone("AC2", F, [(3.3, 27.0), (4.3, 27.0), (4.3, 30.4), (4.75, 30.4), (4.75, 32.2), (3.6, 32.2), (3.6, 30.2), (3.3, 29.9)])
via("AC2", (3.55, 27.27), (4.05, 27.27), d=.4, h=.2)
track("AC2", F, .5, (4.45, 31.9), (5.92, 33.1))
track(LFH, F, .4, (2.42, 29.3), (2.7, 30.0), (2.7, 32.6), (2.92, 33.1))
track(VDDA, F, .5, (1.16, 29.3), (1.2, 31.0))
track(VDDA, F, .3, (.9, 31.8), (.5, 32.3), (.5, 34.2), (1.1, 34.8))
track(DK, F, .5, (4.36, 35.6), (2.6, 36.9), (2.05, 37.8), (2.05, 39.6))
track(G41, F, .25, (1.28, 33.5), (1.45, 34.02), (4.1, 34.02), (4.28, 33.6))
track(G41, F, .25, (4.1, 34.02), (5.1, 34.02), (5.6, 34.6), (5.6, 35.55))
via(G41, (5.6, 35.55))
track(G41, I3, .4, (5.6, 35.55), (8.0, 33.1), (8.0, 24.91))
via(G41, (8.0, 24.91), d=.4, h=.2)
track(G41, B, .4, (8.0, 24.91), (8.0, 25.9))
# 15 V and GND of the driver, gate of Q42, dead-time pin, supply of the logic side
V15 = net("D41", "A")
track(V15, F, .5, (6.15, 40.0), (8.65, 40.0), (8.65, 42.05))
track(V15, F, .5, (8.65, 40.0), (9.2, 38.9), (9.2, 32.0), (8.75, 31.0))
track(V15, F, .4, (7.5, 29.45), (7.65, 29.95), (8.5, 30.4))
track("GND", F, .5, (10.55, 40.0), (10.55, 42.05))
via("GND", (10.55, 41.02))
track("GND", F, .6, (10.05, 29.3), (10.2, 30.5))
track("GND", F, .8, (10.05, 28.0), (10.5, 26.4), (12.5, 25.15))
track(LFL, F, .4, (8.78, 27.9), (8.78, 27.4), (9.45, 26.9), (9.45, 22.0), (10.85, 20.6), (10.85, 18.2), (9.88, 16.8), (9.88, 15.8))
track(G42, F, .4, (8.25, 15.8), (8.25, 14.33))
via(G42, (8.25, 15.95))
track(G42, B, .4, (8.25, 15.95), (8.1, 16.4))
track(net("DRV41", "6"), F, .3, (7.5, 18.6), (7.5, 17.3), (7.0, 16.75), (6.73, 16.1))
track(net("DRV41", "3"), F, .4, (3.69, 18.6), (3.0, 17.5))
zone("GND", F, [(0.4, 11.0), (0.4, 20.8), (11.2, 20.8), (11.2, 16.5), (10.9, 16.0), (10.9, 11.0)], 0)
via("GND", (9.3, 12.0), (9.3, 12.9))

# ---- mains path: J4 - U1 - L1, on side A; no copper under the middle of the sensor --------------------------------------------------------
zone("AC1", B, [(38.37, 15.05), (38.37, 10.6), (40.5, 10.2), (40.83, 9.93), (40.83, 8.23), (45.07, 8.23), (45.07, 9.95), (43.2, 9.95), (41.4, 12.2), (41.0, 13.2), (41.0, 15.05)])
zone("L_IN", B, [(38.37, 15.7), (38.37, 20.6), (39.6, 21.3), (41.3, 22.0), (41.97, 23.2), (41.97, 26.3), (44.2, 26.3), (44.2, 20.8), (43.0, 20.6), (41.4, 18.8), (41.0, 17.8), (41.0, 15.7)])

import route_signals  # noqa: E402
route_signals.run(sys.modules[__name__])
import route_logic  # noqa: E402
route_logic.run(sys.modules[__name__], os.path.dirname(os.path.abspath(sys.argv[2])))
spacing_rules.write(NETS, os.path.join(ROOT, "kicad_pfc", "pfc_plugin.kicad_dru"), os.path.join(ROOT, "kicad_pfc", "pfc_plugin.kicad_pro"))
for t in b.GetTracks():                                                          # vias stand in pads: filled and capped, as ordered
    if t.Type() == pcbnew.PCB_VIA_T:
        t.SetFillingMode(pcbnew.FILLING_MODE_FILLED), t.SetCappingMode(pcbnew.CAPPING_MODE_CAPPED)
pcbnew.SaveBoard(sys.argv[2], b, True)
STACK = [("F.Cu", .035), ("prepreg", .0994), ("In1.Cu", .0152), ("core", .55), ("In2.Cu", .0152), ("prepreg", .1088), ("In3.Cu", .0152), ("core", .55), ("In4.Cu", .0152), ("prepreg", .0994), ("B.Cu", .035)]
rows, k = ['(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))'], 0                   # JLC06161H-3313: the thin outer prepreg the loops rely on
for name, d in STACK:
    if name.endswith("Cu"):
        rows.append(f'(layer "{name}" (type "copper") (thickness {d}))')
    else:
        k += 1
        rows.append(f'(layer "dielectric {k}" (type "{name}") (thickness {d}) (material "FR4") (epsilon_r {4.1 if name == "prepreg" else 4.6}) (loss_tangent 0.02))')
rows.append('(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))')
text = open(sys.argv[2]).read()
assert text.count("\t(setup\n") == 1 and "(stackup" not in text
open(sys.argv[2], "w").write(text.replace("\t(setup\n", "\t(setup\n\t\t(stackup " + " ".join(rows) + ' (copper_finish "ENIG") (dielectric_constraints no))\n'))
print(f"{len(b.GetTracks())} tracks and vias, {len(b.Zones())} zones")
