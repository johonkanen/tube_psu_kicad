#!/usr/bin/env python3
"""Check the plug-in board schematic against tables written from PFC_FC_PLAN.md and the data sheets, not from the sheet scripts.

    python3 tools/pfc/check_schematic.py

Regenerated files equal, ERC clean, every net has exactly the expected pins, thresholds and part stress in range."""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "p2k")]
from p2k.sexpr import find, find_all, parse  # noqa: E402
from parts import PARTS, SENSOR_5V  # noqa: E402

CLI, SCH = os.path.join(ROOT, "tools", "p2k", "bin", "kicad-cli"), os.path.join(ROOT, "kicad_pfc", "pfc_plugin.kicad_sch")
bad = []


def expect(ok, text):
    print(("ok    " if ok else "WRONG ") + text)
    if not ok:
        bad.append(text)


# ---- expected nets: name -> "ref.pin ref.pin ..."; ref.* = R, C, L: one pin on each of its two nets, either way round
N = {}


def put(net, pins):
    N.setdefault(net, []).extend(pins.split())


gate_src = {"11": "C1P", "21": "C2P", "31": "SW", "32": "C2N", "22": "C1N", "12": "GND"}
drain = {"11": "DC+", "21": "C1P", "31": "C2P", "32": "SW", "22": "C2N", "12": "C1N"}
for c, s in gate_src.items():
    put(f"G{c}", f"Q{c}.1 R{c}1.* R{c}2.* R{c}3.*")
    put(drain[c], f"Q{c}.3 Q{c}.5")
    put("BAL3" if drain[c] == "SW" else drain[c], f"R{c}6.*")                      # R316 and R326 in series across CF2, no joint with SW (owner 2026-12-29)
    put("BAL3" if s == "SW" else s, f"R{c}6.*")
    put(s, f"Q{c}.2 Q{c}.4 Q{c}.6 Q{c}.7 R{c}3.* DRV{c}.5 C{c}3.* C{c}4.*")
    put(f"on{c}", f"DRV{c}.7 R{c}1.*")
    put(f"off{c}", f"DRV{c}.6 R{c}2.*")
    put(f"PFC_PWM{c[0]}{'HL'[int(c[1]) - 1]}", f"R{c}4.* R{c}5.*")
    put(f"in{c}", f"R{c}5.* C{c}1.* DRV{c}.1")
    put("GND", f"R{c}4.* C{c}1.* C{c}2.* DRV{c}.3")
    put("5V", f"DRV{c}.2 C{c}2.*")
    put("DRV_EN", f"DRV{c}.4")
    vdd = "5V" if c == "12" else f"VDD{c}"
    put(vdd, f"DRV{c}.8 C{c}3.* C{c}4.*")
    if c != "12":
        put(vdd, f"PS{c}.8 PS{c}.7 C{c}7.* C{c}8.*")
        put(s, f"PS{c}.9 PS{c}.10 PS{c}.11 PS{c}.12 C{c}7.* C{c}8.*")
        put("5V", f"PS{c}.2 C{c}5.* C{c}6.*")
        put("GND", f"PS{c}.3 PS{c}.4 PS{c}.5 PS{c}.6 C{c}5.* C{c}6.*")
        put("SUP_EN", f"PS{c}.1")
# power stage
put("DC+", "Q41.5 C1.* C2.* C3.* C4.* D1.1 J2.1 J2.2 R521.*")
put("GND", "Q42.3 Q42.4 Q42.2 C1.* C2.* C3.* C4.* D2.2 J3.1 J3.2 C11.*")
put("AC2", "Q41.2 Q41.3 Q41.4 Q42.5 J1.1 J1.2")
put("AC1", "J4.1 J4.2 U1.1 U1.2 U1.3 U1.4")
put("L_IN", "U1.5 U1.6 U1.7 U1.8 L1.*")
put("SW", "L1.* R3.*")
put("C1P", "C5.* C6.* C7.* D1.2 R501.*")
put("C1N", "C5.* C6.* C7.* D2.1 R504.* R1.* C12.*")
put("C2P", "C8.* C9.* C10.* R511.*")
put("C2N", "C8.* C9.* C10.* R514.* R2.* C13.*")
for n, p in (("s1", "R1.* C11.*"), ("s2", "R2.* C12.*"), ("s3", "R3.* C13.*")):
    put(n, p)
