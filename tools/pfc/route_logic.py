"""Measurement, protection, 3.3 V and 15 V of the PFC plug-in board, called by route_power.py after route_signals.py.

By hand: the measuring chains on high voltage, the feed to R521, the 3.3 V plane and the shield under the switch node.
By maze.cpp: every low-voltage net that is still open. It gets the spacing table of place_check.need(), so tracks keep 2.5 mm (outer)
or 0.5 mm (inner) from the high-voltage nets, and may not enter the switching cells."""
import collections
import hashlib
import os
import subprocess

import pcbnew
import place_check as pc

GRID, CLEAR, PLY_GAP = 0.05, 0.13, 0.32
WIDTHS = [0.15, 0.25, 0.12]                                  # signals, supplies, comparator U62
NARROW = {("U62", "2"), ("U62", "3")}
POWER = ("+3V3", "15V", "5V", "GND")
LAYER_COST = [1.0, 1.3, 1.6, 1.3, 1.6, 1.0]                  # F In1 In2 In3 In4 B
SENSITIVE = {("U51", "3"), ("U51", "2"), ("U51", "5"), ("U51", "6"), ("U52", "3"), ("U1", "12"), ("R6", "1")}          # inputs of the measuring amplifiers, current sensor
SENSITIVE_COST = [2.0, 4.0, 4.0, 1.0, 4.0, 2.0]              # on In3 they lie between the 5 V / 3.3 V plane (In2) and GND (In4)
VIA_COST, ITERATIONS, STARTS = 1.2, 36, 12
if os.environ.get("PFC_QUICK"):                               # trial runs; never used by build_board.sh
    ITERATIONS, STARTS = 14, 6
KEEPOUT = [  # (layers, u0, v0, u1, v1): switching cells with their gate circuits; the PWM lanes on In3; under the switch node above the shield
    ("F In1 In2 In3 B", 12.2, 15.6, 36.3, 40.2), ("In3", 12.2, 14.9, 36.6, 15.6), ("In3", 12.2, 40.2, 36.3, 40.6), ("In3", 13.9, 10.5, 16.0, 15.0), ("In3", 13.9, 40.6, 16.0, 44.7), ("In1", 38.5, 29.5, 54.2, 45.0),
    ("F", 24.2, 10.2, 29.0, 15.6), ("F", 31.4, 10.2, 36.2, 15.6),          # under the isolated supplies PS22 and PS32
    ("F In1 B", 36.3, 24.5, 39.0, 36.2),                      # the switch node leaves the cell here: only In3 between the planes
    ("F In1", 19.7, 7.6, 21.3, 10.7), ("F In1", 19.2, 8.5, 22.2, 9.7),            # thermal spokes of J3 pin 2 (GND): no vias
    ("F In1", 17.2, 7.7, 18.65, 10.6), ("F In1", 16.6, 8.5, 19.2, 9.7),           # the same for pin 1
    ("In1 In3", 39.3, 5.7, 45.6, 12.9), ("In1 In3", 39.3, 12.9, 43.4, 27.2), ("In1 In3", 43.4, 18.6, 45.9, 27.2)]         # mains and sensor


