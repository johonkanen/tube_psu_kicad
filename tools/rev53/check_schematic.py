#!/usr/bin/env python3
"""Checks of the 5.3 schematic: ERC, difference to 5.2 pin by pin, J15 against J5 of the PFC board, J2 against the plan."""
import collections
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import ADDED, CHANGED, REFIT, REMOVED, ROOT  # noqa: E402

CLI = os.path.join(ROOT, "tools", "p2k", "bin", "kicad-cli")
J2 = {27: "PFC_PWM1H", 30: "PFC_PWM1L", 29: "PFC_PWM2L", 32: "PFC_PWM2H", 31: "PFC_PWM3H", 34: "PFC_PWM3L",
      19: "PFC_GATE_EN", 22: "PFC_LF_H", 33: "PFC_LF_L", 23: "PFC_OK", 40: "PFC_IL_MEAS", 42: "PFC_VCF1_MEAS", 44: "PFC_VCF2_MEAS", 20: "BOARD_ID"}
RENAMED = {"PFC_PWM1": "PFC_LF_H", "PFC_PWM2": "PFC_LF_L", "AC1": "AC2", "AC2": "AC1"}      # AC1 / AC2: names exchanged, copper kept
errors = []


def netlist(sch):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([CLI, "sch", "export", "netlist", "-o", t + "/n", os.path.join(ROOT, sch)], check=True, capture_output=True)
        s = open(t + "/n").read()
    pins, comp = {}, {}
    for m in re.finditer(r'\(net\s*\(code "[^"]*"\)\s*\(name "([^"]*)"\)(.*?)(?=\(net\s*\(code|\Z)', s, re.S):
        for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', m[2]):
            pins[(r, p)] = m[1]
    for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*(?:\(footprint "([^"]*)"\))?', s):
        comp[m[1]] = (m[2], m[3])
    return pins, comp


def erc():
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([CLI, "sch", "erc", "--severity-all", "-o", t + "/e", os.path.join(ROOT, "kicad_5_3/tube_psu_5_3.kicad_sch")], capture_output=True)
        return open(t + "/e").read()


with ThreadPoolExecutor(4) as ex:
    a, b, c, e = ex.submit(netlist, "kicad_next/tube_psu_5_2.kicad_sch"), ex.submit(netlist, "kicad_5_3/tube_psu_5_3.kicad_sch"), ex.submit(netlist, "kicad_pfc/pfc_plugin.kicad_sch"), ex.submit(erc)
(old, ocomp), (new, ncomp), (pfc, _), rep = a.result(), b.result(), c.result(), e.result()
KNOWN = [r"\[isolated_pin_label\].*'(L16|N14|N16|K16)'", r"\[ground_pin_not_ground\].*DRV[356] Pin 14"]      # as on 5.2: spare J2 pins, floating driver grounds
for m in re.finditer(r"^\[.*?(?=^\[|^\*{5}|\Z|^ \*\*)", rep, re.S | re.M):
    if not any(re.search(k, m[0], re.S) for k in KNOWN):
        errors.append("ERC: " + " ".join(m[0].split()))
if set(ocomp) - set(ncomp) != set(REMOVED) or set(ncomp) - set(ocomp) != set(ADDED):
    errors.append(f"parts: gone {sorted(set(ocomp) - set(ncomp))}, new {sorted(set(ncomp) - set(ocomp))}")
errors += [f"{r}: {ocomp[r]} is now {ncomp[r]}" for r in ocomp if r in ncomp and (CHANGED[r][0] if r in CHANGED else ocomp[r][0], REFIT.get(r, ocomp[r][1])) != ncomp[r]]
# every kept pin must see the same kept pins as before
side = lambda pins, keep: {k: frozenset(q for q in g if q[0] in keep and q != k and q not in {("J2", str(n)) for n in J2}) for g in groups(pins).values() for k in g if k[0] in keep}


def groups(pins):
    g = collections.defaultdict(set)
    for k, n in pins.items():
        g[n].add(k)
    return g


keep = set(ocomp) & set(ncomp) - {"DB1"}                                          # AC pins of the bridge exchanged, checked here
for n, net in (("1", "AC2"), ("2", "DC+"), ("3", "AC1"), ("4", "GND")):
    if new[("DB1", n)] != net:
        errors.append(f"DB1-{n} is {new[('DB1', n)]}, not {net}")
so, sn = side(old, keep), side(new, keep)
moved = sorted({k for k in so if so[k] != sn.get(k)} - {("J2", str(n)) for n in J2})
ground = {k for k in moved if old[k] == new[k]}                                   # only the partner J2-40 left GND
errors += [f"{'.'.join(k)}: {old[k]} -> {new.get(k)}" for k in moved if k not in ground]
errors += [f"{'.'.join(k)}: net {old[k]} -> {new[k]}" for k in so if k not in moved and k[0] != "J2" and RENAMED.get(old[k], old[k]) != new[k]
           and not old[k].startswith(("Net-(", "unconnected"))]
for n, net in J2.items():
    if new[("J2", str(n))] != net:
        errors.append(f"J2-{n}: {new[('J2', str(n))]}, planned {net}")
for n in range(1, 25):
    p, q = pfc[("J5", str(n))], new[("J15", str(n))]
    if p.split("/")[-1].replace("PFC_", "") != q.replace("PFC_", ""):
        errors.append(f"J15-{n} is {q}, J5-{n} of the PFC board is {p}")
for m, s in (("J1", "J11"), ("J2", "J12"), ("J3", "J13"), ("J4", "J14")):
    for n in "12":
        if pfc[(m, n)].split("/")[-1] != new[(s, n)]:
            errors.append(f"{s}-{n} is {new[(s, n)]}, {m}-{n} of the PFC board is {pfc[(m, n)]}")
alone = [n for n, g in groups(new).items() if len(g) == 1 and not n.startswith("unconnected")]
print(f"{len(ncomp)} parts ({len(ocomp)} on 5.2), {len(groups(new))} nets; nets with one pin: {', '.join(sorted(alone))}")
print("\n".join(errors) if errors else f"schematic checks passed: ERC clean, 5.2 parts unchanged except {len(CHANGED)} values, J15 = J5 of the PFC board, J2 as planned")
sys.exit(bool(errors))
