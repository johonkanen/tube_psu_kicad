#!/usr/bin/env python3
"""Checks of kicad_5_3/tube_psu_5_3.kicad_pcb beside the DRC (python3; reads the boards through kipy, writes nothing).

  1. sockets under the header pins of the PFC board (kicad_pfc/pfc_plugin.kicad_pcb), pin by pin and net by net
  2. parts of 5.2 at their place, except the ones listed in MOVED
  3. courtyards of moved and new parts free; the height left under the PFC inductor
  4. isolation distances (tools/next/check_domains.py)
  5. copper outside the work area as on 5.2"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import ADDED, REMOVED, ROOT  # noqa: E402

KIPY = os.path.join(ROOT, "tools", "p2k", "bin", "kipy")
NEW, OLD, PFC = (os.path.join(ROOT, p) for p in ("kicad_5_3/tube_psu_5_3.kicad_pcb", "kicad_next/tube_psu_5_2.kicad_pcb", "kicad_pfc/pfc_plugin.kicad_pcb"))
MOVED = {"C117", "C64", "C66", "DB1", "R47", "R50", "R71", "R69", "C79"}
AREA = (-33, -58, 38, 20)                                    # x0 y0 x1 y1: everything outside is 5.2
HEADER = {"J1": ("J11", -.15, -.15), "J2": ("J12", -.15, -.15), "J3": ("J13", -.15, -.15), "J4": ("J14", -.15, -.15), "J5": ("J15", .035, -1.235)}     # x of odd / even pins
bad = []


def dump(board, out):
    subprocess.run([KIPY, os.path.join(ROOT, "tools", "next", "jlc_fab.py"), "--dump", board, out], capture_output=True)
    return json.load(open(out))


with tempfile.TemporaryDirectory() as t, ThreadPoolExecutor(4) as ex:
    a, b, c = (ex.submit(dump, p, f"{t}/{i}.json") for i, p in enumerate((NEW, OLD, PFC)))
    d = ex.submit(subprocess.run, [sys.executable, os.path.join(ROOT, "tools", "next", "check_domains.py"), NEW], capture_output=True, text=True)
    new, old, pfc, dom = a.result(), b.result(), c.result(), d.result()

pins = {(p["ref"], p["num"]): p for p in new["pads"]}
n, off = 0, 0
for p in pfc["pads"]:
    if p["ref"] in HEADER:
        s, odd, even = HEADER[p["ref"]]
        q, x, y = pins[(s, p["num"])], odd if int(p["num"]) % 2 else even, -37 + p["x"] - 100
        e = max(abs(q["x"] - x), abs(q["y"] - y))
        n, off = n + 1, max(off, e)
        if e > .02 or p["net"].split("/")[-1].replace("PFC_", "") != q["net"].replace("PFC_", ""):
            bad.append(f"{s}-{p['num']} ({q['x']:.2f}, {q['y']:.2f}) {q['net']}: header pin {p['ref']}-{p['num']} is at ({x:.2f}, {y:.2f}) {p['net']}")
print(f"sockets: {n} pins under the headers, largest offset {off:.3f} mm")

fn, fo = ({f["ref"]: f for f in g["fps"]} for g in (new, old))
for r in fo:
    if r in REMOVED or r in MOVED:
        continue
    if r not in fn or max(abs(fn[r]["x"] - fo[r]["x"]), abs(fn[r]["y"] - fo[r]["y"]), abs(fn[r]["rot"] - fo[r]["rot"])) > .001:
        bad.append(f"{r} is not where it is on 5.2")
print(f"parts: {len(fn)} ({len(fo)} on 5.2), {len(MOVED)} moved")

touch = lambda p, q: min(p[2], q[2]) - max(p[0], q[0]) > .06 and min(p[3], q[3]) - max(p[1], q[1]) > .06  # noqa: E731
for r in MOVED | set(ADDED):
    for f in fn.values():
        if f["ref"] != r and f["crt"] and f["bottom"] == fn[r]["bottom"] and touch(fn[r]["crt"], f["crt"]):
            bad.append(f"courtyards of {r} and {f['ref']} overlap")
under = [f["ref"] for f in fn.values() if f["crt"] and not f["bottom"] and touch(f["crt"], (-22.6, -.1, 1.1, 16.9))]
print("under the PFC inductor (17 mm free):", ", ".join(sorted(under)))

print("isolation:", (dom.stdout.strip().split("\n") or [""])[-1][:200])
if dom.returncode:
    bad.append("check_domains.py:\n" + dom.stdout[-1500:])


def outside(g):
    o = set()
    for t in g["tracks"]:
        p = t.get("pts")
        if p and not all(AREA[0] < p[i] < AREA[2] and AREA[1] < p[i + 1] < AREA[3] for i in (0, 2)):
            o.add((t["layer"], round(t["w"], 3), *sorted(((round(p[0], 3), round(p[1], 3)), (round(p[2], 3), round(p[3], 3))))))
    return o | {(round(v["x"], 3), round(v["y"], 3), v["d"]) for v in g["vias"] if not (AREA[0] < v["x"] < AREA[2] and AREA[1] < v["y"] < AREA[3])}


x, y = outside(new), outside(old)
print(f"copper outside the work area: {len(y)} pieces on 5.2, {len(y - x)} gone, {len(x - y)} new")
for k in sorted(map(str, (x ^ y)))[:12]:
    bad.append("changed outside the work area: " + k)
print("\n".join(bad) if bad else "board checks passed")
sys.exit(bool(bad))
