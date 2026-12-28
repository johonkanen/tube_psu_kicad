#!/usr/bin/env python3
"""Sockets on the main board for the plug-in PFC board: writes lib/tube_psu_53.pretty.   gen_footprints.py [--check]

Dimensions from the makers' drawings. Pad 1 is the origin, the pins run to +y (south on the board).
  PinSocket_1x02_P2.54mm_H5.7   HX PM2.54-1x2P ZC H5.7: hole 1.02, body 5.58 x 2.4 x 5.7. The height matters: the header of the PFC board hangs 5.9 above this board
  PinSocket_2x12_P1.27mm_PFC    XKB X1321FV-2x12-C43D24: hole 0.70, body 15.64 x 3.0 x 4.3. The numbers are those of the pin that
                                plugs in (J5 of the PFC board): even row WEST of the odd row, mirrored against the socket drawing."""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pfc"))
from gen_footprints import FP  # noqa: E402

OUT = os.path.join(ROOT, "lib", "tube_psu_53.pretty")


def power():
    f = FP("PinSocket_1x02_P2.54mm_H5.7", "HX PM2.54-1x2P ZC H5.7, 2.54 mm socket 5.7 mm high, both pins one net", "through_hole")
    for k in (0, 1):
        f.tht(str(k + 1), 0, 2.54 * k, 1.8, 1.8, 1.02, "roundrect" if k == 0 else "circle")
    return f.done((-1.2, -1.52, 1.2, 4.06), (-1.45, -1.77, 1.45, 4.31))


def signal():
    f = FP("PinSocket_2x12_P1.27mm_PFC", "XKB X1321FV-2x12-C43D24, 1.27 mm socket 4.3 mm high, numbered like the header of the PFC board", "through_hole")
    for k in range(12):
        f.tht(str(2 * k + 1), 0, 1.27 * k, 1.02, 1.02, .7, "roundrect" if k == 0 else "circle")
        f.tht(str(2 * k + 2), -1.27, 1.27 * k, 1.02, 1.02, .7)
    t = f.done((-2.135, -.835, .865, 14.805), (-2.385, -1.085, 1.115, 15.055))
    # inner rings only where the pin is connected, as on J2: lines pass between the pins there
    return t.replace('(layers "*.Cu" "*.Mask")', '(layers "*.Cu" "*.Mask") (remove_unused_layers yes) (keep_end_layers yes)')


FPS = {"PinSocket_1x02_P2.54mm_H5.7": power, "PinSocket_2x12_P1.27mm_PFC": signal}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    bad = []
    for name, fn in FPS.items():
        p, t = os.path.join(OUT, name + ".kicad_mod"), fn()
        if "--check" in sys.argv:
            bad += [name] if not os.path.exists(p) or open(p).read() != t else []
        else:
            open(p, "w").write(t)
    print("footprints out of date: " + ", ".join(bad) if bad else "footprints up to date" if "--check" in sys.argv else f"wrote {len(FPS)} footprints")
    sys.exit(bool(bad))
