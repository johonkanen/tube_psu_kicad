#!/usr/bin/env python3
"""Isolation distances of the 5.3 board: tools/next/check_domains.py with the bracket hole H9, and once more with 13.0 mm for the net 420V.

With the totem-pole PFC primary GND lies 400 V below the earthed neutral for a whole half cycle: 420V to GND is 820 Vpk, 651 Vrms, which needs
13.0 mm (reinforced, PD2, MG III) instead of the 11.1 mm of 5.2. The other secondary nets are lower and keep 11.1 mm."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD, WORK = os.path.join(ROOT, "kicad_5_3", "tube_psu_5_3.kicad_pcb"), os.path.join(ROOT, "build", "rev53")
SRC = open(os.path.join(ROOT, "tools", "next", "check_domains.py"), encoding="utf-8").read()


def run(name, *more):
    s = SRC
    for a, b in (("ROOT = os.path.dirname(os.path.dirname(HERE))", f"ROOT = {ROOT!r}"), ('r"^H[1-8]$"', 'r"^H[1-9]$"'),
                 ('ALLOW = [', 'ALLOW = [(r"^hole H9$", r".", r".", .5, "H9: south bracket of the floating plate, taps of the mains divider on In2; " + _NYLON),\n         '), *more):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    p = os.path.join(WORK, name + ".py")
    open(p, "w", encoding="utf-8").write(s)
    return subprocess.run([sys.executable, "-B", p, BOARD, "--all"], capture_output=True, text=True)


with ThreadPoolExecutor(2) as ex:
    a, b = ex.submit(run, "domains"), ex.submit(run, "domains_420V", ('("PRI", "SEC"): (4.0, 11.1, 11.1)', '("PRI", "SEC"): (4.0, 13.0, 13.0)'))
    a, b = a.result(), b.result()
print(a.stdout.strip().split("\n")[-1])
high = [x.strip() for x in b.stdout.split("\n") if "[420V]" in x]
ran = "pairs of two domains" in b.stdout
print(f"420V to the primary side at 13.0 mm: {len(high)} pairs below" if ran else "second run failed:\n" + b.stderr[-800:])
print("\n".join(high))
if a.returncode:
    print(a.stdout[-2500:], a.stderr[-500:])
sys.exit(bool(a.returncode or high or not ran))
