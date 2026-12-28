#!/usr/bin/env python3
"""Logic over or under high voltage with only one thin ply (0.1 mm) between: KiCad's DRC does not look between layers.

    tools/p2k/bin/kipy tools/pfc/layers.py

Fails if copper of a low-voltage net comes closer than 0.3 mm in plan view to copper that needs 1 mm or more to it (place_check.need).
Not reported: GND planes under the cells (wanted) and gate circuits over the island of their own source."""
import collections
import os

import place_check as pc
import pcbnew
from pcbnew import FromMM, ToMM

GAP = 0.3
b = pcbnew.LoadBoard(os.environ.get("PFC_BOARD", "kicad_pfc/pfc_plugin.kicad_pcb"))
nets = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        nets[p.GetNetname()].append((f.GetReference(), p.GetNumber()))
mod = type("Mod", (), {"NETS": nets})
grp = {n: pc.group(n, mod) for n in nets}
high = {n for n, g in grp.items() if g and pc.need("sig", g) >= 1.0}
low = {n for n, g in grp.items() if g == "sig"}
zones, items = list(b.Zones()), list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]
short = lambda n: n.split("/")[-1]  # noqa: E731


def copper(layer):
    i, d = b.GetLayerID(layer), collections.defaultdict(pcbnew.SHAPE_POLY_SET)
    for z in zones:
        if z.IsOnLayer(i):
            d[z.GetNetname()].Append(z.GetFilledPolysList(i))
    for t in items:
        if t.IsOnLayer(i) and not (isinstance(t, pcbnew.PAD) and t.GetDrillSizeX()) and t.Type() != pcbnew.PCB_VIA_T:      # drilled copper is on every layer: DRC sees it
            t.TransformShapeToPolygon(d[t.GetNetname()], i, 0, FromMM(.01), pcbnew.ERROR_OUTSIDE)
    for s in d.values():
        s.Simplify()
    return d


bad = 0
for pair in (("F.Cu", "In1.Cu"), ("In2.Cu", "In3.Cu"), ("In4.Cu", "B.Cu")):
    c = [copper(x) for x in pair]
    for k in (0, 1):
        for h in sorted(high & set(c[k])):
            wide = pcbnew.SHAPE_POLY_SET(c[k][h])
            wide.Inflate(FromMM(GAP), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, FromMM(.005))
            for n in sorted(low & set(c[1 - k])):
                s = pcbnew.SHAPE_POLY_SET(wide)
                s.BooleanIntersection(c[1 - k][n])
                if s.Area() > 1e12 * 1e-3:
                    q = s.BBox()
                    over = pcbnew.SHAPE_POLY_SET(c[k][h])
                    over.BooleanIntersection(c[1 - k][n])
                    bad += 1
                    print(f"{short(h)} on {pair[k]} and {short(n)} on {pair[1 - k]}: {over.Area() / 1e12:.2f} mm2 on top of each other, near u {ToMM(q.Centre().x) - 100:.1f}, v {100 - ToMM(q.Centre().y):.1f}")
print(f"between layers: {bad} places with logic less than {GAP} mm beside, over or under high voltage")
raise SystemExit(bool(bad))
