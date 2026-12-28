"""Signals between J15 (PFC board) and J2 (control card), drawn. Called by build_board.py.

Odd pins of J15 leave on In2, even pins on In3 between the odd ones. Every line of the control side then runs in one lane on In2 (GND above on
In1, 3.3 V below on In3) to J2: right-hand pins on In2 between the left-hand ones, which are reached on F.Cu. The three measuring lines run
south of the lanes, 5 mm away from the PWMs. J2 has inner rings only where a pin is connected, so a line must not pass a pin of the same layer."""


def run(m):
    track, via, F, I2, I3, B = m["track"], m["via"], m["F"], m["I2"], m["I3"], m["B"]
    w, small = .12, dict(d=.45, h=.3)
    LANE = {"PFC_GATE_EN": -10.726, "PFC_LF_H": -9.95, "PFC_OK": -8.7, "PFC_PWM1H": -8.25, "PFC_PWM1L": -7.8, "PFC_PWM2L": -7.35, "PFC_PWM2H": -6.9,
            "PFC_PWM3H": -6.45, "PFC_PWM3L": -6.0, "PFC_LF_L": -5.55}
    row = lambda pin: -22.156 + 1.27 * ((pin - 1) // 2)  # noqa: E731
    # ---- J15 to the lanes -------------------------------------------------------------------------------------------------------------------
    start = {"PFC_PWM1H": [(.035, -13.485), (.8, -13.485), (1.1, -13.185), (1.1, -12.2), (5.05, -8.25)], "PFC_PWM2H": [(.035, -10.945), (1.3, -10.945), (5.345, -6.9)],
             "PFC_PWM3H": [(.035, -9.675), (.9, -9.675), (4.125, -6.45)], "PFC_LF_L": [(.035, -7.135), (.9, -7.135), (2.485, -5.55)],
             "PFC_PWM1L": [(6.05, -7.8)], "PFC_PWM2L": [(5.6, -7.35)], "PFC_PWM3L": [(4.6, -6.0)], "PFC_LF_H": [(7.0, -9.95)], "PFC_GATE_EN": [(7.5, -10.726)], "PFC_OK": [(8.0, -8.7)]}
    under = {"PFC_PWM1L": [(-1.235, -13.485), (-.6, -12.85), (1.0, -12.85), (6.05, -7.8)], "PFC_PWM2L": [(-1.235, -12.215), (-.6, -11.58), (1.0, -11.58), (5.23, -7.35), (5.6, -7.35)],
             "PFC_PWM3L": [(-1.235, -9.675), (-.6, -9.04), (1.0, -9.04), (4.04, -6.0), (4.6, -6.0)],
             "PFC_LF_H": [(-1.235, -8.405), (-.6, -7.77), (1.0, -7.77), (3.42, -5.35), (6.0, -5.35), (7.0, -6.35), (7.0, -9.95)],
             "PFC_GATE_EN": [(-1.235, -7.135), (-.6, -6.5), (1.4, -6.5), (3.0, -4.9), (6.2, -4.9), (7.5, -6.2), (7.5, -10.726)],
             "PFC_OK": [(1.1, -5.6), (2.25, -4.45), (6.4, -4.45), (8.0, -6.05), (8.0, -8.7)]}
    for n, p in under.items():
        track(n, I3, w, *p)
        via(n, start[n][0], **small)
    track("PFC_OK", I2, w, (.035, -5.865), (.835, -5.865), (1.1, -5.6))
    via("PFC_OK", (1.1, -5.6), **small)
    # ---- lanes, then down to the rows of J2 -----------------------------------------------------------------------------------------------------
    PIN = {"PFC_PWM1H": 27, "PFC_PWM1L": 30, "PFC_PWM2L": 29, "PFC_PWM2H": 32, "PFC_PWM3H": 31, "PFC_PWM3L": 34, "PFC_LF_L": 33}
    for k, (n, pin) in enumerate(reversed(PIN.items())):
        y0, x0 = LANE[n], 26.3 + .2 * k
        y1 = row(pin) - (.635 if pin % 2 == 0 else 0)
        path = [*start[n], (x0, y0), (x0 + y1 - y0, y1)]
        if pin % 2 == 0:
            track(n, I2, w, *path, (33.77, y1), (34.405, y1 + .635))
        else:
            track(n, I2, w, *path, (31.3, y1))
            via(n, (31.3, y1), **small)
            track(n, F, .2, (31.3, y1), (33.135, y1))
    track("PFC_GATE_EN", I2, w, *start["PFC_GATE_EN"], (33.135, -10.726))
    track("PFC_LF_H", I2, w, *start["PFC_LF_H"], (28.3, -9.95), (29.429, -8.821), (33.77, -8.821), (34.405, -9.456))
    track("PFC_OK", I2, w, *start["PFC_OK"], (28.5, -8.7), (29.014, -8.186), (31.3, -8.186))
    via("PFC_OK", (31.3, -8.186), **small)
    track("PFC_OK", F, .2, (31.3, -8.186), (33.135, -8.186))
    # ---- pull-downs on the bottom ---------------------------------------------------------------------------------------------------------------
    track("PFC_LF_H", B, .2, (7.0, -9.95), m["pad"]("R71", "2"))
    track("PFC_OK", B, .2, (8.0, -8.7), m["pad"]("R164", "1"))
    via("PFC_LF_L", (9.0, -5.55), **small)
    track("PFC_LF_L", B, .2, (9.0, -5.55), m["pad"]("R69", "2"))
    track("BOARD_ID", B, .2, (34.405, -10.726), (34.86, -11.18), m["pad"]("R168", "1"))
    track("PFC_IL_MEAS", B, .2, (.035, -2.055), (.54, -1.55), m["pad"]("R165", "1"))
    track("PFC_VCF1_MEAS", B, .2, (.035, -.785), (.77, -.05), m["pad"]("R166", "1"))
    track("PFC_VCF2_MEAS", B, .2, (.035, .485), (.42, .87), (5.155, .87), m["pad"]("R167", "1"))
    # ---- measuring lines ------------------------------------------------------------------------------------------------------------------------
    s = .15
    track("PFC_IL_MEAS", I2, s, (.035, -2.055), (1.0, -2.055), (3.055, 0), (30.0, 0), (31.5, 1.5), (32.5, 1.5))
    track("PFC_IL_MEAS", I2, w, (32.5, 1.5), (32.665, 1.339), (33.77, 1.339), (34.405, 1.974))
    track("PFC_VCF1_MEAS", I2, s, (.035, -.785), (1.0, -.785), (2.235, .45), (28.6, .45), (31.55, 3.4))
    via("PFC_VCF1_MEAS", (31.55, 3.4), **small)
    track("PFC_VCF1_MEAS", I3, w, (31.55, 3.4), (32.029, 3.879), (33.77, 3.879), (34.405, 3.244))
    track("PFC_VCF2_MEAS", I2, s, (.035, .485), (1.0, .485), (1.415, .9), (26.9, .9), (30.9, 4.9))
    via("PFC_VCF2_MEAS", (30.9, 4.9), **small)
    track("PFC_VCF2_MEAS", I3, w, (30.9, 4.9), (31.09, 5.09), (32.3, 5.09), (32.359, 5.149), (33.77, 5.149), (34.405, 4.514))
    # ---- lines of 5.2 that crossed In2 here: on the bottom now ---------------------------------------------------------------------------------------
    track("Net-(C63-Pad1)", B, .2, (29.6, -12.2), (29.6, -2.5), (28.1, -1.0))
    track("Net-(C11-Pad1)", B, .2, (30.4, -2.8), (30.4, 5.6))
    via("Net-(C11-Pad1)", (30.4, 5.6), d=.5, h=.3)
    # ---- 15 V reserve and the 5 V pins -----------------------------------------------------------------------------------------------------------------
    track("15V", B, .4, (.035, -3.325), m["pad"]("C79", "1"))
    track("5V", B, .4, (-1.235, -4.595), (.035, -4.595))
