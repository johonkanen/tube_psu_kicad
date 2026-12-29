#!/usr/bin/env python3
"""Stray capacitance from the switching nets to the measuring amplifiers, comparator U62 and the fault nets, and the voltage step it causes there.

    tools/p2k/bin/kipy tools/pfc/coupling.py

Estimate, on the high side: every 0.1 mm of a sensitive track (and its pads) looks up and down to the first copper; copper of a switching
net counts as a plate of width w + 2 h, copper beside the track on the same layer as two parallel strips over the nearest plane. A via counts
on every layer as a short strip. AC1 and L_IN: 10 V fast step, an assumption (ringing of the mains side), to be measured at the first test.
Not covered: magnetic pickup, common-mode current of the UCC33420, ground bounce."""
import collections
import math
import os

import pcbnew
from pcbnew import FromMM, ToMM

b = pcbnew.LoadBoard(os.environ.get("PFC_BOARD", "kicad_pfc/pfc_plugin.kicad_pcb"))
LAY = [b.GetLayerID(n) for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")]
GAP = [0.10, 0.55, 0.11, 0.55, 0.10]                          # mm between the copper layers, 6 layers 1.6 mm with thin outer prepreg
EPS = 8.854e-3 * 4.3                                           # pF/mm
STEP = {n: 133.0 for n in ("C1P", "C2P", "C1N", "C2N", "SW")}  # V per edge: one level of 400 V / 3
STEP |= {"AC1": 10.0, "L_IN": 10.0}
short = lambda n: n.split("/")[-1]  # noqa: E731
sys_nets = {}
for f in b.GetFootprints():
    for p in f.Pads():
        sys_nets.setdefault(p.GetNetname(), []).append((f.GetReference(), p.GetNumber()))
SRC = {"11": "C1P", "21": "C2P", "31": "SW", "22": "C1N", "32": "C2N"}
for n, pins in sys_nets.items():                               # gate circuits and isolated supplies ride on their source
    if any(r[:3] == "DRV" and r[3:] in SRC and p in "5678" or r[:2] == "PS" and r[2:] in SRC and p.isdigit() and int(p) >= 7 for r, p in pins):
        STEP.setdefault(short(n), 133.0)
    if "PFC_PWM" in n:
        STEP[short(n)] = 3.3
IN = {("U51", "3"): ("VCF1 +", 120), ("U51", "2"): ("VCF1 -", 120), ("U51", "5"): ("VCF2 +", 120), ("U51", "6"): ("VCF2 -", 120), ("U52", "3"): ("DC+", 120), ("U1", "12"): ("current sensor", 15), ("R6", "1"): ("sensor after R9", 15),
      ("U62", "2"): ("U62 cell 1 -", 24), ("U62", "3"): ("U62 cell 1 +", 24), ("U62", "5"): ("U62 cell 2 +", 24), ("U62", "6"): ("U62 cell 2 -", 24),
      ("U64", "6"): ("nFAULT", 20), ("U64", "1"): ("SUP_EN", 25), ("U64", "3"): ("HOLD_N", 8), ("U64", "4"): ("TRIP", 8)}          # logic: pin and track capacitance only
LIMIT = {"nFAULT": 500.0, "SUP_EN": 500.0, "HOLD_N": 500.0, "TRIP": 500.0}                     # mV; amplifiers and comparators below
sens = {n: next(IN[p] for p in pins if p in IN) for n, pins in sys_nets.items() if any(p in IN for p in pins)}
shape = [collections.defaultdict(pcbnew.SHAPE_POLY_SET) for _ in LAY]
for i, l in enumerate(LAY):
    for z in b.Zones():
        if z.IsOnLayer(l):
            shape[i][z.GetNetname()].Append(z.GetFilledPolysList(l))
    for t in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]:
        if t.IsOnLayer(l):
            t.TransformShapeToPolygon(shape[i][t.GetNetname()], l, 0, FromMM(.02), pcbnew.ERROR_INSIDE)
    for s in shape[i].values():
        s.Simplify()
