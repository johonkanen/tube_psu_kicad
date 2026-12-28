#!/usr/bin/env python3
"""Sheet 10 - sockets of the plug-in PFC board (kicad_pfc/): J11 AC2, J12 DC+, J13 GND, J14 AC1 (both pins of each are one net) and
J15 with the 24 signals. Pin n of J15 takes pin n of J5 of the PFC board (PFC_FC_PLAN.md section 7). R71 / R69 keep the slow leg off
while the FPGA is not configured, R164 makes a missing board read as a fault, C79 is the 15 V reserve at the socket.
R165 - R167 hold the ADC inputs when no PFC board is fitted, R168 tells the FPGA that this is a 5.3 board."""
from _common import *  # noqa: F401,F403

sh = sheet("10_pfc_board.kicad_sch")

PINS = {1: "PFC_PWM1H", 2: "PFC_PWM1L", 3: "GND", 4: "PFC_PWM2L", 5: "PFC_PWM2H", 6: "GND", 7: "PFC_PWM3H", 8: "PFC_PWM3L", 9: "GND",
        10: "PFC_LF_H", 11: "PFC_LF_L", 12: "PFC_GATE_EN", 13: "PFC_OK", 14: "GND", 15: "5V", 16: "5V", 17: "15V", 18: "GND",
        19: "PFC_IL_MEAS", 20: "GND", 21: "PFC_VCF1_MEAS", 22: "GND", 23: "PFC_VCF2_MEAS", 24: "GND"}
j = sh.place("CONN_02X12", "J15", g(100), g(70), value=sh_value("J15"))
for n, net in PINS.items():
    side = "left" if n % 2 else "right"
    p = j.pin(n)
    q = (left if n % 2 else right)(p, 6)
    sh.wire(p, q)
    if net in ("GND", "5V", "15V"):
        power_at(sh, net, q, side)
    else:
        sh.glabel(net, *q, 180 if n % 2 else 0)
for k, (ref, net) in enumerate((("J11", "AC2"), ("J12", "DC+"), ("J13", "GND"), ("J14", "AC1"))):
    c = sh.place("CONN_01X02", ref, g(210), g(50) + g(14) * k, value=sh_value(ref))
    a, b = c.pin(1), c.pin(2)
    q = left(a, 4)
    sh.wire(a, q)
    sh.wire(b, left(b, 4), q)
    sh.junction(*q)
    r = left(q, 4)
    sh.wire(q, r)
    if net.startswith("AC"):
        sh.glabel(net, *r, 180)
    else:
        power_at(sh, net, r, "left")
for x, ref, net in ((g(80), "R71", "PFC_LF_H"), (g(100), "R69", "PFC_LF_L"), (g(120), "R164", "PFC_OK")):
    _, a, b = vert2(sh, "R", ref, x, g(120), sh_value(ref), top=2 if ref != "R164" else 1)      # R71 / R69 pin 1 = GND as in 5.2
    sh.wire(a, up(a, 2))
    sh.glabel(net, *up(a, 2), 90)
    power_at(sh, "GND", b, "down")
_, a, b = vert2(sh, "C", "C79", g(140), g(120), sh_value("C79"), top=1)
power_at(sh, "15V", a, "up")
power_at(sh, "GND", b, "down")

for x, ref, net in ((g(160), "R165", "PFC_IL_MEAS"), (g(180), "R166", "PFC_VCF1_MEAS"), (g(200), "R167", "PFC_VCF2_MEAS"), (g(220), "R168", "BOARD_ID")):
    _, a, b = vert2(sh, "R", ref, x, g(120), sh_value(ref), top=1)
    sh.wire(a, up(a, 2))
    sh.glabel(net, *up(a, 2), 90)
    power_at(sh, "GND", b, "down")

sh.text("Plug-in PFC board (kicad_pfc/), stands upright on J11 ... J15. Never plug or unplug it with the bus charged.", g(60), g(150))
sh.text("J15 pin numbers = J5 of the PFC board. Seen from above the even row is WEST of the odd row, mirrored against the socket drawing.", g(60), g(153))
sh.text("PFC_IL_MEAS 66 mV/A, zero 1.65 V. PFC_VCF1 / VCF2_MEAS 6.72 mV/V, zero at GND. All three are filtered on the PFC board and go straight to the ADC.", g(60), g(156))
sh.text("A 5.2 FPGA image must never run on this board: J2-23 is an input here, J2-22 / 33 drive the slow leg and J2-19 enables all drivers. BOARD_ID (J2-20) is low here and open on 5.2: images check it before they drive anything.", g(60), g(159))
sh.save()
print("sheet10: written")
