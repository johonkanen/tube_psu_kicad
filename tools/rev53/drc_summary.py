#!/usr/bin/env python3
"""Short list of a DRC report of kicad_5_3.   drc_summary.py DRC.json [--strict]

--strict: exit status 1 for anything beside silkscreen, courtyards and the two items 5.2 has too (pins beside the film capacitor C86)."""
import collections
import json
import sys

SKIP = ("silk", "text_", "nonmirrored", "courtyards_overlap", "lib_footprint")
d = json.load(open(sys.argv[1]))
n = collections.Counter(v["type"] for v in d["violations"])
print("all:", dict(n), "unconnected", len(d["unconnected_items"]), "parity", len(d["schematic_parity"]))
shown, bad = collections.Counter(), 0
for k in ("violations", "unconnected_items", "schematic_parity"):
    for v in d[k]:
        shown[v["type"]] += 1
        known = v["type"].startswith(SKIP) or v["type"] == "pth_inside_courtyard" and any("C86" in i["description"] for i in v["items"])
        bad += not known
        if known:
            continue
        if not v["type"].startswith(SKIP) and shown[v["type"]] <= 25:
            print(f"{v['type']}: {v['description'][:150]} | " + " | ".join(f"{i['description'][:75]} ({i['pos']['x']:.2f}, {i['pos']['y']:.2f})" for i in v["items"]))
print(f"{bad} items to look at")
sys.exit("--strict" in sys.argv and bad > 0)
