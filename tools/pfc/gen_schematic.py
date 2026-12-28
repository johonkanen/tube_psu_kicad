#!/usr/bin/env python3
"""Write the schematic of the PFC plug-in board into kicad_pfc/ (project pfc_plugin).

    python3 tools/pfc/gen_schematic.py           regenerate
    python3 tools/pfc/gen_schematic.py --check   regenerate into a temporary directory, fail unless equal

The schematic files are made by this script; do not edit them by hand while the script is the source."""
import filecmp
import json
import os
import subprocess
import sys
import tempfile
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "p2k"))
from p2k.sexpr import Sym, save  # noqa: E402

NAME, OUT = "pfc_plugin", os.path.join(ROOT, "kicad_pfc")
SHEETS = [("01 Connector", "01_connector"), ("02 Power stage", "02_power_stage"), ("03 Gate drive high side", "03_gate_drive_high"),
          ("04 Gate drive low side", "04_gate_drive_low"), ("05 Slow-leg drive", "05_slow_leg_drive"), ("06 Measurement", "06_measurement"),
          ("07 Protection and 3.3 V", "07_protection")]
S = Sym


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{NAME}/{key}"))


def font(size, *just):
    return [S("effects"), [S("font"), [S("size"), size, size]], [S("justify"), *map(S, just)]]


def page(key, title, body=(), root=False):
    node = [S("kicad_sch"), [S("version"), S("20260101")], [S("generator"), "eeschema"], [S("generator_version"), "10.0"], [S("uuid"), uid(key)],
            [S("paper"), "A3"], [S("title_block"), [S("title"), title], [S("company"), "Tube power supply"], [S("rev"), "V1 draft"],
                                 [S("comment"), 1, "4-level PFC plug-in board, PFC_FC_PLAN.md (tools/pfc)"]], [S("lib_symbols")], *body]
    if root:
        node.append([S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]])
    return node + [[S("embedded_fonts"), S("no")]]


def block(i, name, fname):
    x, y, w, h = 25.4 + (i % 3) * 127.0, 38.1 + (i // 3) * 50.8, 76.2, 20.32
    return [S("sheet"), [S("at"), x, y], [S("size"), w, h], [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
            [S("dnp"), S("no")], [S("stroke"), [S("width"), 0.1524], [S("type"), S("solid")]], [S("fill"), [S("color"), 0, 0, 0, 0]],
            [S("uuid"), uid("sheet:" + fname)],
            [S("property"), "Sheetname", name, [S("at"), x, y - 0.7, 0], font(1.524, "left", "bottom")],
            [S("property"), "Sheetfile", fname, [S("at"), x, y + h + 0.6, 0], font(1.27, "left", "top")],
            [S("instances"), [S("project"), NAME, [S("path"), "/" + uid("root"), [S("page"), str(i + 2)]]]]]


def write(out):
    text = [S("text"), "PFC plug-in board: 4-level flying-capacitor totem pole, 540 W, 207-253 V, 400 V bus, 300 kHz with 33 uH. Design: PFC_FC_PLAN.md.",
            [S("exclude_from_sim"), S("no")], [S("at"), 25.4, 22.86, 0], font(2, "left", "bottom"), [S("uuid"), uid("note")]]
    save(os.path.join(out, NAME + ".kicad_sch"), page("root", "PFC plug-in board", [text] + [block(i, n, f + ".kicad_sch") for i, (n, f) in enumerate(SHEETS)], True))
    for n, f in SHEETS:
        save(os.path.join(out, f + ".kicad_sch"), page(f, "PFC plug-in board - " + n[3:]))
    open(os.path.join(out, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "pfc_plugin")(type "KiCad")(uri "${KIPRJMOD}/../lib/pfc_plugin.kicad_sym")(options "")(descr "tools/pfc/gen_symbols.py"))\n)\n')
    open(os.path.join(out, "fp-lib-table"), "w").write(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "tube_psu")(type "KiCad")(uri "${KIPRJMOD}/../lib/tube_psu.pretty")(options "")(descr "5.1 project footprints"))\n\t(lib (name "pfc_plugin")(type "KiCad")(uri "${KIPRJMOD}/../lib/pfc_plugin.pretty")(options "")(descr "tools/pfc/gen_footprints.py"))\n)\n')
    subprocess.run([sys.executable, "-B", os.path.join(ROOT, "tools", "pfc", "sheets", "sheets.py")], check=True, env={**os.environ, "PFC_OUT": out})


if __name__ == "__main__":
    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as t:
            write(t)
            bad = [f for f in os.listdir(t) if not os.path.exists(os.path.join(OUT, f)) or not filecmp.cmp(os.path.join(t, f), os.path.join(OUT, f), False)]
        print("schematic is out of date: " + ", ".join(bad) if bad else "schematic up to date")
        sys.exit(bool(bad))
    os.makedirs(OUT, exist_ok=True)
    pro = os.path.join(OUT, NAME + ".kicad_pro")
    if not os.path.exists(pro):                                     # once; KiCad owns it afterwards
        json.dump({"meta": {"filename": NAME + ".kicad_pro", "version": 3}, "sheets": [[uid("root"), "Root"]]}, open(pro, "w"), indent=2)
    write(OUT)
