#!/usr/bin/env python3
"""JLCPCB file set of the PFC plug-in board (system python3 + shapely).

    python3 tools/pfc/fab.py [--stock]     write kicad_pfc/fab/ (--stock: ask jlcsearch for today's stock and prices)
    python3 tools/pfc/fab.py --check       regenerate and fail unless kicad_pfc/fab/ has the same content (dates ignored)

Reads kicad_pfc/pfc_plugin.kicad_pcb and BOM.csv, writes neither. Same conventions as the 5.2 files (tools/next/jlc_fab.py,
whose readers and measurements are used here): no silkscreen, surface-mount parts placed by JLC, through-hole parts by hand.
Any failed check -> exit status 1, nothing written.
"""
import collections
import csv
import fnmatch
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "next"))
import jlc_fab as J  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "pfc"))
from parts import SENSOR_5V  # noqa: E402

NAME = "pfc_plugin"
PCB = os.path.join(ROOT, "kicad_pfc", NAME + ".kicad_pcb")
SUM = os.path.join(ROOT, "kicad_pfc", NAME + ".generated")
BOM_IN = os.path.join(ROOT, "kicad_pfc", "BOM.csv")
OUT = os.path.join(ROOT, "kicad_pfc", "fab")
STOCK = os.path.join(OUT, "stock.json")
BOARDS = 5
BY_HAND = {"J1", "J2", "J3", "J4", "J5", "L1"}
UNFITTED = {"D1", "D2", "R1", "R2", "R3", "C11", "C12", "C13", "R8", "R10"}
BOARD_ONLY = {"H1", "H2"}
SUPPLIED = {"PS11": "UCC33420RAQR", "PS21": "UCC33420RAQR", "PS22": "UCC33420RAQR", "PS31": "UCC33420RAQR", "PS32": "UCC33420RAQR"}
SENSOR_NAME = SENSOR_5V["U1"][2]

# Rotation corrections missing in the 5.2 table (its generic entries come second). Source: the same cpl_rotations_db.csv
# of JLCKicadTools; "none" = not in the table, nothing known.
FIX = [("VSSOP-8_2.3x2mm*", 180, "table ^VSSOP-8_"), ("SOT-363*", 180, "table ^SOT-363"),
       ("EPC2019_LGA-7", 0, "none"), ("PG-VSON-4_ThinPAK_8x8", 0, "none"), ("VSON-12_RAQ0012C", 0, "none")]
SEEN_ON_5_2 = {"C57424", "C398356", "C601651", "C64915"}     # right in JLC's preview of 5.2 with the same corrections


def rotation(fpid, lcsc):
    name = fpid.split(":", 1)[-1]
    for pat, deg, src in FIX:
        if fnmatch.fnmatch(name, pat):
            return deg, src
    deg, entry = J.rotation_fix(fpid)
    src = entry[2].split(" (")[0].split(";")[0] if entry else "no correction"
    if J.preview_fix(lcsc):
        src += f", {J.preview_fix(lcsc):+d} from the 5.2 preview"
    return deg + J.preview_fix(lcsc), src


def slots_of(path):
    """Oval holes of an Excellon file (G85, KiCad's "alternate" mode): [(diameter, x, y of the centre, length)]."""
    dia, tools, res = None, {}, []
    for line in open(path):
        line = line.strip()
        if m := re.match(r"^T(\d+)C([\d.]+)$", line):
            tools[m[1]] = float(m[2])
        elif m := re.match(r"^T(\d+)$", line):
            dia = tools.get(m[1])
        elif m := re.match(r"^X(-?[\d.]+)Y(-?[\d.]+)G85X(-?[\d.]+)Y(-?[\d.]+)$", line):
            xa, ya, xb, yb = map(float, m.groups())
            res.append((dia, (xa + xb) / 2, (ya + yb) / 2, math.hypot(xb - xa, yb - ya) + dia))
    return res


