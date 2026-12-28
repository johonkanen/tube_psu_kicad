"""Voltage spacing of the PFC plug-in board as KiCad net classes and design rules; the distances are those of place_check.need()."""
import json

import place_check as pc

SNUBBER, IN_FET, INNER, INNER_NEXT = 0.4, 0.25, 0.5, 0.3


class Mod:
    def __init__(self, nets):
        self.NETS = nets


def classes(nets):
    """net -> (class name, group)"""
    out = {}
    for n, pins in nets.items():
        g = pc.group(n, Mod(nets))
        if not g:
            continue
        snub = len(pins) == 2 and any(r in ("R1", "R2", "R3") for r, _ in pins) and n.split("/")[-1] not in pc.VOLT
        out[n] = (("SNUB_" if snub else "") + g.replace("*", "_").replace("/", "of").replace("+", "P"), g)
    return out


def write(nets, dru, pro):
    cl = classes(nets)
    names = {c: g for c, g in cl.values() if c != "sig" and c != "GND"}
    names.update(sig="sig", GND="GND")
    ls = ["(version 1)", "# written by tools/pfc/spacing_rules.py: voltage spacing between net classes, outer and inner layers"]
    keys = sorted(names)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            ga, gb = names[a], names[b]
            n = pc.need(ga, gb)
            snub = "SNUB_" in a + b
            if snub and 0 < n <= 0.5:
                n = SNUBBER
            if not n:
                continue
            inner = min(n, INNER if n >= 1 else INNER_NEXT)
            for lay, d in (("outer", n), ("inner", inner)):
                ls.append(f'(rule "{a} {b} {lay}" (layer {lay}) (condition "A.hasNetclass(\'{a}\') && B.hasNetclass(\'{b}\')") (constraint clearance (min {d}mm)))')
    q = " || ".join(f"A.memberOfFootprint('Q{c}')" for c in ("11", "12", "21", "22", "31", "32"))
    ls.append(f'(rule "at the pads of the GaN FETs" (layer outer) (condition "A.Type == \'Pad\' && ({q})") (constraint clearance (min {IN_FET}mm)))')
    q = " || ".join(f"A.intersectsCourtyard('Q{c}')" for c in ("11", "12", "21", "22", "31", "32"))
    ls.append(f'(rule "tracks at the GaN FETs" (layer outer) (condition "A.Type == \'Track\' && B.Type == \'Track\' && ({q})") (constraint clearance (min {IN_FET}mm)))')
    for a, b in [(g, g) for g in ("C1P", "C2P", "SW", "C1N", "C2N")] + [("GND", "GND"), ("sig", "GND")]:            # gate and source of one FET, 5 V
        ls.append(f'(rule "gate to source, {a}" (layer outer) (condition "A.hasNetclass(\'{a}\') && B.hasNetclass(\'{b}\') && ({q})") (constraint clearance (min 0.11mm)))')
    ls.append('(rule "bootstrap diode, own pads" (condition "A.memberOfFootprint(\'D41\') && B.memberOfFootprint(\'D41\')") (constraint clearance (min 1.5mm)))')
    for lay, d in (("outer", pc.FLOAT_OUT), ("inner", pc.FLOAT_IN)):                                                      # metal without a net has no class
        ls.append(f'(rule "mounting pins of the inductor, {lay}" (layer {lay}) (condition "A.memberOfFootprint(\'L1\') && A.Type == \'Pad\' && A.NetName == \'\' && !B.memberOfFootprint(\'L1\')") (constraint clearance (min {d}mm)))')
    ls.append(f'(rule "screw holes" (condition "A.memberOfFootprint(\'H1\') || A.memberOfFootprint(\'H2\')") (constraint hole_clearance (min {pc.HOLE_GAP}mm)) (constraint clearance (min {pc.HOLE_GAP}mm)))')
    open(dru, "w").write("\n".join(ls) + "\n")
    d = json.load(open(pro))
    ns = d.setdefault("net_settings", {})
    base = dict(name="Default", priority=2147483647, track_width=0.2, via_diameter=0.6, via_drill=0.3, microvia_diameter=0.3, microvia_drill=0.1, diff_pair_width=0.2,
                diff_pair_gap=0.25, diff_pair_via_gap=0.25, bus_width=12, wire_width=6, line_style=0, pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", tuning_profile="")
    ns.setdefault("meta", {"version": 5})
    base.update(clearance=0.13)
    d.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(min_clearance=0.1, min_track_width=0.1, min_copper_edge_clearance=0.25, min_via_diameter=0.4, min_through_hole_diameter=0.2, min_via_annular_width=0.1, min_hole_to_hole=0.2, min_hole_clearance=0.2)
    ns["classes"] = [base] + [dict(base, name=k, priority=j) for j, k in enumerate(keys)]
    ns["netclass_patterns"] = [dict(netclass=c, pattern=n) for n, (c, _) in sorted(cl.items())]
    json.dump(d, open(pro, "w"), indent=2)
    return cl
