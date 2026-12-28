#!/usr/bin/env python3
"""Write the schematic of the revision after 5.2 into kicad_5_3/ (project tube_psu_5_3) and its symbol library.

    python3 tools/rev53/gen_schematic.py [--check]

Sheets 04, 05, 09 and 10 come from tools/rev53/sheets, all others from the 5.2 scripts in tools/next/sheets, which are
not changed. Symbols: lib/tube_psu_next.kicad_sym plus the two connector symbols of the plug-in board."""
import filecmp
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parts import LIB, OUT, PROJECT, ROOT, SYMLIB  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools", "p2k"))
from p2k.sexpr import find_all, load  # noqa: E402
from p2k.sch_builder import save  # noqa: E402

SRC = os.path.join(ROOT, "kicad_next")
SHEETS = ["01_aux_supply", "02_dhb_gate_drive", "03_isolated_measurements", "04_mcu_connector", "05_pfc", "06_heaters", "07_dhb",
          "08_current_measurement", "09_ac_measurement", "10_pfc_board", "11_startup"]
OLD10 = "10_pfc_current_measurement"
ROOT_EDITS = [('(project "tube_psu_5_2"', f'(project "{PROJECT}"'), ('(rev "V5.2")', '(rev "V5.3")'), (OLD10, "10_pfc_board"),
              ("10 PFC current measurement", "10 PFC board"),
              ("tube_power 5.2 - from the 5.1 migration, NEXT_REVISION.md changes (tools/next)", "tube_power 5.3 - 5.2 with sockets for the plug-in PFC board (tools/rev53)"),
              ("Tube power supply V5.2 (tube_power 5.2, kicad_next/CHANGES_5_2.md)", "Tube power supply V5.3 (PFC_FC_PLAN.md; 5.2 = kicad_next/)")]


def table(kind, libs):
    ext = {"sym": ".kicad_sym", "fp": ".pretty"}[kind]
    return f"({kind}_lib_table\n\t(version 7)\n" + "".join(
        f'\t(lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/../lib/{n}{ext}")(options "")(descr "{d}"))\n' for n, d in libs) + ")\n"


def symbols(path):
    lib = load(os.path.join(LIB, "tube_psu_next.kicad_sym"))
    extra = {s[1]: s for s in find_all(load(os.path.join(LIB, "pfc_plugin.kicad_sym")), "symbol")}
    lib += [extra["CONN_01X02"], extra["CONN_02X12"]]
    save(path, lib)


def generate(out):
    s = open(os.path.join(SRC, "tube_psu_5_2.kicad_sch")).read()
    for old, new in ROOT_EDITS:
        assert old in s, old
        s = s.replace(old, new)
    open(os.path.join(out, PROJECT + ".kicad_sch"), "w").write(s)
    symbols(os.path.join(LIB, SYMLIB + ".kicad_sym") if out == OUT else os.path.join(out, SYMLIB + ".kicad_sym"))

    def one(name):
        shutil.copy(os.path.join(SRC, (OLD10 if name == "10_pfc_board" else name) + ".kicad_sch"), os.path.join(out, name + ".kicad_sch"))   # header only, redrawn below
        if name == "10_pfc_board":
            p = os.path.join(out, name + ".kicad_sch")
            t = open(p).read()
            assert t.count("PFC current measurement") >= 1
            open(p, "w").write(t.replace("PFC current measurement", "sockets of the plug-in PFC board"))
        own = os.path.join(HERE, "sheets", f"sheet{name[:2]}.py")
        script = own if os.path.exists(own) else os.path.join(ROOT, "tools", "next", "sheets", f"sheet{name[:2]}.py")
        r = subprocess.run([sys.executable, os.path.join(HERE, "run_sheet.py"), script, out], cwd=ROOT, capture_output=True, text=True)
        return r.returncode and f"{name}:\n{r.stdout}{r.stderr}"
    with ThreadPoolExecutor(4) as ex:
        bad = [e for e in ex.map(one, SHEETS) if e]
    if bad:
        sys.exit("\n".join(bad))


def main():
    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            generate(tmp)
            have = lambda f: os.path.join(LIB if f.endswith(".kicad_sym") else OUT, f)
            bad = [f for f in sorted(os.listdir(tmp)) if not os.path.exists(have(f)) or not filecmp.cmp(os.path.join(tmp, f), have(f), shallow=False)]
        print("kicad_5_3 is out of date (tools/rev53/gen_schematic.py): " + ", ".join(bad) if bad else "kicad_5_3 schematic up to date")
        return bool(bad)
    os.makedirs(OUT, exist_ok=True)
    generate(OUT)
    open(os.path.join(OUT, "sym-lib-table"), "w").write(table("sym", [(SYMLIB, "Symbols of 5.3: those of 5.2 and the PFC board connectors (tools/rev53/gen_schematic.py)")]))
    open(os.path.join(OUT, "fp-lib-table"), "w").write(table("fp", [
        ("tube_psu", "5.1 project footprints"), ("tube_psu_next", "5.2 footprints"), ("tube_psu_next_parts", "5.2 part footprints"),
        ("tube_psu_53", "Sockets for the PFC board (tools/rev53/gen_footprints.py)")]))
    print(f"wrote kicad_5_3/ ({len(SHEETS) + 1} sheets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
