"""Parts of the PFC plug-in board: the one place for values, footprints and order numbers.

    python3 tools/pfc/parts.py            write kicad_pfc/BOM.csv
    python3 tools/pfc/parts.py --check    fail if kicad_pfc/BOM.csv is out of date

Refdes: first two digits of the fast-leg parts = cell and position, 11 = cell 1 high side ... 32 = cell 3 low side;
4x slow leg, 5xx measurement, 6xx protection and 3.3 V, below 100 connector and power stage.
status: jlc / consigned / dnp / none (bare copper).
Footprints pfc_plugin:* are drawn by gen_footprints.py."""
import csv
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOM = os.path.join(ROOT, "kicad_pfc", "BOM.csv")
CELLS = ("11", "12", "21", "22", "31", "32")
R04, R06, R12 = (f"Resistor_SMD:R_{s}Metric" for s in ("0402_1005", "0603_1608", "1206_3216"))
C04, C06, C08, C12, C1210, C2220 = (f"Capacitor_SMD:C_{s}Metric" for s in ("0402_1005", "0603_1608", "0805_2012", "1206_3216", "1210_3225", "2220_5750"))
SO8, VS8, SO16W = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Package_SO:VSSOP-8_3x3mm_P0.65mm", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"


def cells(fmt, skip=()):
    return [fmt.format(c) for c in CELLS if c not in skip]