# current sensor (ACS733, ACS37035: 9 10 GND, 11 program to GND, 12 VIOUT, 13 FAULT, 14 VOC, 15 16 VCC)
put("VSENS", "U1.15 U1.16 C14.* R4.* R7.* R8.* R601.*")
put("+3V3", "R7.*")
put("5V", "R8.*")
put("GND", "U1.9 U1.10 U1.11 C14.* R5.* R10.* C16.*")
put("VOC", "U1.14 R4.* R5.*")
put("VIOUT", "U1.12 R9.*")
put("IL_S", "R9.* R10.* R6.* U61.2 U61.5")
put("nFAULT", "U1.13 D61.3 D62.3 D63.3 R621.* U64.6")
put("PFC_IL_MEAS", "R6.* C16.*")
# slow leg (UCC21520: 1 INA 2 INB 3 8 VCCI 4 GND 5 DIS 6 DT 9 VSSB 10 OUTB 11 VDDB 14 VSSA 15 OUTA 16 VDDA)
put("PFC_LF_H", "DRV41.1 R42.*")
put("PFC_LF_L", "DRV41.2 R43.*")
put("5V", "DRV41.3 DRV41.8 C44.* C17.* C18.* U67.1 U67.3 C610.*")
put("GND", "DRV41.4 DRV41.9 R42.* R43.* R44.* C45.* C44.* C46.* C42.* C43.* R48.* C17.* C18.* C19.* U67.2 C610.* C611.* C612.*")
put("DRV_DIS", "DRV41.5 U65.3 U66.3")
put("DT", "DRV41.6 R44.* C45.*")
put("15V", "DRV41.11 C42.* C43.* C46.* C19.* D41.A")
put("boot", "D41.C R41.*")
put("VDDA", "R41.* C41.* DRV41.16")
put("AC2", "C41.* DRV41.14 R47.*")
put("LFH_DRV", "DRV41.15 R45.*")
put("LFL_DRV", "DRV41.10 R46.*")
put("G41", "R45.* R47.* Q41.1")
put("G42", "R46.* R48.* Q42.1")
# measurement: C1P / C2P to +, C1N / C2N to -
for k, out, adc, (p, m, o) in ((0, "VCF1_S", "PFC_VCF1_MEAS", "321"), (1, "VCF2_S", "PFC_VCF2_MEAS", "567")):
    for a, b in ((1, 2), (2, 3), (4, 5), (5, 6)):
        put(f"m{k}{a}", f"R5{k}{a}.* R5{k}{b}.*")
    put(f"mp{k}", f"R5{k}3.* R5{k}8.* C5{k}2.* U51.{p}")
    put(f"mm{k}", f"R5{k}6.* R5{k}7.* C5{k}1.* U51.{m}")
    put(out, f"R5{k}7.* C5{k}1.* U51.{o} R5{k}9.*")
    put(adc, f"R5{k}9.* C5{k}3.*")
    put("GND", f"R5{k}8.* C5{k}2.* C5{k}3.*")
put("b1", "R521.* R522.*")
put("b2", "R522.* R523.*")
put("b3", "R523.* R524.* C521.* U52.3")
put("b4", "R524.* R525.*")
put("GND", "R525.* C521.* U51.4 U52.4 C531.* C532.* R605.* C603.*")
put("+3V3", "U51.8 U52.8 C531.* C532.* R604.*")
put("VBUS_S", "U52.1 U52.2 R612.* U63.6")
put("vt", "R604.* R605.* C603.* U52.5")
put("VTH", "U52.6 U52.7 R611.* R615.* U63.3")
# comparators: output low = fault
put("+3V3", "R606.* R621.* U61.8 U62.8 U63.8 U64.5 U65.8 U66.5 U67.5 C611.* " + " ".join(f"C{n}.*" for n in range(604, 610)))
put("GND", "R603.* R607.* R613.* R617.* R623.* R626.* C601.* C602.* U61.4 U62.4 U63.4 U64.2 U65.4 U66.2 " + " ".join(f"C{n}.*" for n in range(604, 610)))
put("ihi", "R601.* R602.* C601.* U61.3")
put("ilo", "R602.* R603.* C602.* U61.6")
put("VCF1_S", "R610.* R616.*")
put("VCF2_S", "R614.* U63.2")
put("c1+", "R610.* R611.* U62.3 C613.*")
put("c1-", "R612.* R613.* U62.2 C614.*")
put("c2+", "R614.* R615.* U62.5 C615.*")
put("c2-", "R616.* R617.* U62.6 C616.*")
put("GND", "C613.* C614.* C615.* C616.*")
for k, n in enumerate("GND +3V3 VCF1_S VCF2_S VBUS_S VTH SUP_EN GND IL_S nFAULT TRIP DRV_EN".split()):
    put(n, f"TP{k + 1}.*")
