#!/usr/bin/env python3
"""Net classes and isolation domains of kicad_5_3/tube_psu_5_3.kicad_pro: tools/next/setup_project.py with the nets of 5.3.

    python3 tools/rev53/setup_project.py [--check | --list]"""
import contextlib
import importlib.util
import io
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parts import OUT, PROJECT, ROOT  # noqa: E402

spec = importlib.util.spec_from_file_location("setup_next", os.path.join(ROOT, "tools", "next", "setup_project.py"))
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
s.PRO, s.SCH = (os.path.join(OUT, PROJECT + e) for e in (".kicad_pro", ".kicad_sch"))
s.HV_NETS["PRIMARY"] -= {"/05 PFC/PFC_DRAIN_1", "/05 PFC/PFC_DRAIN_2"}                # on the PFC board now
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = s.main(sys.argv[1:])
print(out.getvalue().replace("kicad_next/tube_psu_5_2", "kicad_5_3/tube_psu_5_3").replace("tools/next/", "tools/rev53/"), end="")
sys.exit(code)