def by_hand(m):
    track, zone, F, I2, B = m.track, m.zone, m.F, m.I2, m.B
    pos = lambda ref, pin: (pcbnew.ToMM(m.PADS[ref, pin].GetPosition().x) - 100, 100 - pcbnew.ToMM(m.PADS[ref, pin].GetPosition().y))  # noqa: E731
    for i in (501, 502, 504, 505, 511, 512, 514, 515, 521, 522):
        p, q = (f"R{i}", "2"), (f"R{i + 1}", "1")
        track(m.net(*p), B if i > 520 else F, .25, pos(*p), pos(*q))
    track("DC+", B, .3, (9.68, 9.08), (8.6, 6.9), (1.75, 6.9), (1.24, 6.4), (1.24, 4.8))
    V5, small, I3 = m.net("J5", "15"), dict(d=.4, h=.2), m.I3
    # DRV_DIS out of the input side of the slow-leg driver (AC2 planes underneath: no place for the router)
    DIS = m.net("DRV41", "5")
    track(DIS, F, .15, (6.23, 18.4), (5.9, 18.05), (5.4, 18.05), (5.22, 17.87), (5.22, 16.65), (5.1, 16.53), (4.52, 16.53), (4.4, 16.41), (4.4, 14.62), (4.52, 14.5), (6.5, 14.5))
    m.via(DIS, (6.5, 14.5), **small)
    m.via("GND", (5.3, 14.95), **small)
    # flying-capacitor voltages, 6.7 kOhm: past the switch node between the 5 V plane and GND
    track(m.net("U51", "3"), I3, .15, (36.95, 41.0), (36.95, 16.2))
    track(m.net("U51", "5"), I3, .15, (37.25, 41.0), (37.25, 16.2))
    # 3.3 V regulator under the switch node: 5 V round its left side, GND under it
    m.via(V5, (39.0, 27.7), (42.7, 29.85), **small)
    track(V5, B, .25, (39.0, 27.7), (39.15, 27.85), (39.15, 33.3), (39.3, 33.45), (40.2, 33.45))
    track(V5, B, .25, (39.15, 31.45), (40.2, 31.5))
    track(V5, B, .3, (42.7, 29.85), (42.7, 30.33))
    track("GND", B, .25, (40.2, 32.5), (41.15, 32.5), (41.35, 32.3), (41.35, 31.05), (41.1, 30.8), (40.4, 30.8), (40.01, 30.4))
    m.via("GND", (40.6, 28.7), **small)
    track("GND", B, .3, (40.6, 28.7), (40.01, 29.29), (40.01, 30.06))
    zone(m.net("U67", "5"), I2, [(15.4, .9), (15.4, 8.0), (22.5, 8.0), (22.5, 5.3), (46.2, 5.3), (46.2, 28.7), (44.5, 28.7), (44.5, 31.3), (51.2, 31.3), (51.2, 29.8),
                                (53.8, 29.8), (53.8, 10.8), (49.6, 10.8), (49.6, .9)], 0, "3.3 V")
    zone("GND", I2, [(39.7, 30.5), (44.1, 30.5), (44.1, 31.7), (51.6, 31.7), (51.6, 30.2), (53.8, 30.2), (53.8, 43.0), (39.7, 43.0)], 0, "GND shield under the switch node")


