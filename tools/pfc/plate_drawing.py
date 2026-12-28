#!/usr/bin/env python3
"""Drawing of the cooling plate, its brackets and bars: kicad_5_3/cooling_plate/cooling_plate.pdf (A4, print at 100 %) and plate.dxf (mm).

    python3 tools/pfc/plate_drawing.py [--check]      --check: fail if the files are out of date

All dimensions come from tools/pfc/plate.py."""
import os
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib  # noqa: E402

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

import plate as p  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kicad_5_3", "cooling_plate")
L, H, Z0 = p.Y1 - p.Y0, p.Z1 - p.Z0, p.Z0
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
f1 = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")  # noqa: E731


def sheet(title, n):
    fig = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])                       # paper in mm
    ax.set_xlim(0, 297), ax.set_ylim(0, 210), ax.axis("off")
    ax.add_patch(Rectangle((7, 7), 283, 196, fill=False, lw=.8))
    ax.text(11, 196, title, fontsize=12, weight="bold", va="center")
    ax.text(286, 196, f"sheet {n} of 3   ·   mm   ·   print at 100 %", ha="right", va="center")
    return fig, ax


class View:
    """part coordinates -> paper"""
    def __init__(s, ax, x, y, k=1.):
        s.ax, s.x, s.y, s.k = ax, x, y, k

    def at(s, x, y):
        return s.x + s.k * x, s.y + s.k * y

    def rect(s, x0, y0, x1, y1, **a):
        s.ax.add_patch(Rectangle(s.at(x0, y0), s.k * (x1 - x0), s.k * (y1 - y0), **{**dict(fill=False, ec="k", lw=1.1), **a}))

    def circ(s, x, y, d, cross=True, **a):
        s.ax.add_patch(Circle(s.at(x, y), s.k * d / 2, **{**dict(fill=False, ec="k", lw=.9), **a}))
        if cross:
            r = d / 2 + 1.2 / s.k
            for q in ((x - r, y, x + r, y), (x, y - r, x, y + r)):
                s.line(*q, lw=.3)

    def line(s, x0, y0, x1, y1, **a):
        (a0, b0), (a1, b1) = s.at(x0, y0), s.at(x1, y1)
        s.ax.plot([a0, a1], [b0, b1], **{**dict(color="k", lw=.6, solid_capstyle="butt"), **a})

    def text(s, x, y, t, dx=0, dy=0, **a):
        q = s.at(x, y)
        s.ax.text(q[0] + dx, q[1] + dy, t, **{**dict(fontsize=7, va="center"), **a})

    def dim(s, x0, x1, y, off, ref=None, vert=False, t=None):
        """dimension from x0 to x1, extension lines from y, line at paper distance off"""
        c = (lambda u, v: s.at(v, u)) if vert else s.at
        (ax0, ay0), (ax1, ay1) = c(x0, y), c(x1, y)
        d = (off, 0) if vert else (0, off)
        g = 1 if off > 0 else -1
        ref = t or f1(abs(x1 - x0))
        for a, b in ((ax0, ay0), (ax1, ay1)):
            s.ax.plot([a + (g * .7 if vert else 0), a + d[0] + (g if vert else 0)], [b + (0 if vert else g * .7), b + d[1] + (0 if vert else g)], color="#1f4e9e", lw=.35)
        A, B = (ax0 + d[0], ay0 + d[1]), (ax1 + d[0], ay1 + d[1])
        small = abs(x1 - x0) * s.k < 7
        s.ax.annotate("", A, B, arrowprops=dict(arrowstyle="-" if small else "<|-|>", color="#1f4e9e", lw=.45, shrinkA=0, shrinkB=0, mutation_scale=5))
        if small:
            for q in (A, B):
                s.ax.plot([q[0] - .7, q[0] + .7], [q[1] - .7, q[1] + .7], color="#1f4e9e", lw=.6)
        m = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        kw = dict(color="#1f4e9e", fontsize=7, ha="center", va="center", bbox=dict(fc="white", ec="none", pad=.4))
        s.ax.text(m[0] + (2.2 * g if vert and small else 0), m[1] + (2.2 * g if small and not vert else 0), ref, rotation=90 if vert and not small else 0, **kw)