put("bov", "R606.* R607.* U63.5")
for d, u in (("D61", "U61"), ("D62", "U62"), ("D63", "U63")):
    put(d + "a", f"{d}.1 {u}.1")
    put(d + "b", f"{d}.2 {u}.7")
# latch
put("SUP_EN", "R622.* U64.1")
put("5V", "R622.*")
put("HOLD_N", "U64.3 U65.7")
put("TRIP", "U64.4 U65.2 U66.1")
put("OK_INT", "U66.6 U65.6 R625.*")
put("PFC_GATE_EN", "U65.1 U65.5 R623.*")
put("PFC_OK", "R625.*")
put("DRV_EN", "U66.4 R626.*")
put("NR", "U67.4 C612.*")
# connector: plan section 7, pin 18 now GND
J5 = {1: "PFC_PWM1H", 2: "PFC_PWM1L", 4: "PFC_PWM2L", 5: "PFC_PWM2H", 7: "PFC_PWM3H", 8: "PFC_PWM3L", 10: "PFC_LF_H", 11: "PFC_LF_L", 12: "PFC_GATE_EN",
      13: "PFC_OK", 15: "5V", 16: "5V", 17: "15V", 19: "PFC_IL_MEAS", 21: "PFC_VCF1_MEAS", 23: "PFC_VCF2_MEAS"}
for n in range(1, 25):
    put(J5.get(n, "GND"), f"J5.{n}")

POLAR = ("Q", "D", "U", "J", "PS", "DRV")


def key(ref, pin):
    return f"{ref}.{pin}" if ref.rstrip("0123456789") in POLAR else f"{ref}.*"


def read_netlist(t):
    f = os.path.join(t, "n.net")
    subprocess.run([CLI, "sch", "export", "netlist", "-o", f, SCH], check=True, capture_output=True)
    return parse(open(f).read())


def run(args):
    return subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True).returncode == 0


with tempfile.TemporaryDirectory() as t, ThreadPoolExecutor(5) as ex:
    rpt = os.path.join(t, "erc.rpt")
    jobs = [ex.submit(run, [os.path.join(HERE, s), "--check"]) for s in ("gen_symbols.py", "gen_footprints.py", "parts.py", "gen_schematic.py")]
    erc = ex.submit(subprocess.run, [CLI, "sch", "erc", "--severity-all", "-o", rpt, SCH], capture_output=True)
    net = ex.submit(read_netlist, t).result()
    for j, s in zip(jobs, ("symbols", "footprints", "BOM", "schematic")):
        expect(j.result(), f"{s} equal to the generator output")
    erc.result()
    text = open(rpt).read()
    expect("ERC messages: 0 " in text, "ERC: " + next(x for x in text.splitlines() if "ERC messages" in x).strip(" *"))

root = net if str(net[0]) == "export" else net[0]
comps = {find(c, "ref")[1]: find(c, "value")[1] for c in find_all(find(root, "components"), "comp")}
expect(comps == {r: p["value"] for r, p in PARTS.items()}, f"{len(comps)} parts, values as in parts.py")
real = {}
for n in find_all(find(root, "nets"), "net"):
    pins = sorted(key(find(p, "ref")[1], find(p, "pin")[1]) for p in find_all(n, "node"))
    real[find(n, "name")[1]] = pins
real = {n: p for n, p in real.items() if not n.startswith("unconnected-")}
want = {n: sorted(p) for n, p in N.items()}
by_pins = {tuple(p): n for n, p in real.items()}
wrong = [n for n, p in want.items() if tuple(p) not in by_pins]
expect(not wrong and len(want) == len(real), f"{len(real)} nets, {sum(map(len, real.values()))} pins equal to the {len(want)} expected nets")
for n in wrong:
    near = max(real, key=lambda r: len(set(real[r]) & set(want[n])))
    print(f"      {n} vs {near}: missing {sorted(set(want[n]) - set(real[near]))}, extra {sorted(set(real[near]) - set(want[n]))}")
named = [n for n, p in want.items() if tuple(p) in by_pins and n[0].isupper() and n not in ("VOC", "DT", "VDDA", "NR") and not n[:2] == "D6"
         and by_pins[tuple(p)].split("/")[-1] != n]
expect(not named, f"net names as in the plan {named or ''}")

# ---- numbers


def val(ref):
    return num(PARTS[ref]["value"])