def run(m, work):
    by_hand(m)
    b, T = m.b, pcbnew.ToMM
    lay = [m.LAY[n] for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")]
    name = ["F", "In1", "In2", "In3", "In4", "B"]
    mod = type("Mod", (), {"NETS": m.NETS})
    ids = {n: i + 1 for i, n in enumerate(sorted(m.NETS))}
    grp = {n: pc.group(n, mod) for n in m.NETS}
    short = lambda n: n.split("/")[-1]  # noqa: E731
    shapes, holes = [], []

    def need(n):
        d = pc.need("sig", grp[n]) if grp.get(n) else 0
        return [max(CLEAR, d if i in (0, 5) else min(d, .5)) for i in range(6)]

    def add(n, kind, layers, d, poly):
        shapes.append((ids.get(n, -1), kind, sum(1 << i for i in layers), d, poly))
        return len(shapes) - 1

    def outline(item, layer):
        s = pcbnew.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(s, layer, 0, pcbnew.FromMM(.005), pcbnew.ERROR_OUTSIDE)
        o = s.Outline(0)
        return [(T(o.CPoint(i).x) - 100, 100 - T(o.CPoint(i).y)) for i in range(o.PointCount())]

    mine = collections.defaultdict(list)
    thin = {0: 1, 1: 0, 2: 3, 3: 2, 4: 5, 5: 4}                                                       # one 0.1 mm ply apart: no logic over or under high voltage

    def beside(n, i, poly):
        if n and grp.get(n) and pc.need("sig", grp[n]) >= 1.0:
            shapes.append((-1, 0, 1 << thin[i], [PLY_GAP] * 6, poly))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n, on = p.GetNetname(), [i for i in range(6) if p.IsOnLayer(lay[i])]
            for i in on if not p.GetDrillSizeX() else ():
                beside(n, i, outline(p, lay[i]))
            if on:
                free = [pc.FLOAT_OUT, *[pc.FLOAT_IN] * 4, pc.FLOAT_OUT] if fp.GetReference() == "L1" else [pc.HOLE_GAP + .02] * 6
                mine[n].append(add(n, 0, on, need(n) if n else free, outline(p, lay[on[0]])))
            if p.GetDrillSizeX():
                q = p.GetPosition()
                holes.append((T(q.x) - 100, 100 - T(q.y), T(max(p.GetDrillSizeX(), p.GetDrillSizeY())) / 2))
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            holes.append((T(q.x) - 100, 100 - T(q.y), T(t.GetDrillValue()) / 2))
            mine[n].append(add(n, 0, range(6), need(n), outline(t, lay[0])))
        else:
            i = lay.index(t.GetLayer())
            mine[n].append(add(n, 0, [i], need(n), outline(t, lay[i])))
            beside(n, i, outline(t, lay[i]))
    for z in b.Zones():
        n, o, i = z.GetNetname(), z.Outline().Outline(0), lay.index(z.GetFirstLayer())
        poly = [(T(o.CPoint(k).x) - 100, 100 - T(o.CPoint(k).y)) for k in range(o.PointCount())]
        low = grp[n] in ("sig", "GND")
        beside(n, i, poly)
        k = add(n, 0 if not low else 2 if name[i] == "In1" or i in (0, 5) and z.GetAssignedPriority() == 0 else 1, [i], [max(d, .2) for d in need(n)], poly)
        if low and name[i] != "In1":
            mine[n].append(k)
    for l, u0, v0, u1, v1 in KEEPOUT:
        shapes.append((-1, 3 if l.startswith("F") else 1, sum(1 << name.index(x) for x in l.split()), [0] * 6, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            shapes.append((-1, 4, 63, [.26] * 6, [(T(q.x) - 100, 100 - T(q.y)) for q in (d.GetStart(), d.GetEnd())]))
    nets = [n for n in m.NETS if grp[n] == "sig" and len(m.NETS[n]) > 1 or short(n) == "GND"]
    nets = [n for n in nets if not (n.startswith("Net-(DRV"))]
    nets.sort(key=lambda n: (short(n) in POWER, len(m.NETS[n]), n))
    order = sorted(range(len(shapes)), key=lambda i: shapes[i])                                        # KiCad keeps its items in the order of random ids
    place = {old: new for new, old in enumerate(order)}
    shapes = [shapes[i] for i in order]
    mine = {n: sorted(place[i] for i in v) for n, v in mine.items()}
    holes.sort()
    problem, result, exe = (os.path.join(work, f) for f in ("maze.in", "maze.out", "maze"))
    with open(problem, "w") as f:
        print(len(WIDTHS), *WIDTHS, VIA_COST, ITERATIONS, len(shapes), file=f)
        for i, kind, ls, d, poly in shapes:
            print(i, kind, ls, *d, len(poly), *(f"{x:.4f}" for p in poly for x in p), file=f)
        print(len(holes), file=f)
        for u, v, r in holes:
            print(0, u, v, r, file=f)
        print(len(nets), file=f)
        for n in nets:
            print(ids[n], 2 if NARROW & set(m.NETS[n]) else int(short(n) in POWER), *(SENSITIVE_COST if SENSITIVE & set(m.NETS[n]) else LAYER_COST), len(mine[n]), *mine[n], file=f)
    src = os.path.join(m.HERE, "maze.cpp")
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(["/usr/bin/g++", "-O3", "-march=native", "-std=c++17", "-fopenmp", "-o", exe, src], check=True, env=env)
    key = hashlib.sha256(open(problem, "rb").read() + open(src, "rb").read() + str(STARTS).encode()).hexdigest()
    kept = os.path.join(work, "maze.key")
    if not (os.path.exists(kept) and open(kept).read().split("\n")[0] == key):                      # same problem, same router: same result
        env["OMP_NUM_THREADS"] = "1"
        jobs = [subprocess.Popen([exe, problem, f"{result}{i}", str(i)], env=env, stdout=subprocess.PIPE, text=True) for i in range(STARTS)]
        outs = [j.communicate()[0].strip() for j in jobs]
        assert not any(j.returncode for j in jobs)

        def rank(i):                                                                                 # open nets, conflicts, then length + 3 mm per via
            w = outs[i].split()
            return int(w[0]), int(w[2]), float(w[5]) + 3 * int(w[7])
        best = min(range(STARTS), key=rank)
        os.replace(f"{result}{best}", result)
        open(kept, "w").write(f"{key}\nmaze start {best} of {STARTS} ({sum(rank(i)[:2] == (0, 0) for i in range(STARTS))} complete): {outs[best]}")
        for i in range(STARTS):
            if i != best:
                os.remove(f"{result}{i}")
    out = open(kept).read().split("\n")[1]
    back = {i: n for n, i in ids.items()}
    open(os.path.join(work, "maze.names"), "w").write("\n".join(f"{i} {short(n)}" for i, n in back.items()))
    print(" ".join(short(back[int(w[1:])]) if w[0] == "#" else w for w in out.split()))
    vias = set()
    for line in open(result):
        q = line.split()
        n, w = back[int(q[0])], float(q[1])
        c = [tuple(map(int, q[3 + 3 * i:6 + 3 * i])) for i in range(int(q[2]))]
        start = 0
        for i in range(1, len(c)):
            step = tuple(y - x for x, y in zip(c[i - 1], c[i]))
            last = i == len(c) - 1
            if step[0]:
                if (n, c[i][1:]) not in vias:
                    m.via(n, (c[i][1] * GRID, c[i][2] * GRID), d=.4, h=.2)
                vias.add((n, c[i][1:]))
                start = i
            elif last or tuple(y - x for x, y in zip(c[i], c[i + 1])) != step:
                m.track(n, ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")[c[i][0]], w, *[(p[1] * GRID, p[2] * GRID) for p in (c[start], c[i])])
                start = i