# refs, value, footprint, LCSC, MPN, status, note
TABLE = [
    # connectors
    (["J1", "J2", "J3", "J4"], "1x2 2.54", "pfc_plugin:Header_1x02_PZ254R-A40", "C42419921", "PZ254R-11-02P-A40", "jlc", "4 mm mating pins; main board socket 5.7 mm high, HX PM2.54-1x2P ZC H5.7"),
    (["J5"], "2x12 1.27", "pfc_plugin:Header_2x12_X1321WR", "C2881832", "X1321WR-2x12J-C40D18", "jlc", "main board X1321FVS-2x12-C43D48"),
    # power stage
    (cells("Q{}"), "EPC2019", "pfc_plugin:EPC2019_LGA-7", "C2836675", "EPC2019", "jlc", "200 V GaN, solder bars"),
    (["Q41", "Q42"], "IPL60R065P7", "pfc_plugin:PG-VSON-4_ThinPAK_8x8", "C537016", "IPL60R065P7AUMA1", "jlc", "ThinPAK 8x8"),
    (["C1", "C2", "C3", "C5", "C6", "C7"], "220n/450V", C1210, "C342700", "C3225X7T2W224KT000N", "jlc", "bus C1-C3, CF1 C5-C7"),
    (["C8", "C9", "C10"], "220n/250V", C12, "C342750", "C3216X7T2E224KT000N", "jlc", "CF2"),
    (["C4"], "2.2u/450V", C2220, "C445674", "C5750X6S2W225KT000N", "jlc", ""),
    (["D1", "D2"], "SMBJ150A", "Diode_SMD:D_SMB", "C123818", "SMBJ150A", "dnp", "start-up clamps, not needed with 220 nF (plan section 4)"),
    (cells("R{}6"), "100k", R12, "C3960492", "CRCW1206100KFKEAHP", "jlc", "0.75 W; "
     "one across each FET, but R316 and R326 in series across CF2 (no joint with SW): charges and balances CF1, CF2; 0.09 W average, 0.18 W while its FET stays off; needs R27 = 100R on the main board"),
    (["R1", "R2", "R3"], "10R", R06, "", "", "dnp", "snubber place for tests: 0.1 W, 20 pF at 300 kHz"),
    (["C11", "C12", "C13"], "20p/250V", C06, "", "", "dnp", "snubber place for tests"),
    (["L1"], "33u", "pfc_plugin:L_Coilcraft_AGP2923", "", "AGP2923-333KL", "consigned", "Coilcraft; through-hole"),
    (["U1"], "ACS733-20AB", SO16W, "C22383843", "ACS733KLATR-20AB-T", "consigned", "4 pcs at JLC on 2026-12-29; the 5 V ACS37035KLACTR-020B5 fits with the values of SENSOR_5V"),
    (["C14"], "100n", C04, "C1525", "CL05B104KO5NNNC", "jlc", ""),
    (["R4"], "82k", R04, "C137932", "RC0402FR-0782KL", "jlc", "sensor fault level 10.8 A"),
    (["R5"], "10k", R04, "C60490", "RC0402FR-0710KL", "jlc", ""),
    (["R6"], "470R", R04, "C114877", "RC0402FR-07470RL", "jlc", "sensor output takes 220 pF at most"),
    (["C16"], "220p", C04, "C307445", "CL05C221JB5NNNC", "jlc", "C0G"),
    (["R7"], "0R", R04, "C60485", "RC0402JR-070RL", "jlc", "sensor supply from 3.3 V"),
    (["R8"], "0R", R04, "C60485", "RC0402JR-070RL", "dnp", "sensor supply from 5 V, only with the 5 V sensor"),
    (["R9"], "0R", R04, "C60485", "RC0402JR-070RL", "jlc", "sensor output divider, 3.48k with the 5 V sensor"),
    (["R10"], "6.81k", R04, "C137945", "RC0402FR-076K81L", "dnp", "sensor output divider, only with the 5 V sensor"),
    (["C17", "C18"], "10u/10V", C06, "C2959727", "GRM188Z71A106KA73D", "jlc", "5 V at the connector"),
    (["C19"], "4.7u/25V", C06, "C417145", "GRM188C81E475KE11D", "jlc", "15 V at the connector"),
    # fast-leg cells
    (cells("DRV{}"), "Si8271GB-IS", SO8, "C5200239", "SI8271GB-IS", "jlc", "58 pcs at JLC on 2026-12-27"),
    (cells("PS{}", ("12",)), "UCC33420", "pfc_plugin:VSON-12_RAQ0012C", "", "UCC33420RAQR", "consigned", "the owner orders them"),
    (cells("R{}1"), "10R", R04, "C138066", "RC0402FR-0710RL", "jlc", "turn-on"),
    (cells("R{}2"), "2.2R", R04, "C327251", "RC0402FR-072R2L", "jlc", "turn-off"),
    (cells("R{}3"), "10k", R04, "C60490", "RC0402FR-0710KL", "jlc", "gate to source"),
    (cells("R{}4"), "4.7k", R04, "C105871", "RC0402FR-074K7L", "jlc", "beats the FPGA pull-up during configuration"),
    (cells("R{}5"), "47R", R04, "C137973", "RC0402FR-0747RL", "jlc", "input filter 2.2 ns"),
    (cells("C{}1"), "47p", C04, "C84706", "CL05C470JB5NNNC", "jlc", "input filter"),
    (cells("C{}2") + cells("C{}3"), "100n", C04, "C1525", "CL05B104KO5NNNC", "jlc", "driver supplies"),
    (cells("C{}4"), "1u", C04, "C528974", "GRM155Z71A105KE01D", "jlc", "driver output supply"),
    (cells("C{}5", ("12",)), "10u/10V", C06, "C2959727", "GRM188Z71A106KA73D", "jlc", "UCC33420 input"),
    (cells("C{}6", ("12",)) + cells("C{}7", ("12",)), "15n", C04, "C114405", "CC0402KRX7R9BB153", "jlc", "UCC33420 input and output, at the pins"),
    (cells("C{}8", ("12",)), "22u/10V", C08, "C907991", "GRM21BZ71A226ME15L", "jlc", "UCC33420 output"),
    # slow leg
    (["DRV41"], "UCC21520DWR", SO16W, "C601651", "UCC21520DWR", "jlc", ""),
    (["D41"], "S1M", "tube_psu:D_SMA_AC", "C64915", "S1M", "jlc", "bootstrap, 50 Hz"),
    (["R41"], "22R", R12, "C114943", "RC1206FR-0722RL", "jlc", "limits the first charge of C41 to 0.7 A"),
    (["C41"], "22u/25V", C12, "C20044576", "GRT31CC71E226ME13L", "jlc", "bootstrap for 10 ms"),
    (["C42", "C43"], "4.7u/25V", C08, "C98195", "CL21B475KAFNNNE", "jlc", "15 V"),
    (["C44", "C46"], "100n", C06, "C1591", "CL10B104KB8NNNC", "jlc", ""),
    (["C45"], "2.2n", C06, "C16033", "CL10B222KB8NNNC", "jlc", "dead-time pin"),
    (["R42", "R43", "R48"], "10k", R06, "C98220", "RC0603FR-0710KL", "jlc", ""),
    (["R47"], "100k", R06, "C14675", "RC0603FR-07100KL", "jlc", "gate to source of Q41; 10k would drain the bootstrap"),
    (["R44"], "49.9k", R06, "C114624", "RC0603FR-0749K9L", "jlc", "500 ns minimum dead time"),
    (["R45", "R46"], "22R", R06, "C107701", "RC0603FR-0722RL", "jlc", "slow-leg gates"),
    # measurement
    ([f"R5{i:02d}" for i in (1, 2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16, 21, 22, 23)], "330k 0.1%", R12, "C136885", "RT1206BRD07330KL", "jlc", "200 V each, 150 V at a 450 V bus"),
    (["R507", "R508", "R517", "R518", "R524"], "6.65k 0.1%", R06, "C861536", "RT0603BRD076K65L", "jlc", "6.72 mV/V"),
    (["R525"], "45.3R 0.1%", R06, "C861416", "RT0603BRD0745R3L", "jlc", "gives the plain DC+ divider the same 6.72 mV/V"),
    (["C501", "C502", "C511", "C512", "C521"], "120p 1%", C04, "C440164", "GRM1555C1H121FA01D", "jlc", "C0G, 200 kHz; 1 % because a mismatch turns the common-mode steps into an error"),
    (["R509", "R519"], "1k", R04, "C106235", "RC0402FR-071KL", "jlc", "48 kHz towards the ADC"),
    (["C503", "C513"], "3.3n", C04, "C1518207", "GRM1555C1H332JE01D", "jlc", "C0G"),
    (["U51", "U52"], "TLV9062", VS8, "C398356", "TLV9062IDGKR", "jlc", ""),
    (["C531", "C532"], "100n", C04, "C1525", "CL05B104KO5NNNC", "jlc", ""),
    # protection and 3.3 V
    (["U61", "U62", "U63"], "TLV3202", VS8, "C478075", "TLV3202AIDGKR", "jlc", "push-pull, about 50 ns"),
    (["D61", "D62", "D63"], "BAT54A", "Package_TO_SOT_SMD:SOT-23", "C92068", "BAT54ALT1G", "jlc", ""),
    (["U64"], "74LVC1G10", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "C485078", "SN74LVC1G10DCKR", "jlc", ""),
    (["U65"], "74LVC2G00", "Package_SO:VSSOP-8_2.3x2mm_P0.5mm", "C206109", "SN74LVC2G00DCUR", "jlc", ""),
    (["U66"], "74LVC2G04", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "C105251", "SN74LVC2G04DCKR", "jlc", ""),
    (["U67"], "TPS73033", "Package_TO_SOT_SMD:SOT-23-5", "C57424", "TPS73033DBVR", "jlc", ""),
    (["R601", "R603"], "12.7k", R04, "C138059", "RC0402FR-0712K7L", "jlc", "current limits"),
    (["R602", "R607", "R621", "R626"], "10k", R04, "C60490", "RC0402FR-0710KL", "jlc", ""),
    (["R604"], "20k 0.1%", R06, "C723637", "RT0603BRD0720KL", "jlc", "cell limit"),
    (["R605"] + [f"R61{i}" for i in range(8)], "10k 0.1%", R06, "C95204", "RT0603BRD0710KL", "jlc", ""),
    (["R606"], "1.18k", R04, "C273709", "RC0402FR-071K18L", "jlc", "bus limit"),
    (["R622"], "18k", R04, "C138044", "RC0402FR-0718KL", "jlc", "UCC33420 needs at least 18k"),
    (["R623"], "4.7k", R04, "C105871", "RC0402FR-074K7L", "jlc", ""),
    (["R625"], "100R", R04, "C106232", "RC0402FR-07100RL", "jlc", ""),
    (["C601", "C602", "C603", "C612"], "10n", C04, "C15195", "CL05B103KB5NNNC", "jlc", ""),
    (["C604", "C605", "C606", "C607", "C608", "C609"], "100n", C04, "C1525", "CL05B104KO5NNNC", "jlc", ""),
    ([f"C{n}" for n in range(613, 617)], "22p", C04, "C70464", "CL05C220JB5NNNC", "jlc", "C0G, at the inputs of U62: 0.11 us with 5k"),
    (["C610"], "1u", C04, "C528974", "GRM155Z71A105KE01D", "jlc", ""),
    (["C611"], "10u/10V", C06, "C2959727", "GRM188Z71A106KA73D", "jlc", ""),
    ([f"TP{n}" for n in range(1, 13)], "pad", "pfc_plugin:TestPad_D0.8", "", "", "none", "bare test pad on side B, nothing to fit"),
]
PARTS = {}
for refs, *rest in TABLE:
    for r in refs:
        assert r not in PARTS, r
        PARTS[r] = dict(zip(("value", "footprint", "lcsc", "mpn", "status", "note"), rest))

