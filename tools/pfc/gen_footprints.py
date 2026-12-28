#!/usr/bin/env python3
"""Footprints of the PFC plug-in board that KiCad does not have: writes lib/pfc_plugin.pretty.

    python3 tools/pfc/gen_footprints.py [--check]

All views from the component side, dimensions in mm from the makers' drawings:
  EPC2019_LGA-7            EPC2019 data sheet (Oct 2022) p. 6: solder-mask-defined lands 230 um, copper 50 um larger all round, stencil R60
  PG-VSON-4_ThinPAK_8x8    IPL60R065P7 rev 2.1 p. 12, "Footprint" F1-F8; pin 1 left from the picture on p. 1 (which is a bottom view)
  VSON-12_RAQ0012C         UCC33420 land pattern 4230399/A; pads 3-5 and 9-11 joined by a bar
  L_Coilcraft_AGP2923      Document 932-2 p. 2: slots 4.83 x 1.54, mounting holes 2.24
  Header_1x02_PZ254R-A40   XFCN PZ254R-11: hole to plastic front 4.4 - 0.32, plastic 2.5 (4.0 mm pins: drawing of PZ254R-12-XX-A40)
  Header_2x12_X1321WR      XKB X1321WR-2x12J-C40D18: first tail 1.0 below the plastic (tail 0.4), plastic 1.0, pins 4.0.
                           Numbers as on the XKB drawing: odd pins in the row next to the plastic. KiCad's own footprint has it the other way.
Headers point to +y (down on the page, towards the main board)."""
import os
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "lib", "pfc_plugin.pretty")


def n(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class FP:
    def __init__(self, name, descr, attr="smd"):
        self.name, self.b, self.k = name, [], 0
        self.head = f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pfc_gen_footprints")\n\t(layer "F.Cu")\n\t(descr "{descr}")\n\t(attr {attr})\n'

    def uid(self):
        self.k += 1
        return f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, f"pfc_plugin/{self.name}/{self.k}")}")'

    def text(self, kind, value, y, layer, size=0.8):
        head = f'property "{kind}" "{value}"' if kind != "user" else f'fp_text user "{value}"'
        self.b.append(f'({head} (at 0 {n(y)} 0) (layer "{layer}") {self.uid()} (effects (font (size {n(size)} {n(size)}) (thickness {n(size * .15)}))))')

    def rect(self, x0, y0, x1, y1, layer, w):
        self.b.append(f'(fp_rect (start {n(x0)} {n(y0)}) (end {n(x1)} {n(y1)}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") {self.uid()})')

    def dot(self, x, y, r=0.1):
        self.b.append(f'(fp_circle (center {n(x)} {n(y)}) (end {n(x + r)} {n(y)}) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.Fab") {self.uid()})')

    def smd(self, num, x, y, w, h, shape="roundrect", rr=0.25, layers='"F.Cu" "F.Mask" "F.Paste"', extra=""):
        r = f" (roundrect_rratio {n(rr)})" if shape == "roundrect" else ""
        self.b.append(f'(pad "{num}" smd {shape} (at {n(x)} {n(y)}) (size {n(w)} {n(h)}) (layers {layers}){r}{extra} {self.uid()})')

    def tht(self, num, x, y, w, h, drill, shape="circle"):
        d = f"oval {n(drill[0])} {n(drill[1])}" if isinstance(drill, tuple) else n(drill)
        r = " (roundrect_rratio 0.25)" if shape == "roundrect" else ""
        self.b.append(f'(pad "{num}" thru_hole {shape} (at {n(x)} {n(y)}) (size {n(w)} {n(h)}) (drill {d}) (layers "*.Cu" "*.Mask"){r} {self.uid()})')

    def done(self, box, court):
        """box = body, court = courtyard, both x0 y0 x1 y1"""
        self.rect(*box, "F.Fab", 0.1)
        self.rect(*court, "F.CrtYd", 0.05)
        self.text("Reference", "REF**", court[1] - 0.8, "F.SilkS")
        self.text("Value", self.name, court[3] + 0.8, "F.Fab")
        self.text("user", "${REFERENCE}", (box[1] + box[3]) / 2, "F.Fab", min(0.8, (box[2] - box[0]) / 5))
        return self.head + "".join("\t" + x + "\n" for x in self.b) + ")\n"


def sym(a, b):
    return (-a, -b, a, b)


def epc2019():
    f = FP("EPC2019_LGA-7", "EPC2019 GaN FET, 2.766 x 0.95 mm die, solder mask defined lands, 1 gate, 3 5 drain, 2 4 6 source, 7 substrate")
    m = 0.05                                                            # copper beyond the mask opening
    lands = [("1", -1.2, -.225, .23), ("2", -1.2, .225, .23), ("3", -.6, 0, .68), ("4", 0, 0, .68), ("5", .6, 0, .68), ("7", 1.2, -.225, .23), ("6", 1.2, .225, .23)]
    for num, x, y, h in lands:
        f.smd(num, x, y, .23 + 2 * m, h + 2 * m, "circle" if h == .23 else "oval", layers='"F.Cu" "F.Mask"', extra=f" (solder_mask_margin {n(-m)})")
    for _, x, y, h in lands:
        f.smd("", x, y, .23, h, rr=.06 / .23, layers='"F.Paste"')
    f.dot(-1.55, -.6, .08)
    return f.done(sym(1.383, .475), sym(1.633, .725))


