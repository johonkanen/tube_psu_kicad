"""Short form of a kicad-cli DRC report: counts, every error, open connections by net."""
import collections
import json
import re
import sys

d = json.load(open(sys.argv[1]))
for k in ("violations", "schematic_parity"):
    print(k, dict(collections.Counter(v["type"] for v in d.get(k, []))))
for v in d["violations"] + d["schematic_parity"]:
    if "silk" not in v["type"]:
        print(" ", v["type"], re.sub(r".*(rule|constraints?) ", "", v["description"])[:75], "|", " / ".join(f'{i["description"][:52]} @{i["pos"]["x"] - 100:.2f},{100 - i["pos"]["y"]:.2f}' for i in v["items"]))
c = collections.Counter(re.search(r"\[(.*?)\]", v["items"][0]["description"]).group(1).split("/")[-1] for v in d["unconnected_items"])
print("open connections:", sum(c.values()), dict(c.most_common()))
