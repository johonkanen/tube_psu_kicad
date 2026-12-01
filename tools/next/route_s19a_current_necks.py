#!/usr/bin/env python3
"""Stage 19a (one-shot, not re-runnable; run with tools/p2k/bin/kipy): current necks found by the current-capacity sweep
of 2026-12-01 (owner approval the same day).

    tools/p2k/bin/kipy tools/next/route_s19a_current_necks.py [--dry-run OUT.kicad_pcb]

1. Q8.3 (DAB secondary low-side source, ISO_GND, ~1.6 A rms): the In1 / In4 ISO_GND planes stop at y -45.4 (arc of the
   5.6 mm PRI-SEC plane pull-back round the barrier corner (66.75, -39.8)), 2.45 mm short of the pad; its only link was a
   0.3 mm In2 track (9.1 mm) and one 0.6 / 0.3 via (0.25x the current rule). New zones S19A_In1 / S19A_In4 Q8.3 tongue
   (ISO_GND, x 64.5 .. 67.2, y -46.0 .. -42.6, overlapping the pad ring by 0.35 mm, solid pad connection, settings of
   the plane). Its edge at y -42.6 keeps the inner-layer PRI-SEC spacing of 11.1 mm in plan view (check_domains: a first
   try to y -41.6 came to 10.54 mm from the B.Cu GND pour and 10.70 mm from a +3V3 track).
2. HT_GND at the Q1 / Q2 sources (heater SR, 11.8 A rms per drain at 15 A out; F.Cu column 0.70 - 0.87x): seven vias
   0.6 / 0.3 into the In1 / In4 HT_GND planes (which reach C31.2 / C32.2 and the HT_GND terminal). Q1: (-47.4, -73.0),
   (-50.2, -73.7), (-51.2, -74.8), (-47.5, -75.2); Q2: (-55.07, -80.0), (-54.4, -79.3), (-52.2, -79.4). They cut small
   holes in the 6V3 pours on In3 / B.Cu (B.Cu 8.7 mm wide there, In3 24.7 mm in parallel).
3. R83.2 (DAB primary shunt return, GND): one more via 0.6 / 0.3 at (16.5, -64.9) in the GND strip (4 instead of 3);
   the strip cannot take more (In1 plane edge y -65.2, In2 DHB_CURRENT return under x 15.75).
Record: kicad_next/routing/moves_s19a.json.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s14_common  # noqa: E402

TONGUE = [(64.5, -46.0), (67.2, -46.0), (67.2, -42.6), (64.5, -42.6)]   # north edge: >= 11.1 mm in plan to primary copper
HT_VIAS = [(-47.4, -73.0), (-50.2, -73.7), (-51.2, -74.8), (-47.5, -75.2),
           (-55.07, -80.0), (-54.4, -79.3), (-52.2, -79.4)]
GND_VIAS = [(16.5, -64.9)]


def edit(b, ed):
    P = ed.P
    for layer in ("In1.GND", "In4.GND"):
        lname = "In1" if layer.startswith("In1") else "In4"
        src = ed.zone(f"S2_{lname}_ISO_GND_1")
        z = P.ZONE(b)
        z.SetLayer(b.GetLayerID(layer))
        n = b.FindNet("ISO_GND")
        if n is None:
            ed.fail("net ISO_GND missing")
        z.SetNet(n)
        name = f"S19A_{lname}_Q8S_tongue"
        z.SetZoneName(name)
        z.SetAssignedPriority(src.GetAssignedPriority() + 1)
        z.SetLocalClearance(src.GetLocalClearance())
        z.SetMinThickness(src.GetMinThickness())
        z.SetPadConnection(P.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(src.GetIslandRemovalMode())
        o = z.Outline()
        o.NewOutline()
        for x, y in TONGUE:
            o.Append(ed.MM(x), ed.MM(y))
        b.Add(z)
        ed.rec.append(dict(op="add_zone", zone=name, net="ISO_GND", layer=layer, outline=TONGUE,
                           why="Q8.3 source to the ISO_GND plane (was a 0.3 mm In2 track)"))
    for at in HT_VIAS:
        ed.add_via("HT_GND", at, 0.6, 0.3)
    for at in GND_VIAS:
        ed.add_via("GND", at, 0.6, 0.3)


if __name__ == "__main__":
    sys.exit(s14_common.main("s19a", __file__, edit, sys.argv[1:]))
