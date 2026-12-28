#!/usr/bin/env python3
"""Narrowest copper of each power path: the widest disc that can travel through one copper shape from one pad group to the other.

    tools/p2k/bin/kipy tools/pfc/necks.py

Temperature rise from IPC-2221 (outer 35 um, inner 17 um as if in still air), current from PFC_FC_PLAN.md: 2.6 A rms mains, 1.4 A bus."""
import math
import os

import pcbnew
from pcbnew import FromMM, ToMM

b = pcbnew.LoadBoard(os.environ.get("PFC_BOARD", "kicad_pfc/pfc_plugin.kicad_pcb"))
PATHS = [("AC1", "B.Cu", ("J4", "1"), ("U1", "4"), 2.6), ("L_IN", "B.Cu", ("U1", "5"), ("L1", "1"), 2.6), ("SW", "F.Cu", (35.57, 31.15), ("L1", "2"), 2.6),
         ("SW", "B.Cu", ("Q32", "3"), (35.05, 31.15), 2.6), ("AC2", "B.Cu", ("Q41", "3"), (4.0, 23.5), 2.6), ("AC2", "In2.Cu", (4.0, 23.5), ("J1", "2"), 1.3), ("AC2", "In3.Cu", (4.0, 23.5), ("J1", "2"), 1.3),
         ("GND", "B.Cu", ("Q42", "3"), ("C1", "2"), 2.6), ("DC+", "B.Cu", ("Q41", "5"), ("C1", "1"), 2.6), ("DC+", "In2.Cu", (12.5, 27.85), ("J2", "2"), 1.4),
         ("5V", "In2.Cu", (32.41, 8.9), (17.11, 40.36), 0.5)]


def pos(p):
    if isinstance(p[0], str):
        return next(x for x in b.FindFootprintByReference(p[0]).Pads() if x.GetNumber() == p[1]).GetPosition()
    return pcbnew.VECTOR2I(FromMM(100 + p[0]), FromMM(100 - p[1]))


def reach(p):
    """The disc has arrived at the outside of the pad and its thermal gap (0.25 mm + 0.1); the spokes are counted at the end"""
    if not isinstance(p[0], str):
        return 1.2
    z = next(x for x in b.FindFootprintByReference(p[0]).Pads() if x.GetNumber() == p[1]).GetBoundingBox()
    return max(1.2, ToMM(max(z.GetWidth(), z.GetHeight())) / 2 + 0.35)


bad = 0
for n, lay, p, q, amp in PATHS:
    i = b.GetLayerID(lay)
    s = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if z.GetNetname().split("/")[-1] == n and z.IsOnLayer(i):
            s.Append(z.GetFilledPolysList(i))
    for t in [t for t in b.GetTracks()] + [x for f in b.GetFootprints() for x in f.Pads()]:
        ring = isinstance(t, pcbnew.PAD) and t.GetDrillSizeX() and lay.startswith("In")                # inside its thermal gap: would be an island
        if t.GetNetname().split("/")[-1] == n and t.IsOnLayer(i) and not ring:
            t.TransformShapeToPolygon(s, i, 0, FromMM(0.01), pcbnew.ERROR_INSIDE)
    for t in b.GetTracks():                                                # filled vias carry current, thermal gaps do not
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname().split("/")[-1] == n:
            t.TransformShapeToPolygon(s, i, 0, FromMM(0.01), pcbnew.ERROR_INSIDE)
    s.Simplify()
    lo, hi = 0.0, 8.0
    while hi - lo > 0.02:
        w = (lo + hi) / 2
        t = pcbnew.SHAPE_POLY_SET(s)
        t.Deflate(FromMM(w / 2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, FromMM(0.01))
        near = [min(range(t.OutlineCount()), key=lambda k: t.Outline(k).Distance(c, False), default=None) for c in (pos(p), pos(q))]
        ok = near[0] is not None and near[0] == near[1] and all(t.Outline(near[0]).Distance(c, False) < FromMM(w / 2 + reach(e)) for c, e in ((pos(p), p), (pos(q), q)))
        lo, hi = (w, hi) if ok else (lo, w)
    k, th = (0.048, 0.035) if lay in ("F.Cu", "B.Cu") else (0.024, 0.017)
    dT = (amp / (k * (max(lo, .01) * th * 1550.0) ** 0.725)) ** (1 / 0.44)
    bad += dT > 20
    print(f"{n:5s} {lay:7s} {str(p):14s} -> {str(q):14s} narrowest {lo:4.2f} mm, {amp} A: {dT:5.1f} K{'   TOO NARROW' if dT > 20 else ''}")
for ref, num, lays, amp in (("J1", "2", ("In2.Cu", "In3.Cu"), 2.6), ("J1", "1", ("In2.Cu", "In3.Cu"), 2.6)):       # copper across a ring in the middle of the thermal gap
    pad = next(x for x in b.FindFootprintByReference(ref).Pads() if x.GetNumber() == num)
    c, r, total = pad.GetPosition(), pad.GetBoundingBox().GetWidth() / 2 + FromMM(0.12), 0
    for lay in lays:
        i = b.GetLayerID(lay)
        fill = [z.GetFilledPolysList(i) for z in b.Zones() if z.GetNetname() == pad.GetNetname() and z.IsOnLayer(i)]
        hit = sum(any(f.Contains(pcbnew.VECTOR2I(int(c.x + r * math.cos(a * math.pi / 360)), int(c.y + r * math.sin(a * math.pi / 360)))) for f in fill) for a in range(720))
        total += hit / 720 * 2 * math.pi * ToMM(r)
    dT = (amp / 2 / (0.024 * (max(total, .01) * 0.017 * 1550.0) ** 0.725)) ** (1 / 0.44)                       # two pins share the current
    bad += dT > 20
    print(f"{ref}.{num} thermal spokes on {len(lays)} layers together {total:4.2f} mm, {amp / 2} A: {dT:5.1f} K{'   TOO NARROW' if dT > 20 else ''}")
raise SystemExit(bool(bad))
