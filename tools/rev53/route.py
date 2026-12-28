"""5 V and 15 V to J15 and the piece of the 1.65 V line that ran over the pads of the old shunt amplifiers, called by build_board.py after
signals.py. Router: tools/pfc/maze.cpp, compiled with the spacing of this board. Spacings to other nets are those of the net classes, so the
1.2 mm (outer) and 0.5 mm (inner) to the high-voltage nets hold by construction."""
import collections
import hashlib
import json
import math
import os
import subprocess

import pcbnew
from pcbnew import FromMM, ToMM as T

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
X0, Y0, W, H = -6.0, -40.001, 55.0, 46.0                     # window of the router; Y0 puts the middle between two rows of J2 on the grid
GRID, WIDTHS, VIA_COST, ITERATIONS, STARTS = 0.05, [0.15, 0.4, 0.12], 7.0, 14, 4
SUPPLY = {"5V": (29.55, -30.6), "15V": (10.7, -34.8), "+1V65_BIAS": (28.32, 4.57)}         # where the supplies are fetched: vias of 5.2
COST = [1.2, 9, 1.0, 1.2, 9, 1.5]                             # F In1 In2 In3 In4 B
HOLES = {"H4": 4.95, "H7": 5.05, "H9": 5.05}                             # free radius round the mounting holes (.kicad_dru)
KEEPOUT = [("B", 1.2, -21.4, 14.4, -11.0)]                   # GND return from J13 to C73 on the bottom stays whole
NAME = ["F", "In1", "In2", "In3", "In4", "B"]