def num(value):
    v = value.split()[0].split("/")[0]
    return float(v.rstrip("RkMpnu")) * {"R": 1, "k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6}[v[-1]]


gain = val("R507") / sum(val(r) for r in ("R504", "R505", "R506"))
low = val("R524") + val("R525")
gbus = low / (low + sum(val(r) for r in ("R521", "R522", "R523")))
vth = 3.3 * val("R605") / (val("R604") + val("R605"))
ladder = val("R601") + val("R602") + val("R603")
ihi, ilo = ((3.3 * x / ladder - 1.65) / 0.066 for x in (val("R602") + val("R603"), val("R603")))
bus = 3.3 * val("R607") / (val("R606") + val("R607")) / gbus
expect(abs(gbus / gain - 1) < 5e-4, f"DC+ divider and difference amplifiers: {1e3 * gbus:.3f} and {1e3 * gain:.3f} mV/V")
expect(161 < vth / gain < 169, f"cell limit {vth / gain:.1f} V (plan 165 V)")
expect(6.8 < ihi < 7.3 and abs(ihi + ilo) < 0.01, f"line current limit {ilo:.2f} / {ihi:.2f} A (plan 7 A)")
expect(435 < bus < 445, f"bus limit {bus:.0f} V (plan 440 V)")
expect(450 * gain < 3.2, f"450 V gives {450 * gain:.2f} V at the ADC (range 3.3 V)")
f200 = 1 / (6.2832 * val("R507") * val("C501"))
expect(180e3 < f200 < 220e3, f"fast pole {f200 / 1e3:.0f} kHz (plan 200 kHz)")
en = 5 - 5 * 10e-6 * val("R622")                               # five inputs of 10 uA
expect(val("R622") >= 18e3 and en > 2.1 * 1.2, f"SUP_EN {en:.2f} V with five UCC33420 (threshold 2.1 V)")
new = {r: num(x[0]) for r, x in SENSOR_5V.items() if x and r != "U1"}
g5 = new["R10"] / (new["R9"] + new["R10"])
top5, all5 = new["R602"] + val("R603"), new["R601"] + new["R602"] + val("R603")
i5 = [(5 * x / all5 - 2.5 * g5) / (0.1 * g5) for x in (top5, val("R603"))]
tau = (1 / (1 / new["R9"] + 1 / new["R10"]) + val("R6")) * new["C16"]
expect(abs(100 * g5 - 66) < 0.5 and abs(2.5 * g5 - 1.65) < 0.01 and 5.12 * g5 < 3.5, f"5 V sensor: {100 * g5:.1f} mV/A, {2.5 * g5:.3f} V at 0 A, at most {5.12 * g5:.2f} V")
expect(5.7 < min(i5[0], -i5[1]) and max(i5[0], -i5[1]) < 6.3, f"5 V sensor: line current limit {i5[1]:.2f} / {i5[0]:.2f} A (plan 6 A)")
expect(new["R9"] + new["R10"] >= 10e3 and tau < 0.15e-6, f"5 V sensor: load {(new['R9'] + new['R10']) / 1e3:.1f}k (at least 10k), delay of the divider {tau * 1e6:.2f} us")
expect(SENSOR_5V["R7"] is None and PARTS["R7"]["status"] == "jlc" and PARTS["R8"]["status"] == PARTS["R10"]["status"] == "dnp", "either R7 (3.3 V) or R8 (5 V) is fitted, never both")
expect(val("R4") / val("R5") < 9, f"sensor VOC {val('R5') / (val('R4') + val('R5')):.3f} x VCC (range 0.1-0.4)")
rbal = [val(f"R{c}6") for c in gate_src]
expect(len(set(rbal)) == 1 and 33e3 <= rbal[0] <= 100e3, f"balancing resistors all {rbal[0] / 1e3:.0f}k (balance_resistor_study.py d: 100k is the limit with 100 ohm in the main board)")
r27 = re.search(r'"Reference" "R27".*?"Value" "(\d+)R"', open(os.path.join(ROOT, "kicad_5_3", "05_pfc.kicad_sch")).read(), re.S)
expect(r27 and int(r27[1]) >= (100 if rbal[0] > 50e3 else 47), f"precharge resistor R27 of the main board {r27 and r27[1]} ohm, large enough for these balancing resistors")
tau = val("R610") / 2 * val("C613")
expect(tau < 0.15e-6, f"filter at the inputs of U62 {tau * 1e6:.2f} us")
expect(133.3 ** 2 / rbal[0] < 0.6 * 0.75, f"balancing resistor {133.3 ** 2 / rbal[0]:.2f} W while its FET stays off (0.75 W part)")
print("\nFAILED: " + str(len(bad)) if bad else "\nall checks passed")
sys.exit(bool(bad))