def table(ax, x, y, rows, cols, dy=4.6, head=True):
    for i, r in enumerate(rows):
        for t, c in zip(r, cols):
            ax.text(x + c, y - i * dy, t, fontsize=6.8, va="center", weight="bold" if head and not i else "normal")
        if head and not i:
            ax.plot([x, x + cols[-1] + 62], [y - dy / 2] * 2, color="k", lw=.5)


def sheet1():
    fig, ax = sheet("Cooling plate, main board 5.3   –   seen from the WEST (side of the PFC board)", 1)
    v = View(ax, 30, 62)
    y = lambda q: q - p.Y0  # noqa: E731
    z = lambda q: q - p.Z0  # noqa: E731
    ghost = dict(ec="#999999", lw=.6, ls=(0, (4, 2)))
    v.ax.add_patch(Polygon([v.at(y(a), z(b)) for a, b in ((-37, .5), (13, .5), (13, 10.4), (17.2, 10.4), (17.2, 45), (-37, 45))], fill=False, **ghost))
    v.text(y(-36), z(42.5), "PFC board (in front of the plate)", color="#777777", fontsize=6.5)
    v.rect(0, 0, L, H, lw=1.4)
    for zz in p.BAR_Z:
        v.rect(y(p.BAR_Y[0]), z(zz - 1.5), y(p.BAR_Y[1]), z(zz + 1.5), fc="#dbe7f5", fill=True, lw=.6)
    for n, x, q, d, cs, use in p.holes():
        if cs:
            v.circ(x, q, cs[1], False, lw=.6, ls="-" if cs[0] == "west" else (0, (2, 1.5)))
        v.circ(x, q, d)
        dx, dy = dict(A=(-1.2, 3.6), B=(-1.3, 4.4), C=(-7.2 if n == "C1" else 4, 0), D=(1.6, 2.7 if q > p.PEEK_Z - Z0 else -2.7))[n[0]]
        v.text(x, q, n, dx, dy, fontsize=6.5, weight="bold")
    v.dim(0, L, 0, -28), v.dim(0, H, 0, -14, vert=True)
    for off, name in ((-8, "A1"), (-13, "A2"), (-18, "B1"), (-23, "B3")):
        x = next(h for h in p.holes() if h[0] == name)
        v.dim(0, x[1], 0, off)
    v.dim(y(p.BAR_Y[0]), y(p.BAR_Y[1]), z(p.BAR_Z[1] + 1.5), 5)
    v.text(0, H, "north end (Q7, Q19)", 0, 3.5), v.text(L, H, "south end", 0, 3.5, ha="right")
    v.text(L / 2, 78, "bars on this face: blue", ha="center", color="#1f4e9e")
    rows = [("Hole", "X", "Z", "Ø", "countersunk 90°", "for")]
    for n, x, q, d, cs, use in p.holes():
        rows.append((n, f"{x:.2f}", f"{q:.2f}", f"{d:g}", f"Ø {cs[1]:g} from the {cs[0]}" if cs else "–", use))
    ax.text(134, 184, "X from the north end, Z from the lower edge. Tolerance of the holes ± 0.1, outline ± 0.3", fontsize=7.5)
    table(ax, 134, 177, rows, (0, 11, 22, 33, 42, 72))
    t = ["Material: aluminium sheet 2.0 mm, EN AW-5754 or similar, 1 piece.",
         "Surface: BLACK ANODISED (or thin matt black heat-resistant paint, not under Q7, Q19, bars and brackets).",
         "      Bare aluminium radiates too little: the GaN transistors would run about 17 K hotter (142 instead of 125 °C).",
         "All edges and holes free of burrs, both faces flat within 0.1 mm where bars and transistors sit.",
         "Holes C: Ø 4.22 +0.08 for the press nut. Without a press: Ø 3.4, loose M3 nut and washer on the east side.",
         f"In the unit: lower edge {f1(p.Z0)} mm above the main board, upper edge {f1(p.Z1)} mm. X = 0 lies at y {f1(p.Y0)} of the KiCad board.",
         "THE PLATE IS LIVE (floating, up to 450 V after a fault). Keep 4.2 mm or more from the chassis and its lid:",
         f"      at least {p.Z1 + 4.2:.0f} mm of clear height above the main board. Put a \"live heatsink\" label on it."]
    for i, s in enumerate(t):
        ax.text(134, 108 - 5.2 * i, s, fontsize=7.2, va="center", weight="bold" if "LIVE" in s or "BLACK" in s or "at least" in s else "normal")
    return fig


