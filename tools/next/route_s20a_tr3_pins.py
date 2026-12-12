#!/usr/bin/env python3
"""Stage 20a (one-shot, not re-runnable; run with tools/p2k/bin/kipy): TR3 winding ends on the middle bobbin pins
(owner 2026-12-12: more distance between the core ends and the winding ends).

    tools/p2k/bin/kipy tools/next/route_s20a_tr3_pins.py [--dry-run OUT.kicad_pcb]

TR3 (EC42/15, origin (49.5, -69.3), pin rows x 29.5 / 69.5, pitch 5 mm): one pin per winding end
    primary    4 (29.5, -71.8) start  DHB_CAP             6 (29.5, -61.8) finish DHB_HI_SOURCE
    secondary 11 (69.5, -61.8) start  TRANS_SEC          13 (69.5, -71.8) finish DHB_HI_SOURCE_SEC
    mechanical 1 (29.5, -86.8) and 16 (69.5, -86.8): soldered, no winding, no net
was 4+5 / 7+8 primary and 9+10 / 11+12 secondary. Drill 1.2 -> 1.3 mm (bobbin pins 1.0 mm in diameter), pad 2.4 mm.

1. The board footprint is replaced by the regenerated library footprint (same position, fields kept), pad nets from
   the netlist (as tools/next/update_board_parts.py does; here inside the stage frame, on the board copy).
2. Primary finish: zone S3A_DHB_HI_SOURCE_F gets a tab x 27.9 .. 31.0 north to y -63.2 over pad 6 (was to y -58.0,
   pads 7 / 8). The copper at the former pads 7 / 8 stays (part of the plane to the bridge). 2.1 mm to the DHB_CAP
   zone (y -65.3), which is unchanged: pad 4 stays its pad.
3. Secondary start: zone S3A_TRANS_SEC_F gets a tab x 68.3 .. 70.8 north to y -63.2 over pad 11 (was to y -58.0,
   pads 9 / 10).
4. Secondary finish: F.Cu 1.6 mm from the bridge ended on pad 11 at (69.5, -61.8) with a link to pad 12; the last
   leg (61.15, -61.8) - (69.5, -61.8) and the link (69.5, -61.8) - (69.5, -66.8) are removed, new leg
   (61.15, -61.8) - (61.15, -63.7) - 45 deg - (69.25, -71.8) - (69.5, -71.8) to pad 13. The straight continuation
   of the existing diagonal would run over the ISO_GND via (65.6, -64.75); 1.7 mm further north-west the track
   keeps 1.30 mm from that via and 1.9 mm from the 15V_ISO_SEC via (66.6, -64.9) (rule "HV functional, outer
   layers" 1.2 mm).
5. DHB_CURRENT via (26.85, -62.3) -> (26.70, -62.3) with its F.Cu track end and a 0.15 mm B.Cu link to the old
   place: it was 1.197 mm from the ring of the new pad 6 (same 1.2 mm rule), now 1.34 mm.
Record: kicad_next/routing/moves_s20a.json.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s14_common  # noqa: E402

REF = "TR3"
EXPECT = {"1": "unconnected-(TR3-MECH-Pad1)", "4": "/07 DHB/DHB_CAP", "6": "DHB_HI_SOURCE",
          "11": "/07 DHB/TRANS_SEC", "13": "DHB_HI_SOURCE_SEC", "16": "unconnected-(TR3-MECH-Pad16)"}
HI_SOURCE = [[[(10.65, -61.75), (15.45, -61.75), (15.45, -57.6), (27.9, -57.6), (27.9, -63.2), (31.0, -63.2),
               (31.0, -50.6), (27.9, -50.6), (27.9, -52.0), (15.45, -52.0), (15.45, -51.65), (10.65, -51.65)]]]
TRANS_SEC = [[[(68.3, -63.2), (70.8, -63.2), (70.8, -58.0), (72.0, -58.0), (73.4, -56.95), (78.8, -56.95),
               (78.8, -52.25), (73.4, -52.25), (72.0, -50.6), (68.3, -50.6)]]]
SEC = "DHB_HI_SOURCE_SEC"


def replace_footprint(b, ed):
    import reuse_51_board as R
    P = ed.P
    comps, pins, _ = R.netlist()
    fp = ed.footprint(REF)
    c = comps[REF]
    if fp.GetFPIDAsString() != c["fpid"]:
        ed.fail(f"{REF}: footprint id {fp.GetFPIDAsString()} != schematic {c['fpid']}")
    if pins[REF] != EXPECT:
        ed.fail(f"{REF}: netlist pins {pins[REF]} are not the stage-20a pins")
    new = R.load_fp(c["fpid"])
    b.Add(new)
    pos = fp.GetPosition()
    new.SetPosition(pos)
    new.SetOrientation(fp.GetOrientation())
    old_pads = {p.GetNumber(): (p.GetNetname(), ed.pt(p.GetPosition())) for p in fp.Pads()}
    new.SetReference(REF)
    for src, dst in ((fp.Reference(), new.Reference()), (fp.Value(), new.Value())):
        dst.SetPosition(src.GetPosition())
        dst.SetTextAngle(src.GetTextAngle())
        dst.SetVisible(src.IsVisible())
        dst.SetLayer(src.GetLayer())
    new.SetLocked(fp.IsLocked())
    new.SetValue(c["value"])
    new.SetPath(P.KIID_PATH(c["path"]))
    if hasattr(new, "SetSheetname"):
        new.SetSheetname(fp.GetSheetname())
        new.SetSheetfile(fp.GetSheetfile())
    for f in fp.GetFields():
        name = f.GetName()
        if name not in ("Reference", "Value", "Footprint"):
            new.SetField(name, f.GetText())
            if not f.IsVisible():
                new.GetField(name).SetVisible(False)
    new.SetField("Description", c["descr"])
    new.GetField("Description").SetVisible(False)
    b.Delete(fp)
    for p in new.Pads():
        n = pins[REF][p.GetNumber()]
        ni = b.FindNet(n)
        if ni is None:
            if not n.startswith("unconnected-"):
                ed.fail(f"{REF}.{p.GetNumber()}: net {n} not on the board")
            ni = P.NETINFO_ITEM(b, n)
            b.Add(ni)
        p.SetNet(ni)
    new_pads = {p.GetNumber(): (p.GetNetname(), ed.pt(p.GetPosition())) for p in new.Pads()}
    ed.rec.append(dict(op="replace_footprint", ref=REF, fpid=c["fpid"], old_pads=old_pads, new_pads=new_pads,
                       drill=ed.mm(next(iter(new.Pads())).GetDrillSizeX())))


def edit(b, ed):
    replace_footprint(b, ed)
    ed.set_outline(ed.zone("S3A_DHB_HI_SOURCE_F", "DHB_HI_SOURCE", "F.Cu"), HI_SOURCE,
                   why="tab north over TR3 pad 6 (primary finish), was pads 7 / 8")
    ed.set_outline(ed.zone("S3A_TRANS_SEC_F", "/07 DHB/TRANS_SEC", "F.Cu"), TRANS_SEC,
                   why="tab north over TR3 pad 11 (secondary start), was pads 9 / 10")
    ed.delete_track(SEC, "F.Cu", (61.15, -61.8), (69.5, -61.8), 1.6)
    ed.delete_track(SEC, "F.Cu", (69.5, -61.8), (69.5, -66.8), 1.6)
    ed.add_path(SEC, "F.Cu", [(61.15, -61.8), (61.15, -63.7), (69.25, -71.8), (69.5, -71.8)], 1.6)
    ed.move_via("DHB_CURRENT", (26.85, -62.3), (26.7, -62.3))
    ed.delete_track("DHB_CURRENT", "F.Cu", (26.85, -62.3), (25.2, -61.3), 0.4)
    ed.add_track("DHB_CURRENT", "F.Cu", (26.7, -62.3), (25.2, -61.3), 0.4)
    ed.add_track("DHB_CURRENT", "B.Cu", (26.7, -62.3), (26.85, -62.3), 0.4)


if __name__ == "__main__":
    sys.exit(s14_common.main("s20a", __file__, edit, sys.argv[1:]))
