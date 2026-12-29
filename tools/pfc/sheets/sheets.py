#!/usr/bin/env python3
"""The sheets of the PFC plug-in board, drawn in grid units of 1.27 mm (see _common.py). Run through gen_schematic.py."""
from _common import *  # noqa: F401,F403
from _common import P, PARTS, PLACED, V, g, horiz, ic, net, note, power_at, sheet, to_gnd, vert

SRC = {"11": "C1P", "21": "C2P", "31": "SW", "32": "C2N", "22": "C1N", "12": "GND"}      # source node of each FET


def connector():
    sh = sheet("01_connector.kicad_sch")
    j = ic(sh, "CONN_02X12", "J5", 80, 60)
    pins = {1: "PFC_PWM1H", 2: "PFC_PWM1L", 3: "GND", 4: "PFC_PWM2L", 5: "PFC_PWM2H", 6: "GND", 7: "PFC_PWM3H", 8: "PFC_PWM3L", 9: "GND",
            10: "PFC_LF_H", 11: "PFC_LF_L", 12: "PFC_GATE_EN", 13: "PFC_OK", 14: "GND", 15: "5V", 16: "5V", 17: "15V", 18: "GND",
            19: "PFC_IL_MEAS", 20: "GND", 21: "PFC_VCF1_MEAS", 22: "GND", 23: "PFC_VCF2_MEAS", 24: "GND"}
    for n, name in pins.items():
        p, way = j.pin(n), "left" if n % 2 else "right"
        d = -1 if n % 2 else 1
        q = (round(p[0] + d * g(3), 4), p[1])
        if name in ("GND", "5V", "15V"):
            q = (round(p[0] + d * g(24 if name != "GND" else 20), 4), p[1])       # clear of the signal labels
            sh.wire(p, q)
            power_at(sh, name, q, way)
        else:
            sh.wire(p, q)
            net(sh, name, q, way)
    for i, (ref, name) in enumerate((("J1", "AC2"), ("J2", "DC+"), ("J3", "GND"), ("J4", "AC1"))):
        c = ic(sh, "CONN_01X02", ref, 160, 44 + 14 * i)
        a, b = c.pin(1), c.pin(2)
        x = a[0] - g(4)
        sh.wire(a, (x, a[1]))
        sh.wire(b, (x, b[1]), (x, a[1]))
        sh.junction(x, a[1])
        q = (x - g(4), a[1])
        sh.wire((x, a[1]), q)
        net(sh, name, q, "left")
    for x, rail, caps in ((56, "5V", ("C17", "C18")), (108, "15V", ("C19",)), (146, "GND", ())):
        a = P(x, 110)
        power_at(sh, rail, a, "down" if rail == "GND" else "up")
        sh.wire(a, P(x + 12 * (len(caps) + 1), 110))
        sh.pwr_flag(*P(x + 12 * (len(caps) + 1), 110), 0)
        for k, c in enumerate(caps):
            to_gnd(sh, "C", c, x + 12 * (k + 1), 110)
    note(sh, 40, 140, "Order along the board edge: AC2, DC+, GND, signals, AC1 (PFC_FC_PLAN.md section 7).",
         "Pin 18 is GND: the 3.3 V is made on this board (U67), so the board can be tested alone.",
         "Pull-downs of the PWM, LF and enable inputs are on this board; the pull-down of PFC_OK is on the main board.",
         "Never plug or unplug with the bus charged.")
    sh.save()