def bracket(ax, x, y, name, k=2.):
    f, (sx, sy) = p.FOOT[name], p.STUD[name]
    w, h = f[3] - f[1], p.LEG_TOP - p.SPACER
    zl = [q - p.SPACER for q in p.LEG_Z]
    ax.text(x, y + k * h + 14, f"Bracket {name}   (2 : 1, 1 piece)", fontsize=9, weight="bold")
    side = View(ax, x, y, k)                                # looking north: west on the left
    a = lambda q: q - f[0]  # noqa: E731
    leg0, leg1 = a(p.X1), a(p.X1 + p.LEG_T)
    side.ax.add_patch(Polygon([side.at(*q) for q in ((0, 0), (a(f[2]), 0), (a(f[2]), p.FOOT_T if name == "H9" else h), (leg1, h), (leg0, h), (leg0, p.FOOT_T), (0, p.FOOT_T))] if name == "H4" else
                              [side.at(*q) for q in ((0, 0), (a(f[2]), 0), (a(f[2]), p.FOOT_T), (leg1, p.FOOT_T), (leg1, h), (leg0, h))], fc="#eeeeee", ec="k", lw=1.1))
    side.line(a(sx), -1.5, a(sx), p.FOOT_T + 1.5, lw=.4, ls="-.")
    for q in zl:
        side.line(leg0 - 1, q, leg1 + 1, q, lw=.4, ls="-.")
    plate_edge = p.X1 - p.T
    side.rect(a(plate_edge), p.Z0 - p.SPACER, a(p.X1), h + 3, ec="#999999", lw=.6, ls=(0, (4, 2)))
    side.text(a(plate_edge) if name == "H4" else a(plate_edge), h + 3, "plate", 0, 2.2, color="#777777", fontsize=6.5)
    side.dim(0, a(f[2]), 0, -8), side.dim(leg0, leg1, h, 3.5 if name == "H9" else 3.5)
    side.dim(0, h, a(f[2]), 6 if name == "H4" else 7, vert=True), side.dim(0, p.FOOT_T, 0, -5, vert=True)
    side.text(a(f[2]) / 2, 0, "seen from the south", 0, -13.5, ha="center")
    x2 = x + k * a(f[2]) + 24
    leg = View(ax, x2, y, k)                                # leg seen from the plate; for H4 and H9 from the west: north on the left
    leg.rect(0, 0, w, h)
    leg.line(0, p.FOOT_T, w, p.FOOT_T, lw=.5, ls=(0, (3, 2)) if name == "H9" else "-")
    for q in zl:
        leg.circ(w / 2, q, 2.5)
    leg.text(w / 2, zl[1], "2 × M3", 0, 6, ha="center")
    leg.dim(0, w, 0, -8), leg.dim(0, zl[0], w, 5, vert=True), leg.dim(0, zl[1], w, 11, vert=True)
    leg.text(w / 2, 0, "leg, from the west", 0, -13.5, ha="center")
    x3 = x2 + k * w + 24
    foot = View(ax, x3, y, k)                               # foot from below: west on the left, north at the bottom -> drawn from above: north at the top
    b = lambda q: f[3] - q  # noqa: E731
    foot.rect(0, 0, a(f[2]), w)
    foot.line(leg0 if name == "H4" else leg1, 0, leg0 if name == "H4" else leg1, w, lw=.5)
    foot.circ(a(sx), b(sy), 2.5)
    foot.text(a(sx), b(sy), "M3", 0, 5.2, ha="center")
    foot.dim(0, a(sx), 0, -8) if name == "H4" else foot.dim(0, a(sx), 0, -8)
    foot.dim(0, a(f[2]), w, 7)
    foot.dim(0, b(sy), a(f[2]), 6, vert=True), foot.dim(0, w, 0, -6, vert=True)
    foot.text(a(f[2]) / 2, 0, "foot, from above (north up)", 0, -13.5, ha="center")


