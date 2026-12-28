"""Filled copper of the cell nets on B.Cu and In4 as polygons (u, v) for simulation/pfc_fc/loop_inductance.py: kipy export_copper.py OUT.json"""
import json
import os
import sys

import pcbnew

b = pcbnew.LoadBoard(os.environ.get("PFC_BOARD", "kicad_pfc/pfc_plugin.kicad_pcb"))
out = []
for lay in ("B.Cu", "In4.Cu"):
    i = b.GetLayerID(lay)
    for n in ("DC+", "GND", "C1P", "C1N", "C2P", "C2N", "SW"):
        s = pcbnew.SHAPE_POLY_SET()
        for z in b.Zones():
            if z.GetNetname().split("/")[-1] == n and z.IsOnLayer(i):
                s.Append(z.GetFilledPolysList(i))
        for t in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]:
            if t.GetNetname().split("/")[-1] == n and t.IsOnLayer(i):
                t.TransformShapeToPolygon(s, i, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
        s.Simplify()
        for k in range(s.OutlineCount()):
            rings = [s.Outline(k)] + [s.Hole(k, h) for h in range(s.HoleCount(k))]
            out.append(dict(layer=lay, net=n, rings=[[(pcbnew.ToMM(r.CPoint(j).x) - 100, 100 - pcbnew.ToMM(r.CPoint(j).y)) for j in range(r.PointCount())] for r in rings]))
json.dump(out, open(sys.argv[1], "w"))