def power_stage():
    sh = sheet("02_power_stage.kicad_sch")
    X, xc = 150, 152
    nodes = [("DC+", 22), ("C1P", 44), ("C2P", 66), ("SW", 88), ("C2N", 110), ("C1N", 132), ("GND", 154)]
    y = dict(nodes)
    for (top, yt), (bot, yb), c in zip(nodes, nodes[1:], ("11", "21", "31", "32", "22", "12")):
        q = ic(sh, "EPC2019", f"Q{c}", X, (yt + yb) // 2)
        sh.wire(P(xc, yt), q.pin(3))
        sh.wire(q.pin(2), P(xc, yb))
        gp = q.pin(1)
        sh.wire(gp, (gp[0] - g(2), gp[1]))
        sh.glabel(f"G{c}", gp[0] - g(2), gp[1], 180)
        a, b = vert(sh, "R", f"R{c}6", 162, (yt + yb) // 2 - 3)                   # balancing resistor across the FET
        if top == "SW":                                                             # R316 and R326 in series across CF2: they cross the SW wire without a joint
            sh.wire(above, a)
        else:
            sh.wire(P(162, yt), a)
        if bot == "SW":
            above = b
        else:
            sh.wire(b, P(162, yb))
    sh.label("BAL3", *P(162, 85), 0)
    for n, yn in nodes:
        if n != "SW":
            sh.junction(*P(162, yn))
    for _, yn in nodes[1:-1]:
        sh.junction(*P(xc, yn))
    # horizontal node wires, right ends
    end = {"DC+": 308, "C1P": 262, "C2P": 222, "SW": 172, "C2N": 222, "C1N": 262, "GND": 308}
    for n, xe in end.items():
        sh.wire(P(xc, y[n]), P(xe, y[n]))
    power_at(sh, "DC+", P(xc, y["DC+"]), "up")
    sh.pwr_flag(*P(226, y["DC+"]), 0)
    sh.junction(*P(226, y["DC+"]))
    power_at(sh, "GND", P(xc, y["GND"]), "down")
    for n in ("C1P", "C2P", "C2N", "C1N"):
        sh.glabel(n, *P(end[n], y[n]), 0)

    def bank(refs, xs, top, bot):
        for r, x in zip(refs, xs):
            a, b = vert(sh, "C", r, x, 85)
            sh.wire(P(x, y[top]), a)
            sh.wire(b, P(x, y[bot]))
            for n in (top, bot):
                if x != end[n]:
                    sh.junction(*P(x, y[n]))
    bank(("C8", "C9", "C10"), (194, 206, 218), "C2P", "C2N")
    bank(("C5", "C6", "C7"), (234, 246, 258), "C1P", "C1N")
    bank(("C1", "C2", "C3", "C4"), (272, 284, 296, 308), "DC+", "GND")
    for r, c, n in (("R1", "C11", "C1N"), ("R2", "C12", "C2N"), ("R3", "C13", "SW")):        # snubbers across the low FETs
        yt = y[n]
        a, b = vert(sh, "R", r, 172, yt + 2)
        d, e = vert(sh, "C", c, 172, yt + 12)
        sh.wire(P(172, yt), a)
        sh.wire(b, d)
        sh.wire(e, P(172, yt + 22))
        for yy in (yt, yt + 22):
            if yy != y["SW"]:
                sh.junction(*P(172, yy))
    for d, x, n in (("D1", 172, "DC+"), ("D2", 182, "C1N")):
        a, b = vert(sh, "D_TVS", d, x, y[n] + 8)
        sh.wire(P(x, y[n]), a)
        sh.wire(b, P(x, y[n] + 22))
        for yy in (y[n], y[n] + 22):
            sh.junction(*P(x, yy))
    # AC1 - sensor - inductor - switch node
    u = ic(sh, "ACS733", "U1", 70, 94)
    a = u.pin(1)
    sh.wire(a, (g(44), a[1]))
    sh.glabel("AC1", g(44), a[1], 180)
    la, lb = horiz(sh, "L", "L1", 108, 116)
    sh.wire(u.pin(5), (g(56), u.pin(5)[1]), P(56, 116), la)
    sh.label("L_IN", *P(60, 116))
    sh.wire(lb, P(130, 116), P(130, 88), P(xc, 88))
    sh.glabel("SW", *P(130, 88), 90)
    sh.junction(*P(130, 88))
    vcc = u.pin(16)
    sh.wire(vcc, (g(84), vcc[1]), P(84, 80))
    sh.glabel("VSENS", *P(84, 80), 90)
    sh.wire(P(84, 80), P(92, 80))
    a, b = vert(sh, "C", "C14", 92, 80)
    power_at(sh, "GND", b, "down")
    sh.junction(*P(84, 80))
    v = u.pin(12)
    sh.wire(v, (v[0] + g(3), v[1]))
    sh.glabel("VIOUT", v[0] + g(3), v[1], 0)
    a, b = vert(sh, "R", "R4", 108, 84)
    sh.glabel("VSENS", *a, 90)
    o = u.pin(14)
    sh.wire(b, (b[0], o[1]))
    sh.wire(o, (b[0], o[1]))
    to_gnd(sh, "R", "R5", 108, 92)
    f = u.pin(13)
    sh.wire(f, (f[0] + g(3), f[1]))
    sh.glabel("nFAULT", f[0] + g(3), f[1], 0)
    pr, gn = u.pin(11), u.pin(9)
    sh.wire(pr, (pr[0] + g(2), pr[1]), (gn[0] + g(2), gn[1]))
    sh.wire(gn, (gn[0] + g(2), gn[1]))
    sh.junction(gn[0] + g(2), gn[1])
    power_at(sh, "GND", (gn[0] + g(2), gn[1]), "down")
    # current signal towards the ADC
    a, b = horiz(sh, "R", "R9", 32, 136)
    sh.wire(P(24, 136), a)
    sh.glabel("VIOUT", *P(24, 136), 180)
    a, c = horiz(sh, "R", "R6", 60, 136)
    sh.wire(b, a)
    to_gnd(sh, "R", "R10", 42, 136)
    sh.junction(*P(50, 136))
    sh.glabel("IL_S", *P(50, 136), 90)
    b = c
    sh.wire(b, P(80, 136))
    sh.glabel("PFC_IL_MEAS", *P(80, 136), 0)
    to_gnd(sh, "C", "C16", 70, 136)
    # supply of the sensor and of its limits: 3.3 V or 5 V
    for r, rail, yy in (("R7", "+3V3", 130), ("R8", "5V", 142)):
        a, b = horiz(sh, "R", r, 106, yy)
        sh.wire(P(98, yy), a)
        power_at(sh, rail, P(98, yy), "up")
        sh.wire(b, P(116, yy))
    sh.wire(P(116, 130), P(116, 142))
    sh.wire(P(116, 136), P(122, 136))
    sh.junction(*P(116, 136))
    sh.glabel("VSENS", *P(122, 136), 0)
    sh.pwr_flag(*P(116, 130), 0)
    # slow leg
    for c, yq, top, bot in (("41", 33, 22, 44), ("42", 55, 44, 66)):
        q = ic(sh, "IPL60R065P7", f"Q{c}", 60, yq)
        sh.wire(P(62, top), q.pin(5))
        s = q.pin(3)
        sh.wire(s, P(62, bot))
        gp, ks = q.pin(1), q.pin(2)
        sh.wire(gp, (gp[0] - g(4), gp[1]))
        sh.glabel(f"G{c}", gp[0] - g(4), gp[1], 180)
        sh.wire(ks, (ks[0], g(bot - 4)), P(62, bot - 4))                          # driver source tied to the source here
        sh.junction(*P(62, bot - 4))
    power_at(sh, "DC+", P(62, 22), "up")
    power_at(sh, "GND", P(62, 66), "down")
    sh.wire(P(62, 44), P(72, 44))
    sh.junction(*P(62, 44))
    sh.glabel("AC2", *P(72, 44), 0)
    note(sh, 24, 166, "Fast leg: cell 1 = Q11 / Q12 (outer), cell 2 = Q21 / Q22, cell 3 = Q31 / Q32 (inner). CF1 = C1P - C1N (267 V), CF2 = C2P - C2N (133 V).",
         "Flying capacitors 3 x 220 nF each: about 11.5 V pp ripple at 300 kHz, 540 W. D1, D2 and the snubbers R1-R3 / C11-C13 are places only (not fitted).",
         "R116-R326: 100k across every FET. With the gates off they charge CF1 and CF2 to 2/3 and 1/3 of DC+ (needed at power-up: 168 V highest FET voltage).",
         "While switching they balance only slowly (30 ms); the duty trim from VCF1 / VCF2 stays necessary.",
         "U1 sees +66 mV/A for current from AC1 to the switch node, zero at 1.65 V. Its own fault level is 10.8 A (VOC / VCC = 0.108); the 7 A limit is on sheet 7.",
         "R6 / C16: the sensor allows at most 220 pF at its output and at least 50k.",
         "5 V sensor ACS37035KLACTR-020B5 instead: R7 out, R8 0R, R9 3.48k, R10 6.81k, C16 47p, R601 30.1k, R602 8.06k. Never fit R7 and R8 together.")
    sh.save()


def fast_cell(sh, c, Y):
    src, isolated, pwm = SRC[c], c != "12", f"PFC_PWM{c[0]}{'H' if c[1] == '1' else 'L'}"
    vdd = f"VDD{c}" if isolated else "5V"
    if isolated:
        u = ic(sh, "UCC33420", f"PS{c}", 60, Y)
        vin, en, gp, vcc, sel, gs = (u.pin(n) for n in (2, 1, 3, 8, 7, 9))
        sh.wire(vin, P(18, Y - 2))
        power_at(sh, "5V", P(18, Y - 2), "up")
        for ref, x in ((f"C{c}5", 18), (f"C{c}6", 32)):
            a, b = vert(sh, "C", ref, x, Y - 2)
            power_at(sh, "GND", b, "down")
            sh.junction(*a)
        sh.wire(en, (en[0] - g(1), en[1]))
        sh.glabel("SUP_EN", en[0] - g(1), en[1], 180)
        sh.wire(gp, (gp[0] - g(2), gp[1]))
        power_at(sh, "GND", (gp[0] - g(2), gp[1]), "down")
        sh.wire(vcc, P(98, Y - 2))
        sh.label(vdd, *P(98, Y - 2), 0)
        sh.wire(sel, P(72, Y), P(72, Y - 2))
        sh.junction(*P(72, Y - 2))
        sh.wire(gs, P(72, Y + 2), P(72, Y + 4), P(98, Y + 4))
        sh.glabel(src, *P(98, Y + 4), 0)
        for ref, x in ((f"C{c}7", 80), (f"C{c}8", 90)):
            a, b = vert(sh, "C", ref, x, Y - 2)
            sh.junction(*a)
            sh.junction(*b)
    u = ic(sh, "SI8271", f"DRV{c}", 160, Y)
    vi, vddi, gi, en, gs, vm, vp, vd = (u.pin(n) for n in (1, 2, 3, 4, 5, 6, 7, 8))
    # input
    ra, rb = horiz(sh, "R", f"R{c}5", 132, Y - 2)
    sh.wire(P(116, Y - 2), ra)
    sh.glabel(pwm, *P(116, Y - 2), 180)
    to_gnd(sh, "R", f"R{c}4", 122, Y - 2)
    sh.wire(rb, vi)
    to_gnd(sh, "C", f"C{c}1", 140, Y - 2, text="left")
    sh.wire(vddi, P(147, Y - 4), P(147, Y - 16), P(139, Y - 16))
    power_at(sh, "5V", P(147, Y - 16), "up")
    sh.junction(*P(147, Y - 16))
    _, b = vert(sh, "C", f"C{c}2", 139, Y - 16, text="left")
    power_at(sh, "GND", b, "down")
    sh.wire(en, (en[0] - g(1), en[1]))
    sh.glabel("DRV_EN", en[0] - g(1), en[1], 180)
    sh.wire(gi, (gi[0] - g(1), gi[1]))
    power_at(sh, "GND", (gi[0] - g(1), gi[1]), "down")
    # output
    sh.wire(vd, P(172, Y - 4), P(172, Y - 16), P(200, Y - 16))
    if isolated:
        sh.label(vdd, *P(173, Y - 16), 0)
    else:
        power_at(sh, "5V", P(172, Y - 16), "up")
        sh.junction(*P(172, Y - 16))
    for ref, x in ((f"C{c}3", 188), (f"C{c}4", 200)):
        a, b = vert(sh, "C", ref, x, Y - 16)
        if x != 200:
            sh.junction(*a)
            sh.junction(*b)
    sh.wire(P(188, Y - 10), P(210, Y - 10))
    sh.junction(*P(200, Y - 10))
    net(sh, src, P(210, Y - 10), "right")
    a, b = horiz(sh, "R", f"R{c}1", 182, Y - 2)
    sh.wire(vp, a)
    sh.wire(b, P(210, Y - 2))
    sh.glabel(f"G{c}", *P(210, Y - 2), 0)
    a, b = horiz(sh, "R", f"R{c}2", 182, Y + 6)
    sh.wire(vm, P(172, Y), P(172, Y + 6), a)
    sh.wire(b, P(192, Y + 6), P(192, Y - 2))
    sh.junction(*P(192, Y - 2))
    a, b = vert(sh, "R", f"R{c}3", 200, Y - 2)
    sh.junction(*a)
    sh.wire(gs, P(170, Y + 2), P(170, Y + 12), P(210, Y + 12))
    sh.wire(b, P(200, Y + 12))
    sh.junction(*P(200, Y + 12))
    net(sh, src, P(210, Y + 12), "right")


def gate_drive(fname, cs, *lines):
    sh = sheet(fname)
    for c, Y in zip(cs, (44, 98, 152)):
        fast_cell(sh, c, Y)
    note(sh, 18, 180, *lines)
    sh.save()


def slow_leg():
    sh = sheet("05_slow_leg_drive.kicad_sch")
    u = ic(sh, "UCC21520", "DRV41", 110, 60)
    sh.no_connect(*u.pin(7))
    sh.no_connect(*u.pin(12))
    sh.no_connect(*u.pin(13))
    a, b = u.pin(3), u.pin(8)
    sh.wire(b, (g(92), b[1]), (g(92), a[1]), P(92, 40))
    sh.wire(a, (g(92), a[1]))
    sh.junction(g(92), a[1])
    power_at(sh, "5V", P(92, 40), "up")
    sh.wire(P(92, 40), P(80, 40))
    sh.junction(*P(92, 40))
    _, b = vert(sh, "C", "C44", 80, 40)
    power_at(sh, "GND", b, "down")
    for n, name, ref, x in ((1, "PFC_LF_H", "R42", 40), (2, "PFC_LF_L", "R43", 56)):
        p = u.pin(n)
        yy = 56 if n == 1 else 84
        if n == 2:
            sh.wire(p, (g(98), p[1]), P(98, yy), P(28, yy))
        else:
            sh.wire(p, P(28, yy))
        sh.glabel(name, *P(28, yy), 180)
        to_gnd(sh, "R", ref, x, yy)
    p = u.pin(5)
    sh.wire(p, (g(88), p[1]))
    sh.glabel("DRV_DIS", g(88), p[1], 180)
    p = u.pin(6)
    sh.wire(p, (g(82), p[1]), P(82, 66), P(68, 66))
    for ref, sym, x in (("R44", "R", 68), ("C45", "C", 82)):
        a, b = vert(sh, sym, ref, x, 66)
        power_at(sh, "GND", b, "down")
    sh.junction(*P(82, 66))
    p = u.pin(4)
    sh.wire(p, (g(94), p[1]), P(94, 72))
    power_at(sh, "GND", P(94, 72), "down")
    # bootstrap supply of the high side
    p, s = u.pin(16), u.pin(14)
    power_at(sh, "15V", P(122, 36), "up")
    a, b = horiz(sh, "D", "D41", 152, 36, left="A")
    sh.wire(P(122, 36), a)
    for ref, x in (("C42", 126), ("C43", 138)):
        to_gnd(sh, "C", ref, x, 36)
    c, d = horiz(sh, "R", "R41", 164, 36)
    sh.wire(b, c)
    sh.wire(d, (g(170), d[1]), (g(170), p[1]))
    sh.wire(p, (g(170), p[1]))
    a, b = vert(sh, "C", "C41", 150, p[1] / 1.27)
    sh.junction(*a)
    sh.wire(s, (g(124), s[1]), (g(124), b[1]), b)
    sh.wire(b, (g(160), b[1]))
    sh.junction(*b)
    sh.glabel("AC2", g(160), b[1], 0)
    sh.pwr_flag(g(160), p[1], 0)
    sh.junction(g(160), p[1])
    for n, name in ((15, "LFH_DRV"), (10, "LFL_DRV")):
        p = u.pin(n)
        sh.wire(p, (p[0] + g(6), p[1]))
        sh.glabel(name, p[0] + g(6), p[1], 0)
    p, q = u.pin(11), u.pin(9)
    sh.wire(p, (g(176), p[1]))
    power_at(sh, "15V", (g(176), p[1]), "up")
    a, b = vert(sh, "C", "C46", 176, p[1] / 1.27)
    sh.junction(*a)
    sh.wire(q, (g(120), q[1]), (g(120), b[1] + g(2)), (b[0], b[1] + g(2)), b)
    power_at(sh, "GND", (g(120), b[1] + g(2)), "down")
    for i, (drv, rg, rp, c, s) in enumerate((("LFH_DRV", "R45", "R47", "41", "AC2"), ("LFL_DRV", "R46", "R48", "42", "GND"))):
        Y = 52 + 26 * i
        a, b = horiz(sh, "R", rg, 206, Y)
        sh.wire(P(194, Y), a)
        sh.glabel(drv, *P(194, Y), 180)
        sh.wire(b, P(224, Y))
        sh.glabel(f"G{c}", *P(224, Y), 0)
        a, b = vert(sh, "R", rp, 216, Y)
        sh.junction(*a)
        net(sh, s, b, "down")
    note(sh, 28, 104, "Slow leg: 50 Hz, one switching edge per half cycle. The bootstrap C41 holds 10 ms; R41 limits its first charge to 0.7 A.",
         "R44 49.9k = 500 ns minimum dead time (10 ns per kOhm). DRV_DIS high = both outputs off (sheet 7).",
         "C46 stands at pins 11 / 9 of DRV41.")
    sh.save()


def measurement():
    sh = sheet("06_measurement.kicad_sch")

    def chain(name, refs, Y):
        p = P(16, Y)
        net(sh, name, p, "left") if name != "DC+" else power_at(sh, name, p, "up")
        for k, r in enumerate(refs):
            a, b = horiz(sh, "R", r, 28 + 14 * k, Y)
            sh.wire(p, a)
            p = b
        return p

    for i, (cp, cn, out, adc, k) in enumerate((("C1P", "C1N", "VCF1_S", "PFC_VCF1_MEAS", 0), ("C2P", "C2N", "VCF2_S", "PFC_VCF2_MEAS", 1))):
        Y = 40 + 54 * i
        R = lambda n: f"R5{k}{n}"
        C = lambda n: f"C5{k}{n}"
        u = ic(sh, "TLV9062", "U51", 130, Y, unit=i + 1)
        ip, im, o = (u.pin(n) for n in ((3, 2, 1), (5, 6, 7))[i])
        p = chain(cp, (R(1), R(2), R(3)), Y - 14)
        sh.wire(p, P(100, Y - 14), (g(100), ip[1]), ip)
        to_gnd(sh, "R", R(8), 76, Y - 14)
        to_gnd(sh, "C", C(2), 90, Y - 14)
        p = chain(cn, (R(4), R(5), R(6)), Y + 2)
        sh.wire(p, im)
        for sym, ref, yy in (("R", R(7), Y + 11), ("C", C(1), Y + 20)):
            a, b = horiz(sh, sym, ref, 130, yy)
            sh.wire(P(114, yy), a)
            sh.wire(b, P(144, yy))
        sh.wire(P(114, Y + 2), P(114, Y + 20))
        sh.wire(P(144, Y), P(144, Y + 20))
        sh.junction(*P(114, Y + 2))
        sh.junction(*P(114, Y + 11))
        sh.junction(*P(144, Y + 11))
        a, b = horiz(sh, "R", R(9), 162, Y)
        sh.wire(o, a)
        sh.junction(*P(144, Y))
        sh.wire(P(144, Y), P(144, Y - 8), P(150, Y - 8))
        sh.glabel(out, *P(150, Y - 8), 0)
        sh.wire(b, P(186, Y))
        sh.glabel(adc, *P(186, Y), 0)
        to_gnd(sh, "C", C(3), 176, Y)
    # bus voltage
    Y = 144
    u = ic(sh, "TLV9062", "U52", 130, Y, unit=1)
    ip, im, o = (u.pin(n) for n in (3, 2, 1))
    p = chain("DC+", ("R521", "R522", "R523"), Y - 2)
    sh.wire(p, ip)
    a, b = vert(sh, "R", "R524", 76, Y - 2)
    sh.junction(*a)
    c, d = vert(sh, "R", "R525", 76, Y + 6)
    sh.wire(b, c)
    power_at(sh, "GND", d, "down")
    to_gnd(sh, "C", "C521", 90, Y - 2)

    def follow(out, X, lbl):
        sh.wire(out, P(X + 12, Y))
        sh.wire(P(X + 12, Y), P(X + 12, Y + 8), P(X - 10, Y + 8), P(X - 10, Y + 2), P(X - 6, Y + 2))
        sh.junction(*P(X + 12, Y))
        sh.wire(P(X + 12, Y), P(X + 18, Y))
        sh.glabel(lbl, *P(X + 18, Y), 0)
    follow(o, 130, "VBUS_S")
    # cell limit
    u = ic(sh, "TLV9062", "U52", 230, Y, unit=2)
    ip, im, o = (u.pin(n) for n in (5, 6, 7))
    a, b = vert(sh, "R", "R604", 200, Y - 10)
    power_at(sh, "+3V3", a, "up")
    sh.wire(b, P(200, Y - 2), ip)
    to_gnd(sh, "R", "R605", 200, Y - 2)
    to_gnd(sh, "C", "C603", 210, Y - 2)
    follow(o, 230, "VTH")
    for ref, cap, Y in (("U51", "C531", 40), ("U52", "C532", 94)):
        supply(sh, "TLV9062", ref, 3, 8, 4, cap, 232, Y)
    note(sh, 16, 172, "All three channels: 6.65k / 990k = 6.72 mV/V, pole 200 kHz (6.65k, 120 pF). 450 V gives 3.02 V. The ADC path gets its own 48 kHz filter.",
         "R524 + R525 = 6695 Ohm: a plain divider with the same 6.72 mV/V as the two difference amplifiers.",
         "VTH = 3.3 V / 3 = 1.10 V = 163.8 V cell voltage.")
    sh.save()


def supply(sh, sym, ref, unit, vp, vn, cap, x, y):
    """Supply unit of a multi-unit part with its bypass capacitor."""
    u = ic(sh, sym, ref, x, y, unit=unit, side=sym.startswith("74"))
    a, b = u.pin(vp), u.pin(vn)
    top = (a[0], a[1] - g(3))
    sh.wire(a, top)
    power_at(sh, "+3V3", top, "up")
    power_at(sh, "GND", b, "down")
    sh.junction(*top)
    q = (top[0] + g(14), top[1])
    sh.wire(top, q)
    c, d = vert(sh, "C", cap, q[0] / 1.27, q[1] / 1.27)
    power_at(sh, "GND", d, "down")


TESTPADS = ("GND", "+3V3", "VCF1_S", "VCF2_S", "VBUS_S", "VTH", "SUP_EN", "GND", "IL_S", "nFAULT", "TRIP", "DRV_EN")


def protection():
    sh = sheet("07_protection.kicad_sch")
    X = 100
    pins = {1: (3, 2, 1), 2: (5, 6, 7)}
    cmp_ = {}
    for ref, unit, Y in (("U61", 1, 30), ("U61", 2, 62), ("U62", 1, 94), ("U62", 2, 126), ("U63", 1, 158), ("U63", 2, 190)):
        u = ic(sh, "TLV3202", ref, X, Y, unit=unit)
        cmp_[Y] = [u.pin(n) for n in pins[unit]]
    for Y, d in ((30, "D61"), (94, "D62"), (158, "D63")):                       # two comparators per diode pair
        q = ic(sh, "BAT54A", d, 130, Y + 13)
        o1, o2, k1, k2, an = cmp_[Y][2], cmp_[Y + 32][2], q.pin(1), q.pin(2), q.pin(3)
        sh.wire(o1, (k1[0], o1[1]), k1)
        sh.wire(o2, (g(142), o2[1]), (g(142), k2[1]), k2)
        sh.wire(an, (an[0], an[1] + g(1)))
        sh.glabel("nFAULT", an[0], an[1] + g(1), 270)

    def lab(name, p, x):
        sh.wire(p, (g(x), p[1]))
        sh.glabel(name, g(x), p[1], 180)
    # line current: window +-7 A
    a, b = vert(sh, "R", "R601", 30, 20)
    sh.glabel("VSENS", *a, 90)
    c, d = vert(sh, "R", "R602", 30, 42)
    sh.wire(b, P(30, 28), c)
    e, f = vert(sh, "R", "R603", 30, 64)
    sh.wire(d, e)
    power_at(sh, "GND", f, "down")
    for yy, cap, p in ((28, "C601", cmp_[30][0]), (64, "C602", cmp_[62][1])):
        sh.wire(P(30, yy), p)
        sh.junction(*P(30, yy))
        to_gnd(sh, "C", cap, 46, yy)
    lab("IL_S", cmp_[30][1], 84)
    lab("IL_S", cmp_[62][0], 84)
    # cells 1 and 2: compare halves, so that the limit can be added to the lower capacitor voltage
    for Y, low, high, (r1, r2, r3, r4) in ((94, "VCF1_S", "VBUS_S", ("R610", "R611", "R612", "R613")), (126, "VCF2_S", "VCF1_S", ("R614", "R615", "R616", "R617"))):
        ip, im, _ = cmp_[Y]
        for name, ref, yy in ((low, r1, Y - 2), ("VTH", r2, Y - 10), (high, r3, Y + 10)):
            a, b = horiz(sh, "R", ref, 56, yy)
            lab(name, a, 48)
            sh.wire(b, P(70, yy))
        sh.wire(P(70, Y - 10), P(70, Y - 2), ip)
        sh.junction(*P(70, Y - 2))
        sh.wire(P(70, Y + 10), P(88, Y + 10), (g(88), im[1]), im)
        to_gnd(sh, "R", r4, 74, Y + 10)
        to_gnd(sh, "C", "C613" if Y == 94 else "C615", 80, Y - 2)
        to_gnd(sh, "C", "C614" if Y == 94 else "C616", 86, Y + 10)
    lab("VTH", cmp_[158][0], 84)
    lab("VCF2_S", cmp_[158][1], 84)
    a, b = vert(sh, "R", "R606", 56, 182)
    power_at(sh, "+3V3", a, "up")
    sh.wire(b, cmp_[190][0])
    to_gnd(sh, "R", "R607", 56, 188)
    lab("VBUS_S", cmp_[190][1], 84)
    # latch and enables
    u = ic(sh, "74LVC1G10", "U64", 206, 50)
    n1, n2, n3, out, vp, vn = (u.pin(n) for n in (6, 1, 3, 4, 5, 2))
    lab("nFAULT", n1, 168)
    a, b = vert(sh, "R", "R621", 180, n1[1] / 1.27 - 6)
    power_at(sh, "+3V3", a, "up")
    sh.junction(*b)
    lab("SUP_EN", n2, 190)
    sh.wire(n3, (n3[0] - g(4), n3[1]))
    sh.label("HOLD_N", n3[0] - g(4), n3[1], 180)
    power_at(sh, "+3V3", vp, "up")
    power_at(sh, "GND", vn, "down")
    v = ic(sh, "74LVC2G04", "U66", 246, 50, unit=1, above=True)
    sh.wire(out, v.pin(1))
    sh.label("TRIP", out[0] + g(2), out[1], 0)
    a, b = horiz(sh, "R", "R625", 272, 50)
    sh.wire(v.pin(6), a)
    sh.label("OK_INT", v.pin(6)[0] + g(1), v.pin(6)[1], 0)
    sh.wire(b, P(278, 50))
    sh.glabel("PFC_OK", *P(278, 50), 0)
    u = ic(sh, "74LVC2G00", "U65", 206, 86, unit=1)
    lab("PFC_GATE_EN", u.pin(1), 176)
    to_gnd(sh, "R", "R623", 182, 84)
    q = u.pin(2)
    sh.wire(q, (q[0] - g(1), q[1]))
    sh.label("TRIP", q[0] - g(1), q[1], 180)
    q = u.pin(7)
    sh.wire(q, (q[0] + g(4), q[1]))
    sh.label("HOLD_N", q[0] + g(4), q[1], 0)
    u = ic(sh, "74LVC2G00", "U65", 206, 112, unit=2)
    lab("PFC_GATE_EN", u.pin(5), 190)
    q = u.pin(6)
    sh.wire(q, (q[0] - g(4), q[1]))
    sh.label("OK_INT", q[0] - g(4), q[1], 180)
    v = ic(sh, "74LVC2G04", "U66", 246, 112, unit=2, above=True)
    q = u.pin(3)
    sh.wire(q, v.pin(3))
    sh.wire(P(224, 112), P(224, 104), P(228, 104))
    sh.junction(*P(224, 112))
    sh.glabel("DRV_DIS", *P(228, 104), 0)
    q = v.pin(4)
    sh.wire(q, P(278, 112))
    sh.glabel("DRV_EN", *P(278, 112), 0)
    to_gnd(sh, "R", "R626", 266, 112)
    a, b = vert(sh, "R", "R622", 246, 76)
    power_at(sh, "5V", a, "up")
    sh.wire(b, P(246, 86), P(250, 86))
    sh.glabel("SUP_EN", *P(250, 86), 0)
    # supplies
    for sym, ref, unit, vp, vn, cap, x in (("TLV3202", "U61", 3, 8, 4, "C604", 172), ("TLV3202", "U62", 3, 8, 4, "C605", 200), ("TLV3202", "U63", 3, 8, 4, "C606", 228)):
        supply(sh, sym, ref, unit, vp, vn, cap, x, 146)
    for sym, ref, unit, vp, vn, cap, x in (("74LVC2G00", "U65", 3, 8, 4, "C608", 256), ("74LVC2G04", "U66", 3, 5, 2, "C609", 284)):
        supply(sh, sym, ref, unit, vp, vn, cap, x, 146)
    a, b = vert(sh, "C", "C607", 222, 38)
    power_at(sh, "+3V3", a, "up")
    power_at(sh, "GND", b, "down")
    # 3.3 V
    u = ic(sh, "TPS73033", "U67", 206, 180)
    vi, gn, en, nr, vo = (u.pin(n) for n in (1, 2, 3, 4, 5))
    sh.wire(vi, P(178, 178))
    power_at(sh, "5V", P(178, 178), "up")
    to_gnd(sh, "C", "C610", 178, 178)
    sh.wire(en, P(194, 182), P(194, 178))
    sh.junction(*P(194, 178))
    sh.wire(gn, (gn[0] - g(2), gn[1]))
    power_at(sh, "GND", (gn[0] - g(2), gn[1]), "left")
    sh.wire(vo, P(240, 178))
    power_at(sh, "+3V3", P(240, 178), "up")
    to_gnd(sh, "C", "C611", 232, 178)
    a, b = vert(sh, "C", "C612", 220, 180)
    sh.wire(nr, a)
    power_at(sh, "GND", b, "down")
    for i, n in enumerate(TESTPADS):
        p = ic(sh, "TESTPAD", f"TP{i + 1}", 168 + 11 * (i % 6), 196 + 11 * (i // 6)).pin(1)
        (sh.label if n == "TRIP" else sh.glabel)(n, *p, 0) if n not in POWER else power_at(sh, n, p, "down" if n == "GND" else "up")
    note(sh, 28, 210, "Every comparator output is low when its limit is passed. Limits: line current +-7.06 A, cells 163.8 V, bus 439 V.",
         "A fault sets TRIP, which stays until PFC_GATE_EN goes low. PFC_OK is low during a trip and while a fault is present.",
         "DRV_EN = PFC_GATE_EN and no trip, without the FPGA. DRV_DIS is its inverse for DRV41.",
         "SUP_EN: enable and fault pin of the five UCC33420 (low for 200 us on a fault); the pull-up must be at least 18k. From 5 V: five inputs of 10 uA would leave 2.4 V of 3.3 V.",
         "C613-C616: 0.11 us at the 5k inputs of U62, against steps from the mains copper. TP1-TP12: bare pads on side B; the cell nodes can be probed at R116-R326.")
    sh.save()


if __name__ == "__main__":
    connector()
    power_stage()
    gate_drive("03_gate_drive_high.kicad_sch", ("11", "21", "31"), "High-side FETs of the three cells. Each has its own floating 5 V supply (UCC33420, SEL = VCC: 5.0 V).",
               "Si8271GB: 3 V under-voltage lockout, for 5 V gates. VO+ through 10R turns on, VO- through 2.2R turns off.")
    gate_drive("04_gate_drive_low.kicad_sch", ("12", "22", "32"), "Low-side FETs. Q12 stands on GND: its driver runs from the 5 V rail, no isolated supply.",
               "All 47R / 47 pF input filters are equal, so the six edges keep the same delay.")
    slow_leg()
    measurement()
    protection()
    missing = set(PARTS) - PLACED
    if missing:
        raise SystemExit(f"parts without a symbol: {sorted(missing)}")
    print(f"7 sheets written, {len(PLACED)} parts")