def sheet2():
    fig, ax = sheet("Brackets, bars and small parts", 2)
    bracket(ax, 24, 118, "H4")
    bracket(ax, 24, 32, "H9")
    X = 150
    ax.text(X, 182, "Bar   (2 : 1, 2 pieces, aluminium 3 × 3 mm)", fontsize=9, weight="bold")
    n = p.BAR_Y[1] - p.BAR_Y[0]
    v = View(ax, X + 6, 164, 2)
    v.rect(0, 0, n, p.BAR)
    for q in p.BAR_SCREW_Y:
        v.circ(q - p.BAR_Y[0], 1.5, 1.6)
        v.text(q - p.BAR_Y[0], 3, "M2", 0, 2.8, ha="center")
    v.dim(0, p.BAR_SCREW_Y[0] - p.BAR_Y[0], 0, -5), v.dim(0, p.BAR_SCREW_Y[1] - p.BAR_Y[0], 0, -10), v.dim(0, n, 0, -15), v.dim(0, p.BAR, n, 5, vert=True)
    v.text(n, 3, "north end on the left; depth 3.0, M2 right through", 10, 0, fontsize=6.8)
    ax.text(X, 136, "Small parts", fontsize=9, weight="bold")
    s0, s1 = p.STOP_Y
    e = {k: (f[2] - f[0], f[3] - f[1]) for k, f in p.FOOT.items()}
    lines = [
        "Brackets: aluminium L profile 25 × 25 × 3 mm, sharp inner corner, cut to size.",
        "    Threads 2.5 mm core, right through. No burrs on the side of the plate.",
        "    If you can, drill the holes in the feet last, with everything plugged in: they set the place of the plate.",
        f"Spacers under the feet: polyimide or nylon sheet {f1(p.SPACER)} mm, at least {e['H4'][0]:.1f} × {e['H4'][1]:.1f} and {e['H9'][0]:.1f} × {e['H9'][1]:.1f} mm, with 3.2 mm holes.",
        "    The solder mask under them is not insulation (DC+ and GND copper).",
        "2 nylon standoffs M3, male / female, stud shortened from 6 to 5.5 mm: from BELOW through H4 and H9 into the feet.",
        "    Nylon screws from the chassis into them. No metal standoff at H4, H7 or H9. H7 stays empty.",
        f"Hard stops, FR4 or PEEK, glued on the bars: 2 of {s0[1] - s0[0]:.1f} × 3.0 and 2 of {s1[1] - s1[0]:.1f} × 3.0 mm, about 1.0 mm thick",
        "    = height of the soldered die plus the compressed pad: measure, then choose the shims.",
        f"    From the north end of the bar: {s0[0] - p.BAR_Y[0]:.1f}–{s0[1] - p.BAR_Y[0]:.1f} and {s1[0] - p.BAR_Y[0]:.1f}–{s1[1] - p.BAR_Y[0]:.1f} mm.",
        "Pad on the bars between the stops and the FETs: soft, 5 W/mK or more, 1 kV or more, 0.20–0.25 mm when pressed.",
        "4 screws M2 × 4 countersunk, 4 screws M3 × 5 countersunk (ISO 10642 / DIN 965), steel.",
        "2 screws M2.5 × 12 with washer and nut for Q7 and Q19 (0.5 Nm at most, no pad: insulated package).",
        "2 press nuts M3 (PEM S-M3-1 or similar), 2 PEEK screws M3 × 10 cheese head (Essentra 20834456), 0.1 Nm.",
        "Thermal grease under the bars, Q7 and Q19."]
    for i, t in enumerate(lines):
        ax.text(X, 129 - 5.1 * i, t, fontsize=6.4, va="center")
    return fig