def stock_today(lcsc):
    from concurrent.futures import ThreadPoolExecutor

    def ask(c):
        for _ in range(3):
            r = subprocess.run(["curl", "-sGm", "25", "https://jlcsearch.tscircuit.com/api/search", "--data-urlencode", "q=" + c,
                                "--data-urlencode", "limit=5"], capture_output=True, text=True).stdout
            try:
                x = next(x for x in json.loads(r)["components"] if x["lcsc"] == int(c[1:]))
                return dict(stock=x["stock"], price=x["price"], basic=x["is_basic"] or x["is_preferred"], mfr=x["mfr"])
            except (ValueError, KeyError, StopIteration):
                pass
        return None
    with ThreadPoolExecutor(3) as ex:
        res = dict(zip(lcsc, ex.map(ask, lcsc)))
    import datetime
    return dict(date=datetime.date.today().isoformat(), parts=res)


def draw(path, side, g, fps, parts, cols, pin1, bottom):
    """One page A3: outline, holes, pads and name of every part of a side; bottom as seen from below."""
    import matplotlib
    matplotlib.use("pdf")
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    from matplotlib.figure import Figure
    from matplotlib.patches import Circle, Polygon
    fig = Figure(figsize=(16.5, 11.7))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.92])
    layer = "B.Cu" if bottom else "F.Cu"
    ax.add_patch(Polygon(g["outline"][0], fill=False, lw=1.2))
    for p in g["pads"]:
        if p["drill"]:
            ax.add_patch(Circle((p["x"], p["y"]), min(p["drill"]) / 2, fill=False, lw=0.4, ec="0.5"))
    for ref, f in sorted(fps.items()):
        hand = ref in BY_HAND
        if f["bottom"] != bottom and ref not in BOARD_ONLY:
            continue
        if ref in BOARD_ONLY:
            ax.text(f["x"], f["y"], ref, ha="center", va="center", fontsize=9)
            continue
        off = ref in UNFITTED
        num = J.polarity_pad(f["fpid"].split(":", 1)[-1], cols[ref])[1] if ref in pin1 or ref == "J5" else None
        for p in cols[ref]:
            for ring, _ in p["shapes"].get(layer, []):
                ax.add_patch(Polygon(ring, fc="red" if p["num"] == num else "0.82", ec="none"))
        b = f["crt"]
        ax.add_patch(Polygon([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], fill=False, lw=0.5, ls=":" if off else "--" if hand else "-", ec="0.45"))
        w, h = b[2] - b[0], b[3] - b[1]
        up = h > 1.3 * w
        pt = 72 * 15.0 / 56                                                              # points per mm on the page, about
        size = min(max(w, h) * pt / (0.68 * len(ref)), min(w, h) * pt * 0.8, 13)
        ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, ref, ha="center", va="center", fontsize=size, rotation=90 if up else 0, color="0.5" if off else "tab:blue" if hand else "black")
    ax.set_xlim((155, 99) if bottom else (99, 155))
    ax.set_ylim(100, 53.5)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.suptitle(f"PFC plug-in board, {side} side" + (", seen from below" if bottom else "") + ".  Red: pin 1, cathode.  Dotted, grey: not fitted.  Blue: fitted by hand.", fontsize=12)
    FigureCanvasPdf(fig).print_pdf(path, metadata={"CreationDate": None})


