"""Adapter: the sheet helpers of tools/next/sheets/_common.py (5.2), pointed at the plug-in board project.

Values, order numbers, footprints and the DNP mark come from tools/pfc/parts.py, symbols from lib/pfc_plugin.kicad_sym."""
import importlib.util
import os
import sys

PFC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PFC))
sys.path.insert(0, PFC)
from parts import PARTS  # noqa: E402

_spec = importlib.util.spec_from_file_location("next_common", os.path.join(ROOT, "tools", "next", "sheets", "_common.py"))
nc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nc)
nc.PROJECT = nc.SYMLIB = "pfc_plugin"
nc.OUT_DIR = os.environ.get("PFC_OUT", os.path.join(ROOT, "kicad_pfc"))
nc.TITLE_REV, nc.TITLE_COMMENT = "V1 draft", "4-level PFC plug-in board, PFC_FC_PLAN.md (tools/pfc)"
nc._PART_MAP = {r: p["value"] for r, p in PARTS.items()}
nc._LCSC = {r: p["lcsc"] for r, p in PARTS.items()}
nc._STATUS = {r: p["status"] for r, p in PARTS.items()}
nc._NEXT_FP = {r: p["footprint"] for r, p in PARTS.items()}
from p2k.sheetkit import *  # noqa: E402,F401,F403
from p2k.sheetkit import g, horiz2, power_at, vert2  # noqa: E402

sheet = nc.sheet
PLACED = set()
POWER = ("GND", "DC+", "15V", "5V", "+3V3")
_place = nc.Sheet.place


def _place_mpn(self, name, ref, *a, **kw):
    if ref in PARTS:
        kw["fields"] = {"MPN": PARTS[ref]["mpn"], **(kw.get("fields") or {})}
        PLACED.add(ref)
    elif not ref.startswith("#"):
        raise KeyError(f"{ref} is not in tools/pfc/parts.py")
    return _place(self, name, ref, *a, **kw)


nc.Sheet.place = _place_mpn


def V(ref):
    return PARTS[ref]["value"]


def P(x, y):
    """Point in grid units -> mm."""
    return (g(x), g(y))


def ic(sh, sym, ref, x, y, unit=1, rot=0, above=False, side=False):
    kw = {}
    if above:                                                       # texts over and under the symbol
        kw = dict(ref_at=(g(x), g(y - 6), 0, "left"), value_at=(g(x), g(y + 6), 0, "left"))
    if side:                                                        # supply units: texts to the right
        kw = dict(ref_at=(g(x + 5), g(y - 1), 0, "left"), value_at=(g(x + 5), g(y + 1), 0, "left"))
    return sh.place(sym, ref, g(x), g(y), rot, unit=unit, value=V(ref), **kw)


def vert(sh, sym, ref, x, y, top=1, **kw):
    """Vertical two-pin part with its top pin at (x, y) in grid units; returns (top, bottom)."""
    _, a, b = vert2(sh, sym, ref, g(x), g(y + 3), V(ref), top=top, **kw)
    return a, b


def horiz(sh, sym, ref, x, y, left=1, text="above", **kw):
    """Horizontal two-pin part centred at (x, y) in grid units; returns (left, right)."""
    _, a, b = horiz2(sh, sym, ref, g(x), g(y), V(ref), left=left, text=text, **kw)
    return a, b


def net(sh, name, p, way):
    """Net `name` at p: power symbol for the supplies, global label for the rest. way = left / right / up / down."""
    if name in POWER:
        power_at(sh, name, p, {"left": "down", "right": "down"}.get(way, way) if name == "GND" else {"left": "up", "right": "up"}.get(way, way))
    else:
        sh.glabel(name, *p, {"left": 180, "right": 0, "up": 90, "down": 270}[way])


def to_gnd(sh, sym, ref, x, y, **kw):
    """Vertical part from (x, y) down to a GND symbol, with a junction on the wire at its top."""
    a, b = vert(sh, sym, ref, x, y, **kw)
    power_at(sh, "GND", b, "down")
    sh.junction(*a)
    return a


def note(sh, x, y, *lines):
    for i, s in enumerate(lines):
        sh.text(s, g(x), g(y + 3 * i))