box = [{n: s.BBox() for n, s in d.items()} for d in shape]


def at(i, p, margin=0):
    """nets with copper within margin of p on layer i"""
    return [n for n, s in shape[i].items() if box[i][n].GetInflated(margin).Contains(p) and s.Collide(p, margin)]


worst = 0
for n, (name, c_in) in sorted(sens.items(), key=lambda x: x[1][0]):
    cap, where = collections.Counter(), {}
    for t in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads() if not p.GetDrillSizeX()]:
        if t.GetNetname() != n or False:
            continue
        if isinstance(t, pcbnew.PCB_VIA):                      # a strip 0.3 mm long on every layer
            p = t.GetPosition()
            for i in range(6):
                for x in at(i, p, FromMM(3)):
                    if short(x) in STEP:
                        s = ToMM(int(math.sqrt(shape[i][x].SquaredDistance(p, False)))) - .2
                        c = EPS * .3 * math.log(1 + (.6 / max(s, .1)) ** 2) / (math.log(8 * .3 / .4 + 1) ** 2) * math.pi / 2
                        cap[x] += c
                        where.setdefault(x, []).append((c, LAY[i], ToMM(p.x) - 100, 100 - ToMM(p.y)))
            continue
        i = next(k for k, l in enumerate(LAY) if t.IsOnLayer(l))
        if isinstance(t, pcbnew.PAD):
            q, z = t.GetPosition(), t.GetBoundingBox()
            pts, w, ds = [q], ToMM(min(z.GetWidth(), z.GetHeight())), ToMM(max(z.GetWidth(), z.GetHeight()))
        else:
            a, e, L = t.GetStart(), t.GetEnd(), ToMM(t.GetLength())
            k = max(1, round(L / .1))
            pts, w, ds = [pcbnew.VECTOR2I(int(a.x + (e.x - a.x) * (j + .5) / k), int(a.y + (e.y - a.y) * (j + .5) / k)) for j in range(k)], ToMM(t.GetWidth()), L / k
        for p in pts:
            near = .55
            for d in (-1, 1):
                h, j = 0, i
                while 0 <= j + d <= 5:
                    h += GAP[min(j, j + d)]
                    j += d
                    hit = [x for x in at(j, p) if x != n]
                    if hit:
                        near = min(near, h)
                        if short(hit[0]) in STEP:
                            c = EPS * (w + 2 * h) / h * ds
                            cap[hit[0]] += c
                            where.setdefault(hit[0], []).append((c, LAY[i], ToMM(p.x) - 100, 100 - ToMM(p.y)))
                        break
            for x in at(i, p, FromMM(3)):
                if short(x) in STEP:
                    s = ToMM(int(math.sqrt(shape[i][x].SquaredDistance(p, False))))
                    c = EPS * ds * math.log(1 + (2 * near / max(s, .1)) ** 2) / (math.log(8 * near / w + 1) ** 2) * math.pi / 2     # mutual capacitance over a plane
                    cap[x] += c
                    where.setdefault(x, []).append((c, LAY[i], ToMM(p.x) - 100, 100 - ToMM(p.y)))
    dv = sum(c * STEP[short(x)] for x, c in cap.items()) / c_in * 1000                             # all at once: they never switch together
    one = max(((c * STEP[short(x)] / c_in * 1000, x) for x, c in cap.items()), default=(0, "-"))
    limit = LIMIT.get(name, 15.0)                                                                  # mV: 2.2 V of a flying capacitor (6.72 mV/V), 0.23 A, a third of the margin of U62
    worst = max(worst, one[0] / limit)
    x = max(where.get(one[1], [(0, 0, 0, 0)]))
    print(f"{name:15s} {short(n):14s} {sum(cap.values()) * 1000:6.1f} fF, largest step {one[0]:5.1f} mV from {short(one[1])}{'' if one[0] < limit else '   TOO MUCH'}  (most at {b.GetLayerName(x[1])} {x[2]:.1f}, {x[3]:.1f})")
raise SystemExit(worst >= 1)
