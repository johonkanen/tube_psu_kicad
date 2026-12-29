#!/usr/bin/env python3
"""Generate lib/pfc_plugin.kicad_sym, the symbols of the PFC plug-in board (method of tools/next/gen_symbols.py).

    python3 tools/pfc/gen_symbols.py [--check]

Pin numbers are from the data sheets: UCC33420 SLUSFK1E table 5-1, Si8271 table 1, ACS733 terminal list (ACS37035 is the same), EPC2019 land pattern
(1 gate, 3 5 drain, 2 4 6 source, 7 substrate = source), IPL60R065P7 (1 gate, 2 driver source, 3 4 source, 5 drain).
Ground pins of floating driver outputs are passive, so that ERC does not ask for GND there."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "p2k"))
from p2k import symgen  # noqa: E402
from p2k.symgen import *  # noqa: E402,F401,F403
from p2k.symgen import _pin  # noqa: E402
from p2k.sexpr import dump, parse  # noqa: E402

LIB = os.path.join(ROOT, "lib", "pfc_plugin.kicad_sym")
NC, BI, OC = "no_connect", "bidirectional", "open_collector"


def stack(sym, on, nums, etype=PAS):
    """More pins with the same name on the spot of pin `on` (KiCad joins pins that share a position)."""
    unit = next(s for s in find_all(sym, "symbol") if s[1].endswith("_1_1"))
    src = next(p for p in find_all(unit, "pin") if find(p, "number")[1] == str(on))
    at, length = find(src, "at"), find(src, "length")[1]
    for n in nums:
        unit.append(_pin(n, find(src, "name")[1], etype, at[1], at[2], at[3], length=length))
    return sym


def add_pin(sym, num, name, etype, x, y, rot, length):
    next(s for s in find_all(sym, "symbol") if s[1].endswith("_1_1")).append(_pin(num, name, etype, x, y, rot, length=length))
    return sym


def push_pull(sym):
    for p in walk(sym, "pin"):
        if str(p[1]) == OC:
            p[1] = Sym("output")
    return sym


def build():
    fet = lambda name, pins, desc: from_std("Device", "Q_NMOS", name, "Q", desc=desc, pins=pins)
    syms = [
        from_std("Device", "R", "R", "R", "R"),
        from_std("Device", "C", "C", "C", "C"),
        from_std("Device", "L", "L", "L", desc="Inductor; the mounting pins of the AGP2923 are pads without a number"),
        from_std("Device", "D", "D", "D", desc="Diode", pins={"1": "C", "2": "A"}),
        from_std("Device", "D_Zener", "D_TVS", "D", desc="Unidirectional suppressor, 1 = cathode", pins={"1": "1", "2": "2"}),
        from_std("Diode", "BAT54A", "BAT54A", "D", desc="Two Schottky diodes, common anode 3"),
        from_std("Connector", "TestPoint", "TESTPAD", "TP", desc="Test pad"),
        from_std("Connector_Generic", "Conn_01x02", "CONN_01X02", "J", desc="Power header, both pins one net"),
        stack(stack(fet("EPC2019", {"G": "1", "D": "3", "S": "2"}, "200 V GaN FET"), 3, [5]), 2, [4, 6, 7]),
        add_pin(stack(fet("IPL60R065P7", {"G": "1", "D": "5", "S": "3"}, "600 V CoolMOS P7, ThinPAK 8x8"), 3, [4]),
                2, "KS", PAS, -5.08, -2.54, 0, 3.81),
        from_std("Amplifier_Operational", "LM2904", "TLV9062", "U", desc="Dual rail-to-rail op amp, VSSOP-8"),
        push_pull(from_std("Comparator", "LM2903", "TLV3202", "U", desc="Dual push-pull comparator, VSSOP-8, standard dual pinout")),
        from_std("74xGxx", "74LVC1G10", "74LVC1G10", "U", desc="3-input NAND"),
        from_std("74xGxx", "74LVC2G00", "74LVC2G00", "U", desc="Two 2-input NAND"),
        from_std("74xGxx", "74LVC2G04", "74LVC2G04", "U", desc="Two inverters"),
        box("TPS73033", "U", [(1, "VIN", PI), (2, "GND", PI), (3, "EN", IN)], [(5, "VOUT", PO), (4, "NR", PAS), None],
            desc="3.3 V LDO SOT-23-5"),
        box("SI8271", "DRV", [(2, "VDDI", PI), (1, "VI", IN), (4, "EN", IN), (3, "GNDI", PI)],
            [(8, "VDD", PI), (7, "VO+", OUT), (6, "VO-", OUT), (5, "GND", PAS)], desc="Isolated single gate driver, 3 V UVLO, SOIC-8"),
        stack(stack(box("UCC33420", "PS", [(2, "VINP", PI), (1, "EN/FLT", BI), (3, "GNDP", PI)],
                        [(8, "VCC", PO), (7, "SEL", IN), (9, "GNDS", PAS)], desc="Isolated 5 V supply, VSON-12"),
                    3, [4, 5, 6]), 9, [10, 11, 12]),
        box("UCC21520", "DRV", [(3, "VCCI", PI), (8, "VCCI", PI), (1, "INA", IN), (5, "DIS", IN), (6, "DT", PAS), (4, "GND", PI),
                                (2, "INB", IN), (7, "NC", NC)],
            [(16, "VDDA", PI), (15, "OUTA", OUT), (14, "VSSA", PAS), (13, "NC", NC), (12, "NC", NC), (11, "VDDB", PI),
             (10, "OUTB", OUT), (9, "VSSB", PI)], desc="Isolated dual gate driver, SOIC-16W"),
        stack(stack(stack(stack(box("ACS733", "U", [(1, "IP+", PAS), None, None, (5, "IP-", PAS)],
                                    [(16, "VCC", PI), (12, "VIOUT", OUT), (14, "VOC", IN), (13, "FAULT", OC), (11, "PROG", PAS), (9, "GND", PI)],
                                    desc="Isolated current sensor 66 mV/A, 1 MHz, SOIC-16W; or ACS37035 with the same pins"),
                                1, [2, 3, 4]), 5, [6, 7, 8]), 16, [15]), 9, [10]),
    ]
    left, right = header(range(1, 25))
    syms.append(box("CONN_02X12", "J", left, right, show_pin_names=False, desc="Signal header 2x12, 1.27 mm"))
    syms.append(rename(std_symbol("power", "PWR_FLAG"), "PWR_FLAG"))
    syms += [power("GND", True)] + [power(n, False) for n in ("DC+", "15V", "5V", "+3V3")]
    return syms


def main():
    symgen.STD = symgen.std_lib_dir()
    lib = [Sym("kicad_symbol_lib"), [Sym("version"), Sym("20251024")], [Sym("generator"), "pfc_gen_symbols"],
           [Sym("generator_version"), "10.0"], *build()]
    if "--check" in sys.argv:
        ok = os.path.exists(LIB) and load(LIB) == parse(dump(lib))
        print("lib/pfc_plugin.kicad_sym " + ("up to date" if ok else "is out of date, run tools/pfc/gen_symbols.py"))
        return not ok
    save(LIB, lib)
    print(f"wrote lib/pfc_plugin.kicad_sym: {len(lib) - 4} symbols")
    return 0


if __name__ == "__main__":
    sys.exit(main())
