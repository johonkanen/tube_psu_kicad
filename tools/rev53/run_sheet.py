#!/usr/bin/env python3
"""Run one sheet script (of 5.2 or of this revision) for the project tube_psu_5_3:  run_sheet.py SCRIPT OUTDIR

The sheet scripts start with "from _common import *". That module is loaded here from tools/next/sheets with this
revision's project name, symbol library and part tables, so the 5.2 scripts run unchanged."""
import os
import runpy
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "next", "sheets")]
os.environ["TUBE_PSU_NEXT_OUT"] = sys.argv[2]
import parts  # noqa: E402
import _common as c  # noqa: E402

c.PROJECT, c.SYMLIB, c.OUT_DIR = parts.PROJECT, parts.SYMLIB, sys.argv[2]
c._NEXT_FP, c._LCSC, c._STATUS, c._PART_MAP = parts.footprints(), parts.lcsc(), parts.status(), parts.values()
c.TITLE_REV, c.TITLE_COMMENT = "V5.3", "tube_power 5.3 - 5.2 with sockets for the plug-in PFC board (tools/rev53)"
script = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