def sheet3():
    fig, ax = sheet("Assembly   (1 : 1, looking north)", 3)
    for x, name in ((52, "H4"), (128, "H9")):
        v = View(ax, x, 40)
        f, (sx, sy) = p.FOOT[name], p.STUD[name]
        v.rect(-22, -1.6, 27, 0, fc="#cfe3cf", fill=True)
        v.text(-21, -.8, "main board", 0, -4.2)
        v.rect(1.1, .5, 2.7, 45, fc="#cfe3cf", fill=True, lw=.7)
        v.rect(p.X0, p.Z0, p.X1, p.Z1, fc="#c9ced6", fill=True)
        for z in p.BAR_Z:
            v.rect(p.X0 - p.BAR, z - 1.5, p.X0, z + 1.5, fc="#dbe7f5", fill=True, lw=.7)
        z = p.PEEK_Z
        v.rect(-.9, z - 2.75, 1.1, z + 2.75, fc="#f3d9a5", fill=True, lw=.6), v.rect(1.1, z - 1.5, 11.1, z + 1.5, fc="#f3d9a5", fill=True, lw=.5)
        v.rect(p.X1, z - 3.2, p.X1 + 1.5, z + 3.2, fc="#999999", fill=True, lw=.5)
        v.rect(f[0], p.SPACER, f[2], p.SPACER + p.FOOT_T, fc="#eeeeee", fill=True)
        v.rect(p.X1, p.SPACER, p.X1 + p.LEG_T, p.LEG_TOP, fc="#eeeeee", fill=True)
        v.rect(f[0], 0, f[2], p.SPACER, fc="#e8b04a", fill=True, lw=.4)
        v.rect(sx - 1.5, -1.6, sx + 1.5, 3.9, fc="#f7f0dd", fill=True, lw=.5)
        v.rect(sx - 2.75, -11.6, sx + 2.75, -1.6, fc="#f7f0dd", fill=True, lw=.7)
        v.text(sx, -11.6, "nylon standoff", 0, -3, ha="center")
        v.text(2, 112, f"at {name}", ha="center", fontsize=9, weight="bold")
        v.text(p.X1, 90, "plate, live", 2)
        v.text(p.X1 + p.LEG_T, 20, "bracket", 1.5)
        if name == "H4":
            v.rect(p.X1, 4.4, p.X1 + 4.7, 20.3, ec="#999999", lw=.6, ls=(0, (4, 2)))
            v.text(p.X1 + 4.7, 12, "Q7, Q19\n(behind)", 1.5, color="#777777", fontsize=6.5)
            v.text(1.1, 43, "PFC board\n(in front)", -1.5, ha="right")
            v.text(-.9, z, "PEEK screw", -1.5, ha="right")
            v.dim(p.X0, 2.7, p.Z1, 4, t="4.0 to the PFC board")
            v.dim(0, p.Z0, -10, -4, vert=True)
            v.dim(0, p.Z1, -10, -12, vert=True)
        else:
            v.rect(16.1, 0, 27, 45, ec="#999999", lw=.6, ls=(0, (4, 2)))
            v.text(21.5, 40, "C29", ha="center", color="#777777", fontsize=6.5)
            v.dim(p.X1, sx, 0, -20), v.dim(p.X1, 16.1, 45, 4)
    ax.text(168, 184, "Order of assembly", fontsize=9, weight="bold")
    steps = ["1.  Stand the empty main board, the PFC board and the plate together once and check all distances",
             "     before anything is soldered or glued.",
             "2.  Screw the brackets (from the west) and the bars (from the east, with grease) to the plate.",
             "     All heads flush: the PFC board is only 4 mm away.",
             "3.  Glue the hard stops on the bars and lay the thermal pad on them.",
             "4.  Trim the pins of the inductor on side A of the PFC board and cover them with insulation.",
             "5.  Screw the PFC board to the plate with the two PEEK screws, 0.1 Nm: they are hard to reach later.",
             "     Test this unit alone: 1 kV DC from the plate to DC+, GND, AC1 and AC2 joined together.",
             "6.  Screw Q7 and Q19 to the plate, legs not yet soldered. Q7 at the north end.",
             "7.  Lay the spacers on the main board at H4 and H9. Lower the whole unit: five headers into their",
             "     sockets, six legs into their holes. Do not bend the headers.",
             "8.  Turn the nylon standoffs in from below, by hand. If a header stands more than 0.5 mm away from",
             "     its socket, or a foot does not touch its spacer, correct the thickness of the spacers.",
             "9.  Solder Q7 and Q19.",
             "10. Measure with a multimeter: plate to chassis, to DC+ and to GND, all open.",
             "11. \"Live heatsink\" label on the plate."]
    for i, t in enumerate(steps):
        ax.text(168, 177 - 5.3 * i, t, fontsize=6.6, va="center")
    ax.text(168, 80, "To take the PFC board out again, unsolder Q7 and Q19 and remove the two standoffs.", fontsize=6.6)
    ax.text(168, 74, "Never plug or unplug with the bus charged.", fontsize=6.6, weight="bold")
    return fig


