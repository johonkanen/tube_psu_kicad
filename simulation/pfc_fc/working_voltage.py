#!/usr/bin/env python3
"""Working voltages across the primary / isolated barrier, 5.2 (diode bridge) against 5.3 (totem pole): TR3 and TR1.

    python3 simulation/pfc_fc/working_voltage.py

Isolated side earthed. Primary GND against earth: 5.2 the negative mains half-wave; 5.3 minus the bus for a whole half cycle while the slow leg ties
the neutral to DC+ (plug turned: line minus bus, lower rms). Square waves without ringing. rms decides creepage (basic 10 mm per 1000 V, material
group III, pollution degree 2, reinforced twice that), peak decides partial discharge (test at 1.5 x)."""
import numpy as np

V = 253 * 2 ** .5
th = np.linspace(0, 2 * np.pi, 2001)[:-1][:, None]
ph = np.linspace(0, 1, 1000, endpoint=False)[None, :]
CASES = (("5.2", 400., np.minimum(0, V * np.sin(th))), ("5.3", 400., np.where(np.sin(th) > 0, 0, -400.)),
         ("5.3, plug turned", 400., np.where(np.sin(th) > 0, V * np.sin(th) - 400, V * np.sin(th))),
         ("5.3 at the 440 V trip", 440., np.where(np.sin(th) > 0, 0, -440.)))


def worst(iso, pri, g):
    out = {}
    for s, v in iso.items():
        x = [v - u - g for u in pri.values()]
        out[s] = max(np.sqrt((q ** 2).mean()) for q in x), max(abs(q).max() for q in x)
    return out


def tr3(bus, v2=420., shift=.065):
    a, b = (ph < .5) * bus, ((ph - shift) % 1 < .5) * v2
    return {"420V": v2 + 0 * b, "pin 13, switch node": b, "pin 11, 210 V": v2 / 2 + 0 * b, "ISO_GND, pin 16": 0 * b}, {"GND": 0 * a, "DC+": bus + 0 * a, "pin 6": a, "pin 4": bus / 2 + 0 * a}


def tr1(bus, vr=15.7 * 104 / 16):                          # flyback at boundary conduction; vr = reflected voltage on 104 turns
    w = np.where(ph < vr / (vr + bus), bus, -vr)
    return ({"pin 5, -100 V winding": w * 84 / 104, "pin 8": w * 16 / 104, "pin 7": -w * 6 / 104, "pin 10": -w * 16 / 104},
            {"GND": 0 * w, "DC+": bus + 0 * w, "FL_C": bus - w})


if __name__ == "__main__":
    for part, f in (("TR3", tr3), ("TR1", tr1)):
        for name, bus, g in CASES:
            print(f"{part} {name}")
            for s, (rms, pk) in worst(*f(bus), g).items():
                print(f"    {s:24s}{rms:5.0f} Vrms {pk:5.0f} Vpk   creepage {rms * .02:5.1f} mm   PD test {1.5 * pk / 1e3:.2f} kVpk")