def run(b, nets, pad_net, track, via, work):
    pro = json.load(open(os.path.join(ROOT, "kicad_5_3", "tube_psu_5_3.kicad_pro")))
    cls = {p["pattern"]: p["netclass"] for p in pro["net_settings"]["netclass_patterns"]}
    ids = {n: i + 1 for i, n in enumerate(sorted(nets))}
    lay = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
    exe = os.path.join(work, "maze53")
    src = open(os.path.join(ROOT, "tools", "pfc", "maze.cpp")).read()
    assert src.count("CL = 0.132, VR = 0.2, VH = 0.1") == 1
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    code = src.replace("CL = 0.132, VR = 0.2, VH = 0.1", "CL = 0.204, VR = 0.225, VH = 0.15")                # 0.45 / 0.3 mm vias
    if not os.path.exists(exe) or not os.path.exists(exe + ".cpp") or open(exe + ".cpp").read() != code:
        open(exe + ".cpp", "w").write(code)
        subprocess.run(["/usr/bin/g++", "-O3", "-march=native", "-std=c++17", "-fopenmp", "-o", exe, exe + ".cpp"], check=True, env=env)
    env["OMP_NUM_THREADS"] = "1"

    def need(n):
        c = cls.get(n, "SIGNAL")
        if c.startswith("HV"):
            return [1.21, .51, .51, .51, .51, 1.21]
        if c not in ("SIGNAL", "PRIMARY_LV"):
            return [8.3] * 6                                                                            # other isolation domains: not in this window
        return [.21] * 6

    def outline(item, layer):
        s = pcbnew.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(s, layer, 0, FromMM(.005), pcbnew.ERROR_OUTSIDE)
        o = s.Outline(0)
        return [(T(o.CPoint(i).x) - X0, T(o.CPoint(i).y) - Y0) for i in range(o.PointCount())]

    b.BuildConnectivity()
    pins = collections.defaultdict(list)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSizeX():
                pins[p.GetNetname()].append(p)

    def once(todo, stage):
        shapes, holes, mine = [], [], collections.defaultdict(list)

        def add(n, kind, layers, d, poly):
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            if max(xs) < -2 or min(xs) > W + 2 or max(ys) < -2 or min(ys) > H + 2:
                return
            shapes.append((ids.get(n, -1), kind, sum(1 << i for i in layers), d, poly))
            if n in todo:
                at = (sum(xs) / len(xs) + X0, sum(ys) / len(ys) + Y0)
                if n not in SUPPLY or at[0] < 6 or n == "+1V65_BIAS" and min(abs(at[0] - x) + abs(at[1] - y) for x, y in ((26.82, -23.3), (27.9, -26.15))) < .2 or abs(at[0] - SUPPLY[n][0]) + abs(at[1] - SUPPLY[n][1]) < .4:
                    mine[n].append(len(shapes) - 1)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                n, on = p.GetNetname(), [i for i in range(6) if p.IsOnLayer(lay[i])]
                if on and p.GetDrillSizeX() and n not in todo:                                          # inner layers: a ring only where the pin is connected
                    bare = [i for i in on if 0 < i < 5 and not p.FlashLayer(lay[i])]
                    add(n, 0, [i for i in on if i not in bare], need(n), outline(p, lay[on[0]]))
                    q, r = p.GetPosition(), T(p.GetDrillSizeX()) / 2
                    if bare and p.GetDrillSizeX() == p.GetDrillSizeY():
                        add(n, 0, bare, [max(.2, d) if d > .3 else .2 for d in need(n)], [(T(q.x) - X0 + r * math.cos(k * math.pi / 16) * 1.0048, T(q.y) - Y0 + r * math.sin(k * math.pi / 16) * 1.0048) for k in range(32)])
                    elif bare:
                        add(n, 0, bare, need(n), outline(p, lay[on[0]]))
                elif on:
                    add(n, 0, on, need(n), outline(p, lay[on[0]]))
                if p.GetDrillSizeX():
                    holes.append((T(p.GetPosition().x) - X0, T(p.GetPosition().y) - Y0, T(max(p.GetDrillSizeX(), p.GetDrillSizeY())) / 2))
            if fp.GetReference() in HOLES:

                x, y, r = T(fp.GetPosition().x) - X0, T(fp.GetPosition().y) - Y0, HOLES[fp.GetReference()]
                shapes.append((-1, 3, 63, [0] * 6, [(x + r * math.cos(k * math.pi / 24), y + r * math.sin(k * math.pi / 24)) for k in range(48)]))
        for t in b.GetTracks():
            n = t.GetNetname()
            if t.Type() == pcbnew.PCB_VIA_T:
                q = t.GetPosition()
                holes.append((T(q.x) - X0, T(q.y) - Y0, T(t.GetDrillValue()) / 2))
                add(n, 0, range(6), need(n), outline(t, lay[0]))
            else:
                add(n, 0, [lay.index(t.GetLayer())], need(n), outline(t, t.GetLayer()))
        for z in b.Zones():
            if z.GetIsRuleArea():
                continue
            n, i, o = z.GetNetname(), lay.index(z.GetFirstLayer()), z.Outline().Outline(0)
            hv = cls.get(n, "").startswith("HV")
            poly = [(T(o.CPoint(k).x) - X0, T(o.CPoint(k).y) - Y0) for k in range(o.PointCount())]
            shapes.append((ids[n], 0 if hv else 2 if i in (0, 5) else 1, 1 << i, [max(d, .21) for d in need(n)], poly))
        for l, x0, y0, x1, y1 in KEEPOUT:
            shapes.append((-1, 1, 1 << NAME.index(l), [0] * 6, [(x - X0, y - Y0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]))
        # KiCad keeps items in the order of random ids: sort, so that the same board gives the same result
        order = sorted(range(len(shapes)), key=lambda i: shapes[i])
        place = {o: k for k, o in enumerate(order)}
        problem = os.path.join(work, f"maze_{stage}.in")
        with open(problem, "w") as f:
            print(len(WIDTHS), *WIDTHS, VIA_COST, ITERATIONS, len(shapes), file=f)
            for i in order:
                n, kind, ls, d, poly = shapes[i]
                print(n, kind, ls, *d, len(poly), *(f"{x:.4f}" for p in poly for x in p), file=f)
            print(len(holes), file=f)
            for h in sorted(holes):
                print(0, *(f"{x:.4f}" for x in h), file=f)
            print(len(todo), file=f)
            for n in todo:
                t = sorted(place[i] for i in mine[n])
                print(ids[n], 0 if n == "+1V65_BIAS" else 1 if n in SUPPLY else 2, *COST, len(t), *t, file=f)
        key, kept = hashlib.sha256((open(problem).read() + code).encode()).hexdigest() + f" {STARTS}", problem + ".kept"
        if os.path.exists(kept) and open(kept).readline().strip() == key:                               # same problem, same router: same result
            outs = open(kept).read().split("\n")[1:]
        else:
            jobs = [subprocess.Popen([exe, problem, f"{problem}.out{k}", str(k)], env=env, stdout=subprocess.PIPE, text=True) for k in range(STARTS)]
            outs = [j.communicate()[0].strip() for j in jobs]
            assert not any(j.returncode for j in jobs)
            open(kept, "w").write("\n".join([key] + outs))
        rank = lambda k: (int(outs[k].split()[0]), int(outs[k].split()[2]), float(outs[k].split()[5]) + 3 * int(outs[k].split()[7]))  # noqa: E731
        best = min(range(STARTS), key=rank)
        back = {i: n for n, i in ids.items()}
        print(stage + ":", " ".join(back[int(w[1:])] if w[0] == "#" else w for w in outs[best].split()), f"(start {best} of {STARTS})")
        seen = set()
        for line in open(f"{problem}.out{best}"):
            q = line.split()
            n, w = back[int(q[0])], float(q[1])
            c = [tuple(map(int, q[3 + 3 * i:6 + 3 * i])) for i in range(int(q[2]))]
            at = lambda p: (p[1] * GRID + X0, p[2] * GRID + Y0)  # noqa: E731
            for p in {c[0], c[-1]}:                                                                     # to the middle of a pin: only then its inner ring is there
                for q in pins[n]:
                    if q.HitTest(pcbnew.VECTOR2I(FromMM(at(p)[0]), FromMM(at(p)[1]))) and 0 < p[0] < 5:
                        track(n, lay[p[0]], w, at(p), (T(q.GetPosition().x), T(q.GetPosition().y)))
            start = 0
            for i in range(1, len(c)):
                step = tuple(y - x for x, y in zip(c[i - 1], c[i]))
                if step[0]:
                    if (n, c[i][1:]) not in seen:
                        via(n, at(c[i]), d=.45, h=.3)
                    seen.add((n, c[i][1:]))
                    start = i
                elif i == len(c) - 1 or tuple(y - x for x, y in zip(c[i], c[i + 1])) != step:
                    track(n, lay[c[i][0]], w, at(c[start]), at(c[i]))
                    start = i

    once(list(SUPPLY), "supply")