def generate(out, stock):
    bad = []
    if subprocess.run(["sha256sum", "--status", "-c", os.path.relpath(SUM, ROOT)], cwd=ROOT).returncode:
        bad.append("the board differs from the built and checked one (checksum): run tools/pfc/build_board.sh")
    # ---- Gerbers and drill files, zones as stored in the board
    J.run([J.CLI, "pcb", "export", "gerbers", "-o", out + os.sep, "-l", ",".join(l for l, _, _ in J.LAYERS), "--precision", "6", PCB])
    job = os.path.join(out, NAME + "-job.gbrjob")
    if os.path.exists(job):
        os.remove(job)
    J.run([J.CLI, "pcb", "export", "drill", "-o", out + os.sep, "--format", "excellon", "--drill-origin", "absolute", "--excellon-zeros-format",
           "decimal", "--excellon-oval-format", "alternate", "--excellon-units", "mm", "--excellon-separate-th", "--generate-map", "--map-format", "pdf", PCB])
    gerbers = {}
    for layer, ext, _ in J.LAYERS:
        f = [f for f in os.listdir(out) if f.endswith("." + ext)]
        if len(f) != 1:
            sys.exit(f"fab: expected one .{ext} file, found {f}")
        gerbers[layer] = f[0]
    drills = {k: f"{NAME}-{k}.drl" for k in ("PTH", "NPTH")}
    with tempfile.TemporaryDirectory() as tmp:
        js = os.path.join(tmp, "g.json")
        r = subprocess.run([J.KIPY, os.path.join(ROOT, "tools", "next", "jlc_fab.py"), "--dump", PCB, js], capture_output=True, text=True)
        if not os.path.exists(js):
            sys.exit("fab: board dump failed\n" + r.stdout[-1500:] + r.stderr[-1500:])
        g = json.load(open(js))
    m = J.measure(g)
    x0, y0, x1, y1 = m["bounds"]
    box = (x0, -y1, x1, -y0)

    # ---- Gerbers: right layer, not empty, inside the outline; the outline corner by corner
    info = {}
    for layer, _, func in J.LAYERS:
        i = info[layer] = J.read_gerber(os.path.join(out, gerbers[layer]))
        if i["function"] != func:
            bad.append(f"{gerbers[layer]}: file function {i['function']!r}, expected {func!r}")
        if not i["bbox"] or not i["d01"] + i["d03"] + i["regions"]:
            bad.append(f"{gerbers[layer]}: draws nothing")
        elif i["bbox"][0] < box[0] - 1e-6 or i["bbox"][1] < box[1] - 1e-6 or i["bbox"][2] > box[2] + 1e-6 or i["bbox"][3] > box[3] + 1e-6:
            bad.append(f"{gerbers[layer]}: extent {i['bbox']} outside the outline {box}")
    txt = open(os.path.join(out, gerbers["Edge.Cuts"])).read()
    drawn = {(round(int(a) / 1e6, 4), round(int(b) / 1e6, 4)) for a, b in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]\*", txt)}
    corners = {(round(x, 4), round(-y, 4)) for x, y in g["outline"][0]}
    if drawn != corners or len(g["outline"]) != 1 or g["slots"]:
        bad.append(f"outline Gerber corners {sorted(drawn)} are not the board's {sorted(corners)}")

    # ---- drill files against vias, pads and screw holes
    holes = {}
    for k in drills:
        tools, _ = J.read_drill(os.path.join(out, drills[k]))
        holes[k] = [(d, x, y) for d, _, h in tools for x, y in h]
    pads = [p for p in g["pads"] if p["drill"]]
    oval = [p for p in pads if abs(p["drill"][0] - p["drill"][1]) > 1e-6]
    want = {"PTH": [(v["drill"], v["x"], -v["y"]) for v in g["vias"]] + [(p["drill"][0], p["x"], -p["y"]) for p in pads if p["kind"] == "pth" and p not in oval],
            "NPTH": [(p["drill"][0], p["x"], -p["y"]) for p in pads if p["kind"] == "npth"]}
    for k in drills:
        a, b = J.unmatched(holes[k], want[k])
        if a or b or len(holes[k]) != len(want[k]):
            bad.append(f"{k} drill file: {len(holes[k])} holes, board {len(want[k])}, differences {(a + b)[:4]}")
    slots = slots_of(os.path.join(out, drills["PTH"]))
    for p in oval:
        if not any(abs(s[0] - min(p["drill"])) < 1e-3 and abs(s[3] - max(p["drill"])) < 2e-3 and math.hypot(s[1] - p["x"], s[2] + p["y"]) < 2e-3 for s in slots):
            bad.append(f"slot of {p['ref']}.{p['num']} is not in the drill file")
    if len(slots) != len(oval):
        bad.append(f"{len(slots)} slots in the drill file, {len(oval)} on the board")

    with zipfile.ZipFile(os.path.join(out, NAME + "_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in [gerbers[l] for l, _, _ in J.LAYERS] + list(drills.values()):
            zi = zipfile.ZipInfo(f, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type, zi.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(zi, open(os.path.join(out, f), "rb").read())

    # ---- parts: every footprint once in BOM.csv and the other way round
    fps = {f["ref"]: f for f in g["fps"]}
    parts = {}
    for r in csv.DictReader(open(BOM_IN)):
        refs = r["refs"].split()
        if len(refs) != int(r["qty"]):
            bad.append(f"BOM.csv: quantity of {r['refs']}")
        for ref in refs:
            if ref in parts:
                bad.append(f"{ref} twice in BOM.csv")
            parts[ref] = r
    if set(fps) - set(parts) != BOARD_ONLY or set(parts) - set(fps):
        bad.append(f"board and BOM.csv differ: {sorted(set(fps) ^ set(parts))}")
    tht = {p["ref"] for p in g["pads"] if p["kind"] == "pth"}
    if tht != BY_HAND:
        bad.append(f"through-hole parts {sorted(tht)} are not the by-hand list")
    if {r for r in parts if fps[r]["dnp"] or parts[r]["status"] == "dnp"} != UNFITTED:
        bad.append("unfitted parts of the board, BOM.csv and this script differ")
    place = sorted((r for r in parts if r not in BY_HAND | UNFITTED and parts[r]["status"] != "none"), key=J.refkey)
    cols = collections.defaultdict(list)
    for p in g["pads"]:
        if p["num"]:
            cols[p["ref"]].append(p)
    centre, moved, cpl, src = {}, [], [], {}
    for ref in place:
        f, p = fps[ref], parts[ref]
        if p["footprint"] != f["fpid"]:
            bad.append(f"{ref}: footprint {f['fpid']} on the board, {p['footprint']} in BOM.csv")
        if not p["lcsc"] and ref not in SUPPLIED:
            bad.append(f"{ref}: no JLC number")
        side = "B.Cu" if f["bottom"] else "F.Cu"
        pts = [q for a in cols[ref] for ring, _ in a["shapes"][side] for q in ring]
        xs, ys = [q[0] for q in pts], [-q[1] for q in pts]
        cx, cy = centre[ref] = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        x, y = f["x"], -f["y"]
        if math.hypot(cx - x, cy - y) > 0.05:                                           # as on 5.2: centre of the pads
            moved.append(f"{ref} {math.hypot(cx - x, cy - y):.2f} mm")
            x, y = cx, cy
        fix, src[ref] = rotation(f["fpid"], p["lcsc"])
        cpl.append((ref, J.fmt(x), J.fmt(y), "Bottom" if f["bottom"] else "Top", J.fmt(J.cpl_rotation(f["rot"], f["bottom"], fix) % 360)))
    # two-pad chips: the CPL position is the middle of the pad flashes in the copper Gerber
    chips = 0
    for ref, x, y, side, _ in cpl:
        if re.match(r"^[RCL]_\d{4}_", fps[ref]["fpid"].split(":")[1]):
            fl = [q for (r, _), v in info["B.Cu" if side == "Bottom" else "F.Cu"]["flashes"].items() if r == ref for q in v]
            if len(fl) != 2 or math.hypot(sum(q[0] for q in fl) / 2 - float(x), sum(q[1] for q in fl) / 2 - float(y)) > 0.002:
                bad.append(f"{ref}: CPL position is not on its Gerber pads")
            chips += 1
    def write_cpl(name, rows):
        with open(os.path.join(out, NAME + name), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            w.writerows(rows)
    write_cpl("_cpl.csv", cpl)
    lines = collections.defaultdict(list)
    for ref in place:
        lines[parts[ref]["lcsc"] or SUPPLIED[ref]].append(ref)
    with open(os.path.join(out, NAME + "_bom.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for key, refs in lines.items():
            if len({(parts[r]["mpn"], parts[r]["footprint"]) for r in refs}) != 1:
                bad.append(f"{key}: different part or footprint within one line: {refs}")
            w.writerow([parts[refs[0]]["mpn"], ",".join(refs), parts[refs[0]]["footprint"].split(":")[1], parts[refs[0]]["lcsc"]])
    # the same board with the 5 V sensor
    p5 = {r: (parts[r]["mpn"], parts[r]["footprint"].split(":")[1], parts[r]["lcsc"]) for r in place}
    c5 = {c[0]: c for c in cpl}
    for ref, new in SENSOR_5V.items():
        if new is None:
            del p5[ref], c5[ref]
            continue
        p5[ref] = (new[2], parts[ref]["footprint"].split(":")[1], new[1])
        if ref not in c5:
            f = fps[ref]
            c5[ref] = (ref, J.fmt(f["x"]), J.fmt(-f["y"]), "Bottom" if f["bottom"] else "Top", J.fmt(J.cpl_rotation(f["rot"], f["bottom"], rotation(f["fpid"], new[1])[0]) % 360))
    lines5 = collections.defaultdict(list)
    for ref in sorted(p5, key=J.refkey):
        lines5[p5[ref]].append(ref)
    with open(os.path.join(out, NAME + "_bom_5V_sensor.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writerows([m, ",".join(refs), f, l] for (m, f, l), refs in lines5.items())
    write_cpl("_cpl_5V_sensor.csv", [c5[r] for r in sorted(c5, key=J.refkey)])
    if set(p5) != set(c5) or len(p5) != len(place) + 1:
        bad.append("5 V sensor: BOM and CPL differ")

    # ---- rotation check list
    rows, small = [], 0
    for ref, _x, _y, side, rot in cpl:
        name = fps[ref]["fpid"].split(":")[1]
        if re.match(r"^[RCL]_\d{4}_", name):
            small += 1
            continue
        what, num = J.polarity_pad(name, cols[ref])
        ps = [p for p in cols[ref] if p["num"] == num]
        dx = sum(p["x"] for p in ps) / len(ps) - centre[ref][0]
        dy = -sum(p["y"] for p in ps) / len(ps) - centre[ref][1]
        if side == "Bottom":
            dx = -dx                                                                    # seen from below: left and right change places
        where = {"north": "top", "south": "bottom", "east": "right", "west": "left"}
        pos = " ".join(where[w] for w in J.compass(dx, dy).split("-"))
        if name.startswith("EPC2019"):                                                  # nearly symmetrical: name the corner
            pos = ("top " if dy > 0 else "bottom ") + ("right" if dx > 0 else "left") + " corner"
        lcsc = parts[ref]["lcsc"]
        rows.append((ref, parts[ref]["mpn"], side, rot, f"{what}: **{pos}**", src[ref], "yes" if lcsc in SEEN_ON_5_2 else "", "[ ]"))
    unknown = [r[0] for r in rows if "none" == r[5]]
    with open(os.path.join(out, "ROTATION_CHECK.md"), "w") as fh:
        fh.write("# Parts to check in JLC's placement preview\n\nWritten by `tools/pfc/fab.py`. Tick every row before paying. Positions are as seen in the preview of that side: "
                 "the bottom view is from below (left and right swapped against the top view).\n\n"
                 f"**Look first at {', '.join(unknown)}:** for these packages no correction is known, so the rotation is a guess of 0. A part turned by 180° would destroy the board at the first start.\n\n"
                 + J.md_table(["Part", "Type", "Side", "Rotation in the CPL", "Must be at", "Correction from", "Seen right on 5.2", "Checked"], rows)
                 + f"\n\nThe other {small} parts are resistors and ceramic capacitors without polarity.\n")

    # ---- assembly drawings: KiCad's Fab layer cannot be read at this density, so one name per part and pin 1 in red
    pin1 = {r[0] for r in rows}
    for side, bottom in (("top", False), ("bottom", True)):
        draw(os.path.join(out, f"{NAME}-assembly_{side}.pdf"), side, g, fps, parts, cols, pin1, bottom)

    # ---- limits of JLC
    via = min(m["vias"])
    limits = [("Track", m["track_min"], 0.09), ("Copper gap", min(v[0] for v in m["space"].values()), 0.09), ("Drill", m["drill_min"], 0.15),
              ("Ring of a via", round(m["via_ring_min"][0], 3), 0.05), ("Ring of a pin", m["pad_ring_min"][0], 0.15), ("Copper to board edge", m["edge_min"][0], 0.20)]
    for n, v, lim in limits:
        if v < lim - 1e-9:
            bad.append(f"{n} {v} mm is below JLC's {lim} mm")

    # ---- README
    n_side = collections.Counter(c[3] for c in cpl)
    short, cost, n_ext = [], 0.0, 0
    for key, refs in lines.items():
        s = (stock or {}).get("parts", {}).get(key)
        if s:
            cost += s["price"] * len(refs)
            n_ext += not s["basic"]
            if s["stock"] < 2 * BOARDS * len(refs):
                short.append(f"{parts[refs[0]]['mpn']} ({key}): {s['stock']} at JLC, {BOARDS * len(refs)} needed for {BOARDS} boards")
        elif stock and refs[0] not in SUPPLIED:
            bad.append(f"no stock found for {key}")
    near = []
    for c in cpl:
        b = fps[c[0]]["crt"]
        if b and min(b[0] - x0, b[1] - y0, x1 - b[2], y1 - b[3]) < 2.5:
            near.append(c[0])
    pcb_remark = ("6-layer board, please use stackup JLC06161H-3313 (1.6 mm, outer 1 oz, inner 0.5 oz): the 0.1 mm prepreg under the outer layers is needed. "
                  "Layer order GTL = L1 (top), G1, G2, G3, G4, GBL = L6 (bottom). No silkscreen is intended, please add no marking and no order number. "
                  "Vias in pads are intended: epoxy filled and capped. The solder mask openings of the 6 small FETs (Q11 Q12 Q21 Q22 Q31 Q32, bottom) are smaller than the copper on purpose "
                  "(solder mask defined pads): please do not enlarge them. The two 4.83 x 1.54 mm slots are plated.")
    pcba_remark = (f"Standard assembly on both sides: top {n_side['Top']}, bottom {n_side['Bottom']} parts. No silkscreen, so no pin 1 marks: orientation from the CPL and the production file, which we confirm. "
                   "Please add rails and fiducials. Q11 Q12 Q21 Q22 Q31 Q32 (EPC2019) are bare chip-scale GaN dies, 2.77 x 0.95 mm, with 0.23 mm solder bars: 0.1 mm stencil, fine solder powder (type 4 or finer), "
                   "no pressure on the die, and X-ray of these six and of PS11 PS21 PS22 PS31 PS32. "
                   "Do not place: " + " ".join(sorted(BY_HAND | UNFITTED, key=J.refkey)) + ".")
    h = [r for r in csv.DictReader(open(BOM_IN)) if set(r["refs"].split()) & BY_HAND]
    readme = f"""# PFC plug-in board: files for JLCPCB

Written by `python3 tools/pfc/fab.py` from `kicad_pfc/pfc_plugin.kicad_pcb` and `kicad_pfc/BOM.csv`; do not edit by hand. `--check` tells whether they are up to date.

## Upload

| Where | File |
|---|---|
| PCB order | `{NAME}_gerbers.zip` ({len(J.LAYERS)} Gerbers, 2 drill files) |
| Assembly, BOM | `{NAME}_bom.csv` ({len(lines)} lines) |
| Assembly, placement | `{NAME}_cpl.csv` ({len(cpl)} parts: top {n_side['Top']}, bottom {n_side['Bottom']}) |

**With the 5 V current sensor** upload `{NAME}_bom_5V_sensor.csv` and `{NAME}_cpl_5V_sensor.csv` instead, always both, and take the text "Do not place" from the section on the sensor below. The Gerbers are the same.

Then go through `ROTATION_CHECK.md` in the preview. The drawings `{NAME}-assembly_top.pdf` and `-assembly_bottom.pdf` show where each part is.

## Choose on the order page

| Setting | Value |
|---|---|
| Layers, size, thickness | 6 layers, {m['size'][0]:.1f} x {m['size'][1]:.1f} mm, 1.6 mm |
| Stack-up | **JLC06161H-3313** (0.1 mm under the outer layers; the 7628 type would raise the loop inductance of the GaN cells from about 1.3 to 2 nH) |
| Copper | outer 1 oz, inner 0.5 oz |
| Finish | ENIG |
| Silkscreen | none; remove the order number |
| Vias | epoxy filled and capped (vias in pads) |
| Smallest hole | {m['drill_min']} mm |
| Assembly | standard, both sides, rails and fiducials added by JLCPCB ({len(near)} parts are less than 2.5 mm from the edge) |
| Confirm production file | yes, for the board and for the placement |

Remark for the PCB:

```text
{pcb_remark}
```

Remark for the assembly:

```text
{pcba_remark}
```

## Parts to arrange before ordering

- **UCC33420RAQR, {len(SUPPLIED)} per board** (PS11 PS21 PS22 PS31 PS32): not in JLC's stock. The BOM line has no JLC number. Get them into your JLC parts library first (their global sourcing, or send your own) and choose them on the BOM page.
- **Current sensor U1, 1 per board:** ACS733KLATR-20AB-T (C22383843, 3.3 V, the files without a suffix) or, if that cannot be had, {SENSOR_NAME} (5 V, the files `_5V_sensor`). See the next section.
"""
    if stock:
        readme += f"- Stock on {stock['date']}, short for two orders of {BOARDS} boards: " + ("; ".join(short) if short else "nothing") + ".\n"
        readme += f"- JLC parts per board about ${cost:.0f} without the UCC33420, inductor, connectors, assembly and part-loading fees ({n_ext} of the lines are extended parts).\n"
    readme += f"""
## The two current sensors

{J.md_table(['Part', 'ACS733KLATR-20AB-T (3.3 V)', SENSOR_NAME + ' (5 V)'], [(r, parts[r]['value'] if parts[r]['status'] != 'dnp' else 'not fitted', x[0] if x else 'not fitted') for r, x in SENSOR_5V.items()])}

- **Never fit R7 and R8 together:** they would connect 5 V to 3.3 V.
- With the 5 V sensor the remark for the assembly must say: "Do not place: {' '.join(sorted(BY_HAND | (UNFITTED - set(SENSOR_5V)) | {'R7'}, key=J.refkey))}."
- The scale is the same (66 mV/A, 1.65 V at 0 A). The current limit is 6 A instead of 7 A, because the 5 V sensor answers later (0.45 µs instead of 0.2 µs).
"""
    readme += f"""
## Fitted by hand

{J.md_table(['Part', 'Type', 'Side', 'Note'], [(r['refs'], r['mpn'], 'top', r['note']) for r in h])}

- Solder L1 last. Trim its pins on the bottom side: they stick out 1.7 mm into the 4 mm gap to the plate.
- H1, H2: two **M3 x 10 cheese-head screws made of PEEK**, head 5.5 mm (Essentra 20834456, DigiKey 145-20834456-ND). Board 1.6 mm and gap 4.0 mm leave 4.4 mm of thread for the nut in the plate. No metal screws: live copper starts 0.25 mm from the holes.
- Not fitted: {' '.join(sorted(UNFITTED, key=J.refkey))}. Test pads TP1 to TP12 carry nothing.

## Measured on the board

{J.md_table(['Smallest', 'Board, mm', 'JLC limit, mm'], limits)}

Checked while writing: layers and outline of the Gerbers, {len(holes['PTH'])} plated holes, {len(slots)} plated slots and {len(holes['NPTH'])} screw holes against the board, every part of the board once in the BOM, {chips} chip parts on their Gerber pads.
Placed at the centre of their pads instead of the footprint origin: {', '.join(moved) if moved else 'none'}.
"""
    open(os.path.join(out, "README.md"), "w").write(readme)
    if stock:
        json.dump(stock, open(os.path.join(out, "stock.json"), "w"), indent=0)
    return bad, f"{len(cpl)} parts in {len(lines)} lines, top {n_side['Top']}, bottom {n_side['Bottom']}; short: {short or 'nothing'}; parts ${cost:.0f}; limits {limits}; moved {moved}; smallest via {via}"


def main():
    for d in (os.path.dirname(PCB),):
        if os.path.exists(os.path.join(d, "~" + NAME + ".kicad_pcb.lck")):
            sys.exit("fab: the board is open in KiCad")
    old = json.load(open(STOCK)) if os.path.exists(STOCK) else None
    if "--stock" in sys.argv:
        old = stock_today(sorted({r["lcsc"] for r in csv.DictReader(open(BOM_IN)) if r["lcsc"] and r["status"] != "dnp"}))
    with tempfile.TemporaryDirectory() as tmp:
        bad, text = generate(tmp, old)
        for b in bad:
            print("fab: ERROR " + b)
        if bad:
            return 1
        if "--check" in sys.argv:
            new, have = J.content(tmp), J.content(OUT)
            diff = sorted(f for f in set(new) | set(have) if new.get(f) != have.get(f))
            print("fab: out of date: " + ", ".join(diff) if diff else f"fab: kicad_pfc/fab/ up to date ({len(os.listdir(OUT))} files)")
            return bool(diff)
        shutil.rmtree(OUT, ignore_errors=True)
        shutil.copytree(tmp, OUT)
    print("fab: " + text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
