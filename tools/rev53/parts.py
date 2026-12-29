"""Parts of the revision after 5.2 (project tube_psu_5_3): the 5.2 tables lib/*_next.csv minus REMOVED plus ADDED."""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(ROOT, "lib")
PROJECT, SYMLIB, OUT = "tube_psu_5_3", "tube_psu_53", os.path.join(ROOT, "kicad_5_3")

# the old PFC: chokes, switches, SiC diodes, shunts, gate drivers with their parts, both shunt amplifiers
REMOVED = ("L1 L2 Q5 Q6 SICD1 SICD2 R93 R21 DRV1 DRV2 R1 R14 R19 R20 R43 R7 C80 "
           "U4 C106 C107 C112 C113 C77 C87 C88 R100 R33 R60 R61 R62 R94 R95 R96 R97 R98").split()

SOCKET2, SOCKET24 = "tube_psu_53:PinSocket_1x02_P2.54mm_H5.7", "tube_psu_53:PinSocket_2x12_P1.27mm_PFC"
# refdes: (value, footprint, LCSC, MPN, status, note)
ADDED = {
    **{r: ("1x2 SOCKET 2.54mm", SOCKET2, "C46061761", "HX PM2.54-1x2P ZC H5.7", "exact", "THT, by hand; PFC board " + n)
       for r, n in (("J11", "J1, AC2"), ("J12", "J2, DC+"), ("J13", "J3, GND"), ("J14", "J4, AC1"))},
    "J15": ("2x12 SOCKET 1.27mm", SOCKET24, "C2881755", "X1321FV-2x12-C43D24", "exact",
            "THT, by hand; PFC board J5. Pin numbers are those of the PFC board, mirrored against the socket drawing"),
    "R164": ("4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "exact", "PFC_OK reads as a fault when no PFC board is fitted"),
    **{r: ("1M", "Resistor_SMD:R_0603_1608Metric", "C22935", "0603WAF1004T5E", "exact", f"no floating ADC input without the PFC board ({n}); 0.1 % of error with 1k in front")
       for r, n in (("R165", "IL"), ("R166", "VCF1"), ("R167", "VCF2"))},
    "R168": ("1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "0603WAF1001T5E", "exact", "BOARD_ID low = 5.3; the pin is open on 5.2"),
}
# kept parts with another value: refdes: (value, LCSC, MPN, note); footprint as on 5.2 unless in REFIT
_1M = ("1M 0.1%", "C706228", "RT0805BRD071ML", "150 V, 25 ppm; at most 140 V each")
_12K = ("12k 0.1%", "C326735", "RT0603BRD0712KL", "75 V, 25 ppm")
CHANGED = {**{r: _1M for r in "R47 R48 R79 R50 R51 R52".split()}, "R49": _12K, "R80": _12K,       # VAC_MEAS: both mains lines rise to 400 V above GND
           "R27": ("100R", "", "TWW10J100E", "Ohmite 10 W radial, by hand. Never below 100 ohm: the 100k balancing resistors of the PFC board need the slow charging of the bus"),
           "C79": ("4.7u", "C354262", "CC0805KKX7R8BB475", "X7R 125 C: beside the PFC board under the 105 C plate")}
REFIT = {"C79": "Capacitor_SMD:C_0805_2012Metric"}                                               # kept parts with another footprint


def rows(name):
    with open(os.path.join(LIB, name), newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(l for l in f if not l.startswith("# ") and not l.startswith("# refdes")) if r["refdes"] not in REMOVED]


def values():
    return {**{r["refdes"]: r["value"] for r in rows("part_map_next.csv")}, **{k: v[0] for k, v in {**ADDED, **CHANGED}.items()}}


def footprints():
    return {**{r["refdes"]: r["footprint"] for r in rows("footprint_map_next.csv")}, **{k: v[1] for k, v in ADDED.items()}, **REFIT}


def lcsc():
    return {**{r["refdes"]: r["lcsc"] for r in rows("jlc_parts_next.csv")}, **{k: v[2] for k, v in ADDED.items()}, **{k: v[1] for k, v in CHANGED.items()}}


def status():
    return {**{r["refdes"]: r["status"] for r in rows("jlc_parts_next.csv")}, **{k: v[4] for k, v in ADDED.items()}}