def thinpak():
    f = FP("PG-VSON-4_ThinPAK_8x8", "Infineon ThinPAK 8x8, 1 gate, 2 driver source, 3 4 source, 5 drain")
    for k in range(4):
        f.smd(str(k + 1), -3 + 2 * k, 4.2, 1, 1, rr=.15)
    f.smd("5", 0, -1.43, 7.2, 4.75, rr=.03, layers='"F.Cu" "F.Mask"')
    for x in (-2.4, 0, 2.4):                                            # paste in windows, about 65 % of the area
        for y in (-2.6, -.26):
            f.smd("", x, -1.43 + y + 1.43, 1.95, 1.9, rr=.1, layers='"F.Paste"')
    f.dot(-3, 3.2)
    return f.done(sym(4, 4), (-4.25, -4.25, 4.25, 4.95))


def raq12():
    f = FP("VSON-12_RAQ0012C", "TI RAQ0012C VSON-FCRLF 5 x 4 mm, UCC33420")
    ys = [-1.625 + .65 * k for k in range(6)]
    for k, yy in enumerate(ys):
        f.smd(str(k + 1), -2.4, yy, .6, .3, rr=.17)
        f.smd(str(12 - k), 2.4, yy, .6, .3, rr=.17)
    f.smd("4", -2.25, ys[3], .3, 1.6, rr=.17)
    f.smd("10", 2.25, ys[2], .3, 1.6, rr=.17)
    f.dot(-1.7, -1.6)
    return f.done(sym(2.5, 2), sym(2.95, 2.25))


def agp2923():
    f = FP("L_Coilcraft_AGP2923", "Coilcraft AGP2923, 27.43 x 16.97 mm, 23.75 mm high, two flat terminals and four mounting pins (pads without number)", "through_hole")
    for num, s in (("1", -1), ("2", 1)):
        f.tht(num, s * 8.255, s * 2.615, 5.53, 2.24, (4.83, 1.54), "roundrect")       # copper ring 0.35
    for x in (-7.95, 7.95):
        for y in (-5.69, 5.69):
            f.tht("", x, y, 2.84, 2.84, 2.24)
    return f.done(sym(13.715, 8.485), sym(13.965, 8.735))


def pz254():
    f = FP("Header_1x02_PZ254R-A40", "XFCN PZ254R-11-02P-A40, right angle, 4.0 mm pins", "through_hole")
    for k in (0, 1):
        f.tht(str(k + 1), -1.27 + 2.54 * k, 0, 1.7, 1.7, 1.02, "roundrect" if k == 0 else "circle")
        f.rect(-1.59 + 2.54 * k, 4.08, -.95 + 2.54 * k, 8.08, "F.Fab", 0.1)
    return f.done((-2.54, 1.58, 2.54, 4.08), (-2.79, -1.1, 2.79, 8.33))


def xkb():
    f = FP("Header_2x12_X1321WR", "XKB X1321WR-2x12J-C40D18, right angle, 1.27 mm, 4.0 mm pins; odd row next to the plastic", "through_hole")
    for k in range(12):
        x = -6.985 + 1.27 * k
        f.tht(str(2 * k + 1), x, 0, .97, .97, .65, "roundrect" if k == 0 else "circle")
        f.tht(str(2 * k + 2), x, -1.27, .97, .97, .65)
        f.rect(x - .2, 2.2, x + .2, 6.2, "F.Fab", 0.1)
    return f.done((-7.62, 1.2, 7.62, 2.2), (-7.92, -2, 7.92, 6.45))


def testpad():
    f = FP("TestPad_D0.8", "Bare test pad, 0.8 mm")
    f.smd("1", 0, 0, .8, .8, "circle", layers='"F.Cu" "F.Mask"')
    return f.done(sym(.4, .4), sym(.62, .62))


def screw():
    f = FP("Screw_M3_PEEK", "Hole for an M3 cheese-head screw made of PEEK, head 5.5 mm; copper may lie under the head, not under a metal screw", "board_only exclude_from_pos_files exclude_from_bom")
    f.b.append(f'(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") {f.uid()})')
    t = f.done(sym(1.6, 1.6), sym(2.75, 2.75))
    a, b = t.index("\t(fp_rect (start -2.75"), t.index("\n", t.index("\t(fp_rect (start -2.75"))
    return t[:a] + f'\t(fp_circle (center 0 0) (end 2.75 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") {f.uid()})' + t[b:]


FPS = {"TestPad_D0.8": testpad, "Screw_M3_PEEK": screw, "EPC2019_LGA-7": epc2019, "PG-VSON-4_ThinPAK_8x8": thinpak, "VSON-12_RAQ0012C": raq12, "L_Coilcraft_AGP2923": agp2923,
       "Header_1x02_PZ254R-A40": pz254, "Header_2x12_X1321WR": xkb}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    bad = []
    for name, fn in FPS.items():
        p, t = os.path.join(OUT, name + ".kicad_mod"), fn()
        if "--check" in sys.argv:
            if not os.path.exists(p) or open(p).read() != t:
                bad.append(name)
        else:
            open(p, "w").write(t)
    if "--check" in sys.argv:
        print("footprints out of date: " + ", ".join(bad) if bad else "footprints up to date")
        sys.exit(bool(bad))
    print(f"wrote {len(FPS)} footprints")