def dxf():
    e = []
    add = lambda *q: e.extend(str(x) for x in q)  # noqa: E731
    pts = [(0, 0), (L, 0), (L, H), (0, H)]
    for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]):
        add(0, "LINE", 8, "OUTLINE", 10, f"{a:.3f}", 20, f"{b:.3f}", 30, 0, 11, f"{c:.3f}", 21, f"{d:.3f}", 31, 0)
    for n, x, z, d, cs, _ in p.holes():
        add(0, "CIRCLE", 8, "HOLES", 10, f"{x:.3f}", 20, f"{z:.3f}", 30, 0, 40, f"{d / 2:.3f}")
        if cs:
            add(0, "CIRCLE", 8, "COUNTERSINK_" + ("FRONT" if cs[0] == "west" else "BACK"), 10, f"{x:.3f}", 20, f"{z:.3f}", 30, 0, 40, f"{cs[1] / 2:.3f}")
    return "\n".join(["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"] + e + ["0", "ENDSEC", "0", "EOF", ""])


def write(folder):
    os.makedirs(folder, exist_ok=True)
    with PdfPages(os.path.join(folder, "cooling_plate.pdf"), metadata={"CreationDate": None, "Title": "Cooling plate, main board 5.3"}) as pdf:
        for s in (sheet1, sheet2, sheet3):
            fig = s()
            pdf.savefig(fig)
            plt.close(fig)
    open(os.path.join(folder, "plate.dxf"), "w").write(dxf())


if __name__ == "__main__":
    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as t:
            write(t)
            old = [n for n in os.listdir(t) if not os.path.exists(os.path.join(OUT, n)) or open(os.path.join(t, n), "rb").read() != open(os.path.join(OUT, n), "rb").read()]
        print("out of date: " + ", ".join(old) if old else "plate drawing up to date")
        sys.exit(bool(old))
    write(OUT)
    print("wrote kicad_5_3/cooling_plate/cooling_plate.pdf, plate.dxf")
