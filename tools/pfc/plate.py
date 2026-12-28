"""Cooling plate, brackets and bars of the 5.3 board: the one place with their dimensions (used by plate_drawing.py, check_fit.py, plate_2d.py).

Main-board coordinates in mm: x east, y south, z above the main board. The PFC board stands at x 1.1 ... 2.7, y = -37 + u, z = v."""
T = 2.0
X0, X1 = 6.7, 8.7                                       # west face (bars, PFC board), east face (Q7, Q19, brackets)
Y0, Y1 = -69.2, 18.5                                    # north end 4 mm from the isolated UART, south end 0.25 mm inside the board edge
Z0, Z1 = 5.0, 95.0
SPACER, FOOT_T, LEG_T, LEG_TOP = 1.0, 3.0, 3.0, 26.0    # insulating sheet under the foot, L profile 25 x 25 x 3
# foot on the board: x0, y0, x1, y1; hole M3 for the nylon stud; both legs on the east face
FOOT = {"H4": (3.1, -43.1, X1 + LEG_T, -37.6), "H9": (X1, 8.0, 15.6, 16.0)}
STUD = {"H4": (5.84, -40.13), "H9": (13.0, 12.0)}
LEG_Z = (12.0, 21.0)
FET = {"Q7": -60.8, "Q19": -49.52}                      # y of pin 2
FET_Z = 17.0                                            # hole of the FullPAK: 12.6 above its lower edge, which then hangs at 4.4 (lead shoulders need 3.5)
BAR = 3.0                                               # width and height
BAR_Y, BAR_Z = (-21.2, -1.0), (22.05, 29.95)
BAR_SCREW_Y = (-15.0, -7.0)
STOP_Y = ((-17.5, -12.0), (-9.5, -5.0))
PEEK_Y, PEEK_Z = (-19.35, -3.6), 26.0


def holes():
    """name, X from the north end, Z from the lower edge, diameter, countersink (side, diameter) or None, use"""
    h = [(f"A{k + 1}", y - Y0, FET_Z - Z0, 2.9, None, f"{r}: M2.5 x 12, washer, nut on the west side") for k, (r, y) in enumerate(FET.items())]
    k = 0
    for b, f in FOOT.items():
        for z in LEG_Z:
            k += 1
            h.append((f"B{k}", (f[1] + f[3]) / 2 - Y0, z - Z0, 3.4, ("west", 6.3), f"bracket {b}: M3 x 5 countersunk"))
    h += [(f"C{k + 1}", y - Y0, PEEK_Z - Z0, 4.22, None, "press nut M3 (PEM S-M3-1), pressed in from the east side") for k, y in enumerate(PEEK_Y)]
    h += [(f"D{k + 1}", y - Y0, z - Z0, 2.2, ("east", 4.3), "bar: M2 x 4 countersunk") for k, (z, y) in enumerate((z, y) for z in BAR_Z for y in BAR_SCREW_Y)]
    return h