# The other sensor: 5 V, 100 mV/A. Divided by 0.662 it looks like the 3.3 V one (66.2 mV/A, 1.655 V at 0 A). It answers in 0.45 us
# instead of 0.2 us, so the current limit is 6 A instead of 7 A. ref: None = leave out, else (value, LCSC, MPN)
SENSOR_5V = {
    "U1": ("ACS37035-020B5", "", "ACS37035KLACTR-020B5"),
    "R7": None,
    "R8": ("0R", "C60485", "RC0402JR-070RL"),
    "R9": ("3.48k", "C185418", "RC0402FR-073K48L"),
    "R10": ("6.81k", "C137945", "RC0402FR-076K81L"),
    "R601": ("30.1k", "C138009", "RC0402FR-0730K1L"),
    "R602": ("8.06k", "C276278", "RC0402FR-078K06L"),
    "C16": ("47p", "C84706", "CL05C470JB5NNNC"),
}


def bom():
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["refs", "qty", "value", "footprint", "lcsc", "mpn", "status", "note"])
    for refs, *rest in TABLE:
        w.writerow([" ".join(refs), len(refs), *rest])
    return out.getvalue()


if __name__ == "__main__":
    if "--check" in sys.argv:
        ok = os.path.exists(BOM) and open(BOM).read() == bom()
        print("BOM.csv up to date" if ok else "BOM.csv is out of date, run tools/pfc/parts.py")
        sys.exit(not ok)
    open(BOM, "w").write(bom())
    print(f"wrote kicad_pfc/BOM.csv: {len(PARTS)} parts, {len(TABLE)} lines")
