#!/usr/bin/env python3
"""One command that says whether a board is fit to order.

    python3 kicad/gen/verify.py smd            # the JLCPCB-assembled board (default)
    python3 kicad/gen/verify.py tht
    python3 kicad/gen/verify.py smd --no-spice # skip the ngspice suite (faster; does not rewrite the report file)
    python3 kicad/gen/verify.py smd --accept-rows   # the number of rows per group has changed on purpose

It reads the ARTIFACTS: the .kicad_sch / .kicad_pcb / .kicad_pro / .kicad_dru files as KiCad's own
tools load them, and the order package. Exit code 0 = the run is complete and every row is ok.
The report goes to kicad/reports/verify-<profile>.txt (committed evidence); it names the board
file by its SHA-256 and says INCOMPLETE until the last check has ended.

Schematic and board come from one function, gen_kicad.build(): that the two agree says nothing about a
mistake made there. Until errata #58 the gate said "90 of 90" to 4 in 10 of such mistakes. So:
  independent      golden/by_hand.txt (every terminal's net, typed from the data sheets), the package
                   drawings, voltages and relations in this file, KiCad's ERC, DRC and parity test,
                   the audits of the finished copper (they measure the board file), the simulations
                   (their parts and wiring are typed by hand and compared with the schematic) and the
                   second tables in order_checks.py
  not independent  golden/<profile>.json was accepted from a generated state: it finds every CHANGE,
                   not a mistake that was there when it was accepted
gate_selftest.py plants faults and shows which of them these checks find. Not seen here: a change in gen_pcb.py (a part
moved, say) after which the board has not been built again; the board is then still the one before it, checked as it is.

  ERC           KiCad's rule check of both schematics (this board and the Class-A sheet): 0 violations;
                no name stands for two nets; the generator's own list of flaws in the drawing is empty
  DRC           0 errors, 0 warnings, 0 open connections with the JLCPCB limits and the .kicad_dru
                rules; every custom rule is shown to work; the few tests that the project leaves out
                are switched on in a copy and must find nothing either
  golden        schematic, board and project settings equal the accepted reference golden/<profile>.json
  by hand       every terminal is on the net that golden/by_hand.txt gives it, in the schematic
                and on the board; the words beside the wiring pads say the same
  parity        schematic == board: parts, values, footprints, "not fitted", nets, links; and gen_kicad.py would
                write the same circuit, notes, net classes and rules today
  packages      each lead of the ordered part goes into the hole wired for it: function, position,
                hole size, polarity mark; four mounting holes; mask and paste openings
  values        dividers, gains and the regulator voltage worked out from the part values; polarity and
                rated voltage of every electrolytic against the worst case; the voltages printed on the
                sheets beside the test points against the simulation
  silkscreen    every part labelled on the front, legal sizes, warnings where they are needed
  JLCPCB limits the project's DRC constraints are at or above JLCPCB's published ones
  grounding, ground loops, offsets, RF rules, crosstalk   layout_checks.py: the finished copper
  parts lists, real parts, order package                  order_checks.py: what gets ordered
  SPICE         spice_checks.py: the simulated circuit is the schematic's, the simulations run and
                their results are inside the limits
  WHOLE AMP     spice_checks_power.py: spice/results/full_amp.txt was calculated from this schematic (it
                takes minutes, so it is not made again here) and is inside its limits
"""
import argparse, collections, glob, hashlib, json, math, os, re, shutil, sys, tempfile, types
def options():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("profile", nargs="?", default="smd", choices=("smd", "tht"))
    ap.add_argument("--no-spice", action="store_true", help="skip the simulations; the report file stays as it is")
    ap.add_argument("--accept-rows", action="store_true", help="make this run's number of rows per group the expected one")
    return ap.parse_args()
if __name__ == "__main__" and not options().no_spice:      # before a module that does not load can end this run: the old report says "all passed"
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reports", f"verify-{options().profile}.txt"), "w") as f: f.write("verify.py was started\nINCOMPLETE: it stopped before the first check.\n")
from gate import ROOT, REPORTS, Report, Context, sh, sha256, quantity, result, num, write_atomic, sexpr, child, children
import golden, layout_checks, order_checks, spice_checks

ROWS = os.path.join(golden.DIR, "rows.json")

# ================================================================= data typed by hand
# ---- packages: which lead is where, and what it is. Seen from the component side, y down (as in
# KiCad), in millimetres, from the manufacturers' drawings; any origin, any angle, NEVER mirrored.
#   pins   pad number -> (what the data sheet calls this lead, x, y)
#   tol    how far a lead may sit from its pad's centre
#   lead   the lead's cross-section at the upper limits of the drawing (width, thickness) or (diameter,);
#          None for surface-mount parts
#   mark   what tells the solderer which way round: ("line" / "arc", x, y) = the middle of a stroke,
#          ("plus", pad) = a plus sign, ("word", text, pad) = that word; the last two stand nearest to that pad
def dip(names):
    """Dual in-line, 2.54 mm pitch, rows 7.62 mm apart, pins counted anticlockwise from the notch (TI 4040082, 4040049)."""
    n = len(names) // 2
    return {str(i + 1): (f, 0.0 if i < n else 7.62, 2.54 * (i if i < n else 2 * n - 1 - i)) for i, f in enumerate(names)}
def P(pins, tol, lead, mark): return dict(pins=pins, tol=tol, lead=lead, mark=mark)
SOT23 = ((-1.0, -0.95), (-1.0, 0.95), (1.0, 0.0))                      # physical pins 1, 2, 3 (onsemi case 318: 1.90 between 1 and 2, 3 opposite)
def sot23(order): return {pad: (f, *SOT23[i]) for i, (pad, f) in enumerate(order)}      # ((pad, function) of physical pin 1, 2, 3)
def inline(names, pitch): return {str(i + 1): (f, pitch * i, 0.0) for i, f in enumerate(names)}
PACKAGES = {
    # TI SNAS524A p.16, package NDH0005D, seen with the tab behind: leads 1, 3, 5 at 8.24-8.70 mm from the
    # tab's back face, 2 and 4 at 4.47 +/-0.23, 1.70 mm from lead to lead; 1.02 x 0.63 mm at most (errata #44)
    "TO-220-5_StaggerOdd_P3.4x4.0mm_Vertical_LM1875": P({"1": ("IN+", 0, 0), "2": ("IN-", 1.7, -4.0), "3": ("V-", 3.4, 0), "4": ("OUT", 5.1, -4.0), "5": ("V+", 6.8, 0)},
                                                        0.1, (1.02, 0.63), ("line", 3.4, -7.2)),
    # ST DS0433 Rev 22 p.2 (pins, seen with the tab behind: 1 left) and table 7: 0.88 x 0.70 mm at most (TI KCS0003B: 0.90 x 0.47)
    "TO-220-3_Vertical_D1.3mm": P(inline(("ADJ", "OUT", "IN"), 2.54), 0.1, (0.88, 0.70), ("line", 2.54, -3.27)),
    # Diodes DS39310 p.4: + ~ ~ - from the chamfered end, 3.56-4.06 mm pitch, 0.86 x 0.55 mm at most
    "Bridge_KBP_P3.81mm":      P(inline("+~~-", 3.81), 0.1, (0.86, 0.55), ("plus", "1")),
    # TI SLOS080W p.5 and p.8 (pins), 4040082 / 4040049 (0.53 x 0.25 mm)
    "DIP-8_W7.62mm":           P(dip("OUT1 IN1- IN1+ V- IN2+ IN2- OUT2 V+".split()), 0.1, (0.53, 0.25), ("arc", 3.81, -0.33)),
    "DIP-14_W7.62mm":          P(dip("OUT1 IN1- IN1+ V+ IN2+ IN2- OUT2 OUT3 IN3- IN3+ V- IN4+ IN4- OUT4".split()), 0.1, (0.53, 0.25), ("arc", 3.81, -0.33)),
    # PerkinElmer p.43: LED leads at one end, 1 = cathode. (Its case has the chamfered corner there, Xvive's at the ANODE, beside the
    # printed LED+: the board shows no corner, only K and +, errata #56.) Cell leads 5.08 mm apart at the other end; 0.64 mm square at most
    "VTL5C1":                  P({"1": ("LED_K", 0, -1.27), "2": ("LED_A", 0, 1.27), "3": ("LDR_1", 17.78, -2.54), "4": ("LDR_2", 17.78, 2.54)}, 0.1, (0.64, 0.64), ("word", "K", "1")),
    # onsemi MMBF5457, case 318 style 10: 1 drain, 2 source, 3 gate
    "SOT-23":                  P(sot23((("1", "D"), ("2", "S"), ("3", "G"))), 0.35, None, None),
    # onsemi MMBT3904, case 318 style 6: 1 base, 2 emitter, 3 collector. The pads carry the numbers of the TO-92 part's symbol
    "SOT-23_MMBT3904_as_EBC":  P(sot23((("2", "B"), ("1", "E"), ("3", "C"))), 0.35, None, None),
    # KiCad draws the cathode (pad 1) with a bar; Vishay 1N4001 p.4: 0.86 mm leads
    "D_SMA":                   P({"1": ("K", -2.0, 0), "2": ("A", 2.0, 0)}, 0.3, None, ("line", -3.51, 0)),
    # the diode of the MRB switch: 1N4148W in SOD-123, 1N4148 in DO-35 (Vishay 81857: leads of 0.55 mm at most)
    "D_SOD-123":               P({"1": ("K", -1.65, 0), "2": ("A", 1.65, 0)}, 0.3, None, ("line", -2.36, 0)),
    "D_DO-35_SOD27_P7.62mm_Horizontal": P({"1": ("K", 0, 0), "2": ("A", 7.62, 0)}, 0.1, (0.55,), ("line", 2.41, 0)),
    "D_DO-41_SOD81_P10.16mm_Horizontal": P({"1": ("K", 0, 0), "2": ("A", 10.16, 0)}, 0.1, (0.86,), ("line", 3.26, 0)),
    "LED_D3.0mm":              P({"1": ("K", 0, 0), "2": ("A", 2.54, 0)}, 0.1, None, ("line", -0.29, 1.16)),      # the flat side is the cathode
}
# The TO-92 outline carries two parts: 2N5457 / J113 (onsemi case 29 style 5: 1 drain, 2 source, 3 gate) and 2N3904
# (style 1: 1 emitter, 2 base, 3 collector), counted from the left with the flat side in front. Its holes also
# take the 0.64 mm square pins of a SOT-23 adapter, which are thicker than the 0.53 x 0.50 mm leads.
for _sym, _names in (("NJFET", "DSG"), ("NPN", "EBC")): PACKAGES["TO-92_Inline_Wide_D1.0mm", _sym] = P(inline(_names, 2.54), 0.1, (0.64, 0.64), ("line", 2.54, 1.85))
# parts that work either way round, or that are wired by the words beside their pads (by_hand.txt)
PLAIN = re.compile(r"[RC]_\d{4}_\d{4}Metric|R_Axial_\S+|C_Disc_\S+|D_SOD-523|Fuseholder_Clip-5x20mm_\S+|PTC_Radial_\S+|Inductor_MRB_\S+")
WIRED = re.compile(r"WirePad_\S+|TestPoint_\S+")
HOLE_MINUS = 0.08       # JLCPCB's tolerance for a finished hole: +0.13 / -0.08 mm

# ---- voltages (V): net -> (idle at 120 V mains, simulated: spice/full_amp.py; the highest it can stand at)
# Highest = 132 V mains (120 V + 10 %) and nothing drawing current. The AnTek AS-0524 gives 25.0 V per
# winding at 0 A and 120 V (its test sheet), so 27.5 V rms, 38.9 V peak, less 0.6 V for the one diode in the path:
# 38.3 V. There is no ripple without load, and with a load the voltage falls by more than the ripple's peak.
# (A transformer taken from the old amplifier has to be measured first: 26 V unloaded at 120 V is the most this table covers.)
# +17 V: the LM317's reference is 1.30 V at most and its adjust current 100 uA (data sheet p.8); with 1 % resistors the
# wrong way 1.30 x (1 + 3030 / 237.6) + 0.30 = 18.2 V. Mid-rails and the amplifier's bias are halves of their rails, + 1 %. A net
# that an op-amp drives can stand at its rail; a JFET's source at the largest cut-off voltage, 6.0 V. The LM1875's output stands
# higher than its bias by what the current of R_mute makes at R_fb: 19.9 / 2.2M x 220k = 2.0 V. AC_OK can at most reach
# R_det2 / (R_det1 + R_det2) of the peak. MUTE_G is at ground, or while the mute is closed at PA_GAIN. Not covered: a second fault.
RAW, REG = 38.3, 18.5
DC = {"GND": (0, 0), "PGND": (0, 0), "SPK_N": (0, 0), "SPK_P": (0, 0), "TKDRV": (0, 0), "TREM_S": (0, 0), "RF1": (0, 0),
      "VRAW": (33.2, RAW), "+33V5": (33.2, RAW), "+33V5_F": (33.1, RAW), "VREG_IN": (30.7, RAW),
      "+17V": (17.0, REG), "+17V_PRE": (16.9, REG), "ADJ17": (15.8, REG - 1.2), "VLED": (17.0, REG),
      "VBIAS_R": (8.5, 9.4), "VBIAS_T": (8.5, 9.4), "VBIAS_3": (8.5, 9.4), "BUFIN": (8.5, 9.4), "OBUF_P": (8.5, 9.4),
      "Q1D": (12.0, REG), "Q2D": (12.0, REG), "QRD": (12.0, REG), "Q1S": (1.08, 6.0), "Q2S": (1.08, 6.0), "QRS": (1.08, 6.0),
      "R_DRVO": (8.5, REG), "BLEND": (8.5, REG), "TREM_OUT": (8.5, REG), "LFO_OUT": (8.5, REG), "LFO_N": (8.5, REG), "MKN": (8.5, REG), "OBUF": (8.5, REG), "PA_IN": (8.5, REG),
      "MRB_FB": (8.5, REG), "MRB_G": (8.5, REG), "MRB_CTL": (17.0, REG),
      "DPT_B": (8.5, REG), "DPT_W": (8.5, REG), "QDRV": (0.8, 1.5), "FS_TREM": (0.8, 1.5),
      "PA_BREF": (15.7, 19.9), "PA_BIAS": (15.7, 19.9), "PA_INV": (15.7, 19.9), "PA_FOOT": (15.7, 19.9), "PA_OUT": (17.2, 21.9), "PA_GAIN": (15.6, RAW),
      "MUTE_G": (0.0, 19.9), "MUTE_B": (0.6, 0.8), "AC_OK": (22.0, 34.9)}   # (PA_GAIN follows the output, also when that hangs at the supply)
RESERVE = 1.2           # rated voltage of an aluminium electrolytic over the highest voltage across it
AT_ZERO = {"C_gain"}    # electrolytics with no voltage across them at rest: both ends follow the amplifier's bias (errata #66)
REVERSE = -1.0          # V: what an aluminium electrolytic stands for a moment the wrong way round

# ---- KiCad tests that the project files leave out: no others may be off, and check_left_out() switches these on in a
# copy to see that they hide nothing. All but the first came after KiCad 8 and are off by default there.
OFF = {"DRC": "lib_footprint_mismatch footprint_filters_mismatch track_not_centered_on_via tuning_profile_track_geometries",
       "ERC": "footprint_filter four_way_junction single_global_label"}

# ---- net classes by purpose: the custom rules and the autorouter know a net by its class only
CLASSES = {"HighCurrent": "AC1 AC2 BR_NEG VRAW +33V5 PGND PA_OUT ZOB SPK_P SPK_N",     # charging pulses, amplifier output, loudspeaker
           "TankDrive": "R_DRVO TKDRV TANK_IN",                                         # 3 V rms beside the 20 mV that come back
           "HiZ": "GUITAR_IN RF1 Q1G Q2G BUFIN JA JB JTA JTB JWB JWT JOUT TONE_OUT DRVP TANK_OUT RF2 QRG WET LFO_P WN1 OBUF_IN OBUF_P PA_BIAS PA_INV"}      # gates, op-amp inputs, wipers and what feeds them

# ---- JLCPCB's published limits (jlcpcb.com/capabilities/pcb-capabilities, multilayer, 1 oz, read
# 2026-11-11) against the constraint the project enforces in DRC: (project key, JLCPCB, note)
JLC_LIMITS = [
    ("min_track_width", 0.09, "track width / spacing 0.09 mm"), ("min_clearance", 0.09, "spacing"),
    ("min_via_diameter", 0.45, "vias under 0.45 mm cost extra (absolute minimum 0.25)"),
    ("min_through_hole_diameter", 0.3, "holes under 0.3 mm cost extra (absolute minimum 0.15)"),
    ("min_via_annular_width", 0.20, "annular ring: 0.20 recommended, 0.15 absolute"),
    ("min_hole_to_hole", 0.45, "pad hole to hole 0.45 (via to via 0.2)"),
    ("min_hole_clearance", 0.35, "PTH to track 0.35 recommended (0.28 min); inner-layer PTH hole to copper 0.3"),
    ("min_copper_edge_clearance", 0.40, "copper to a routed edge 0.2 + the 0.2 edge tolerance (V-cut 0.4)"),
    ("solder_mask_min_width", 0.10, "mask dam 0.10 (green)"),
    ("min_text_height", 1.0, "legend height 1.0"), ("min_text_thickness", 0.15, "legend stroke 0.15"),
]
# ---- words that must stand on the board beside a part, because the mistake they prevent is dangerous or expensive
WARNINGS = {"F1": ("T1.6A",), "IC_PA": ("TAB = PGND", "MICA"), "U1": ("TAB = +17V",), "JP_BR": ("ONLY WITHOUT", "CENTRE TAP"), "D1": ("K",), "D2": ("K",),
            "D_det": ("K",), "D_ref": ("K",), "D_mrb": ("K",), "LED_lim": ("K",), "LED_rate": ("K",)}

# ================================================================= checks
def some(items, n=6):
    """The first few items of a list, and how many more there are."""
    items = [str(x) for x in items]; return "; ".join(items[:n]) + (f"; and {len(items) - n} more" if len(items) > n else "")

def erc(sch, kept=None):
    """(no violation, what to say, [the report in kicad/reports/ `kept`, when it is not what KiCad says now])"""
    with tempfile.TemporaryDirectory() as d:
        r = sh(["kicad-cli", "sch", "erc", "--severity-all", "--exit-code-violations", "-o", os.path.join(d, "erc.rpt"), sch])
        text = open(os.path.join(d, "erc.rpt")).read()
    kinds = collections.Counter(re.findall(r"^\[(\w+)\]", text, re.M)); body = lambda t: t.split("\n", 1)[-1]      # (the first line has the date)
    old = [] if kept is None or os.path.exists(kept) and body(open(kept, encoding="utf-8").read()) == body(text) else [os.path.basename(kept)]
    return r.returncode == 0 and not kinds, f"{sum(kinds.values())} violations" + (f" {dict(kinds)}" if kinds else ""), old

def drc(pcb, *options):
    with tempfile.TemporaryDirectory() as d:
        r = sh(["kicad-cli", "pcb", "drc", "--severity-all", *options, "--format", "json", "-o", os.path.join(d, "drc.json"), pcb])
        if not os.path.exists(os.path.join(d, "drc.json")): raise RuntimeError(f"no DRC report: {r.stdout.strip()[-200:]}")
        return json.load(open(os.path.join(d, "drc.json")))

def check_erc(rep, ctx):
    report = os.path.join(REPORTS, f"{ctx.profile}-erc.rpt"); ok, text, old = erc(ctx.sch, report)
    rep.add("ERC", ok and not old, f"this board's schematic: {text}, as {os.path.basename(report)} says" if not old else f"this board's schematic: {text}; kicad/reports/{old[0]} says something else -- run check.sh {ctx.profile}")
    ok, text, _ = erc(os.path.join(ROOT, "kicad", "power_amp_classa.kicad_sch")); rep.add("ERC", ok, f"Class-A sheet (exploration only): {text}")
    n = ctx.net; twice = sorted({r for r, _ in n.twice})
    rep.add("ERC", n.pins and not twice, f"{len(n.fps)} references, none of them used twice" if not twice else f"used by two symbols: {some(twice)}")
    # A net's last name part is what the board knows it by. "/Preamp/Q2D" (a label that stays on its sheet) and "Q2D" (one that
    # does not) are two nets with one name: an open connection that no comparison by short name can see
    full = collections.defaultdict(set)
    for name in n.full.values(): full[name.split("/")[-1]].add(name)
    clash = [" / ".join(sorted(v)) for v in full.values() if len(v) > 1]
    rep.add("ERC", not clash, f"{len(full)} net names, none of them stands for two nets" if not clash else f"one name, two nets: {some(clash)}")

# The generators' own lists of what is wrong with their drawings (rows only when they offer such a list)
def check_drawings(rep, ctx):
    import gen_kicad
    gen_kicad.set_profile(ctx.profile); gen_kicad.COMPONENTS.clear(); gen_kicad.build()
    for f, good in (("layout_problems", "sheets: no text or symbol over another or outside the frame"), ("net_problems", "sheets: no net ends on a single pin")):
        if hasattr(gen_kicad, f): bad = getattr(gen_kicad, f)(); rep.add("ERC", not bad, good if not bad else f"sheets: {len(bad)} problems: {some(bad)}")

def check_labels(rep, ctx):
    import gen_pcb
    if hasattr(gen_pcb, "label_problems"):
        if hasattr(gen_pcb, "configure"): gen_pcb.configure(ctx.profile)
        bad = gen_pcb.label_problems(ctx.board); rep.add("silkscreen", not bad, "every reference stands nearer to its own part than to any other" if not bad else f"{len(bad)} references: {some(bad)}")

def check_drc(rep, ctx):
    d = drc(ctx.pcb, "--schematic-parity")
    c = collections.Counter((v["type"], v["severity"]) for v in d.get("violations", []))
    errs = {k[0]: n for k, n in c.items() if k[1] == "error"}; warns = {k[0]: n for k, n in c.items() if k[1] != "error"}
    un = len(d.get("unconnected_items", []))
    f = f"{ctx.profile}-drc.json"; read = lambda x: [x.get(k) for k in ("source", "violations", "unconnected_items")]      # (the kept report is made by check.sh)
    try: same = read(json.load(open(os.path.join(REPORTS, f)))) == read(d)
    except (OSError, ValueError): same = False
    rep.add("DRC", un == 0 and same, f"{un} unconnected" + (f"; kicad/reports/{f} says what KiCad says now" if same else f"; kicad/reports/{f} is missing or says something else -- run check.sh {ctx.profile}"))
    rep.add("DRC", not errs, f"{sum(errs.values())} errors {errs or ''}".strip())
    silk = {k: n for k, n in warns.items() if k.startswith("silk") or "text" in k}
    rep.add("DRC", not silk, f"{sum(silk.values())} silkscreen / text warnings {silk or ''}".strip())
    other = {k: n for k, n in warns.items() if k not in silk}
    rep.add("DRC", not other, f"{sum(other.values())} other warnings {other or ''}".strip())
    par = d.get("schematic_parity", []); kinds = dict(collections.Counter(v["type"] for v in par))
    rep.add("parity", "schematic_parity" in d and not par, f"KiCad's own comparison of schematic and board: {len(par)} differences {kinds or ''}".strip()
            + (f", e.g. {par[0]['description']}" if par else ""))
    pro = json.load(open(os.path.splitext(ctx.pcb)[0] + ".kicad_pro")); ds = pro["board"]["design_settings"]
    off = {k: {t for t, s in sev.items() if s == "ignore"} for k, sev in (("DRC", ds["rule_severities"]), ("ERC", pro["erc"]["rule_severities"]))}
    bad = [f"{k}: {t}" for k in off for t in sorted(off[k] - set(OFF[k].split()))]
    cls = {str(name): net.GetNetClassName() for name, net in ctx.board.GetNetsByName().items()}
    lost = [f"{n} is {cls.get(n, 'not on the board')}, not {c}" for c, ns in CLASSES.items() for n in ns.split() if cls.get(n) != c]
    rep.add("DRC", not lost, "net classes: " + ", ".join(f"{len(ns.split())} nets {c}" for c, ns in CLASSES.items()) + ", as typed by hand" if not lost else f"net classes: {some(lost)}")
    exc = len(ds.get("drc_exclusions", [])) + len(pro["erc"].get("erc_exclusions", []))
    rep.add("DRC", not bad and not exc, f"no finding excluded; {sum(map(len, off.values()))} tests left out, none but those that verify.py allows" if not bad and not exc
            else f"{exc} findings excluded; tests that must not be switched off: {some(bad) or '-'}")

def check_rules(rep, ctx):
    """The custom DRC rules are alive. KiCad drops a rule file with a syntax error without a word, and a rule whose
    condition names a net class that does not exist never applies: "0 errors" then means nothing. So: the same board
    with limits four times as strict must break every one of the rules. (How often is not told: KiCad tests in several
    threads, and on the same files it finds a few more or fewer from run to run.)"""
    base = os.path.splitext(ctx.pcb)[0]; dru = open(base + ".kicad_dru", encoding="utf-8").read(); rules = list(golden.custom_rules(base + ".kicad_dru"))
    def strict(text): return re.sub(r"\((min|max) ([\d.]+)mm\)", lambda m: f"({m[1]} {float(m[2]) * (4 if m[1] == 'min' else 0.25):g}mm)", text)
    def findings(text):
        with tempfile.TemporaryDirectory() as d:
            c = ctx.copy(d); open(os.path.splitext(c.pcb)[0] + ".kicad_dru", "w").write(text); return [v["description"] for v in drc(c.pcb)["violations"]]
    said = findings(strict(dru)); dead = []                             # ("rule 'hc_to_signal' clearance 1.6 mm; ...")
    mute = [r for r in rules if not any(re.search(rf"\b{re.escape(r)}\b", t) for t in said)]; usual = len(findings(dru)) if mute else 0
    for r in mute:      # KiCad lists 199 findings of a kind at most, and those about track widths do not name the rule. So this one alone strict: whatever is found more than usual is its doing
        start = re.search(rf'\(rule "?{re.escape(r)}"?\s', dru).start(); depth = 0
        for end in range(start, len(dru)):
            depth += {"(": 1, ")": -1}.get(dru[end], 0)
            if depth == 0: break
        if len(findings(dru[:start] + strict(dru[start:end + 1]) + dru[end + 1:])) <= usual: dead.append(r)
    rep.add("DRC", rules and not dead, f"{len(rules)} custom rules at work: with limits 4 x as strict each of them reports violations ({', '.join(rules)})"
            if rules and not dead else f"rules that never apply: {some(dead) or 'the rule file has none'}")

def check_left_out(rep, ctx):
    """The tests in OFF, switched on in a copy. lib_footprint_mismatch is off because of one thing only: the copper that a
    through-hole pad has no use for on the inner layers is removed on the board (rf_audit.py), not in the libraries. So the
    copy gets that copper back. Stock footprints are compared with the library installed here, which another version of
    KiCad may have changed: that is told, not judged (golden/<profile>.json holds their pads)."""
    with tempfile.TemporaryDirectory() as d:
        c = ctx.copy(d); f = os.path.splitext(c.pcb)[0] + ".kicad_pro"; pro = json.load(open(f)); n = {}
        for k, sev in (("DRC", pro["board"]["design_settings"]["rule_severities"]), ("ERC", pro["erc"]["rule_severities"])):
            n[k] = [t for t, s in sev.items() if s == "ignore"]; sev.update({t: "warning" for t in n[k]})
        json.dump(pro, open(f, "w")); pcbnew, b = c.pcbnew, c.board
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: p.SetRemoveUnconnected(False)
        pcbnew.SaveBoard(c.pcb, b, True); found = [v for v in drc(c.pcb)["violations"] if v["type"] in n["DRC"]]
        own = [v for v in found if v["type"] != "lib_footprint_mismatch" or "cambridge_reverb" in v["description"]]
        text = erc(c.sch)[1]; hidden = list(dict.fromkeys(f"{v['type']}: {v['description']}" for v in own)) + [f"ERC: {t}" for t in n["ERC"] if f"'{t}'" in text]
        rep.add("DRC", not hidden, f"the {sum(map(len, n.values()))} tests that the project leaves out find nothing when switched on in a copy" + (" (KiCad 8 has only the first of them)" if pcbnew.GetMajorMinorVersion() == "8.0" else "")
                + "; every footprint equals its library's" + (f" except {len(found)} stock ones (another version of KiCad?)" if found else "") if not hidden else f"hidden by tests that are left out: {some(hidden)}")

def check_golden(rep, ctx):
    want = golden.load(ctx.profile); name = f"golden/{ctx.profile}.json"
    for what, state in (("schematic", golden.schematic_state), ("board", golden.board_state), ("project settings", golden.project_state)):
        got = state(ctx); bad = golden.differences(want, got)
        lost = [s for s in got if s not in want]
        rep.add("golden", not bad and not lost, f"{what} = {name}: " + ", ".join(f"{len(got[s])} {s}" for s in got) if not bad and not lost
                else f"{what}: {len(bad) + len(lost)} differences from {name}: {some(bad + [s + ' has no reference' for s in lost])}")

def board_nets(ctx):
    """{(ref, pad number): net} of the board; a number whose pads are on different nets gets both names."""
    out = collections.defaultdict(set)
    for fp in ctx.board.GetFootprints():
        if not golden.bare(fp):
            for p in fp.Pads(): out[fp.GetReference(), p.GetNumber()].add(p.GetNetname() or "nothing")
    return {k: " and ".join(sorted(v)) for k, v in out.items()}

def check_by_hand(rep, ctx):
    table = golden.hand_table(ctx.profile); n = sum(map(len, table.values()))
    for what, nets, refs in (("schematic", ctx.pins, ctx.fps), ("board", board_nets(ctx), None)):
        bad = golden.hand_problems(table, nets, refs)
        rep.add("by hand", not bad, f"{what}: all {n} terminals of {len(table)} parts on the net typed in golden/by_hand.txt" if not bad
                else f"{what}: {len(bad)} terminals against golden/by_hand.txt: {some(bad)}")
    said = golden.pad_words(ctx.pcbnew, ctx.board)
    bad = [f"{r}.{p} says '{said.get(f'{r}.{p}', 'nothing')}', must say '{f}'" for r, e in table.items() if isinstance(e, dict) and WIRED.fullmatch(ctx.fps.get(r, "").split(":")[-1])
           for p, (f, _) in e.items() if said.get(f"{r}.{p}") != f]
    rep.add("by hand", said and not bad, f"the words beside {len(said)} wiring pads and test points name what is under them" if not bad else some(bad))

def check_parity(rep, ctx):
    n, b = ctx.net, ctx.board; fps = [f for f in b.GetFootprints() if not golden.bare(f)]; ref = lambda f: f.GetReference()
    on = {ref(f): f for f in fps}; twice = [r for r, k in collections.Counter(map(ref, fps)).items() if k > 1]
    bad = [f"only in the schematic: {r}" for r in sorted(set(n.fps) - set(on))] + [f"only on the board: {r}" for r in sorted(set(on) - set(n.fps))] + [f"twice on the board: {r}" for r in twice]
    rep.add("parity", n.fps and not bad, f"{len(n.fps)} parts in the schematic, {len(fps)} on the board" + (f"; {some(bad)}" if bad else ", the same ones"))
    both = [r for r in n.fps if r in on]
    bad = [f"{r}: footprint {on[r].GetFPIDAsString()}, schematic {n.fps[r]}" for r in both if on[r].GetFPIDAsString() != n.fps[r]]
    bad += [f"{r}: value {on[r].GetValue()}, schematic {n.vals[r]}" for r in both if on[r].GetValue() != n.vals[r]]
    bad += [f"{r}: {'not fitted' if on[r].IsDNP() else 'fitted'} on the board only" for r in both if on[r].IsDNP() != (r in n.dnp)]
    rep.add("parity", not bad, f"same footprint, value and 'not fitted' mark ({len(n.dnp)}) on every part" if not bad else some(bad))
    bp = board_nets(ctx); diff = [f"{r}.{p}: board {bp.get((r, p), 'no pad')}, schematic {n.pins.get((r, p), 'no net')}" for r, p in sorted(set(bp) | set(n.pins)) if bp.get((r, p)) != n.pins.get((r, p))]
    rep.add("parity", bp and not diff, f"{len(n.pins)} terminals in {len(set(n.pins.values()))} nets, the same on the board" if not diff else f"{len(diff)} terminals differ: {some(diff)}")
    links = [r for r in both if on[r].GetPath().AsString() != n.path[r]]
    rep.add("parity", not links, "every footprint is linked to its schematic symbol (\"Update PCB from Schematic\" keeps it)" if not links
            else f"{len(links)} footprints not linked to their schematic symbol: {some(links)}")

def check_source(rep, ctx):
    """The next build starts from gen_kicad.py. A change made there and not built yet, or made in KiCad and not there, shows here and not on the next board."""
    import gen_kicad as g
    g.set_profile(ctx.profile); g.COMPONENTS.clear(); sheets = g.build(); C = {c["ref"]: c for c in g.COMPONENTS if not c["ref"].startswith("#")}; n = ctx.net
    want = {(r, str(p)): net for r, c in C.items() for p, net in c["nets"].items()}
    bad = [f"{r}.{p}: sheet {n.pins.get((r, p), 'nothing')}, gen_kicad.py {want.get((r, p), 'nothing')}" for r, p in sorted(set(want) | set(n.pins)) if want.get((r, p)) != n.pins.get((r, p))]
    bad += [f"{r}: sheet {n.vals.get(r)} {n.fps.get(r)}, gen_kicad.py {c['value']} {c['fp']}" for r, c in sorted(C.items()) if (n.vals.get(r), n.fps.get(r)) != (c["value"], c["fp"])]
    # ... and the rest of what it writes: notes with the voltages at the test points, title blocks, net classes with their nets, rules. It writes all of it once more in a
    # temporary folder, and the CONTENT is compared: a sheet or project that somebody only saved in KiCad has another form, and nothing is wrong with it
    tree = os.path.dirname(ctx.sch) if ctx.profile == "tht" else os.path.dirname(os.path.dirname(ctx.sch)); keep = g.ROOT, g.OUTDIR; n_notes = 0
    def drawing(f): top = sexpr(open(f, encoding="utf-8").read())[0]; return collections.Counter(x[1] for x in children(top, "text")), child(top, "title_block")
    def classes(pcb): return {f"{x['pattern']} in {x['netclass']}" for x in json.load(open(os.path.splitext(pcb)[0] + ".kicad_pro", encoding="utf-8"))["net_settings"]["netclass_patterns"]}
    with tempfile.TemporaryDirectory(prefix="drawn_") as d:
        os.mkdir(os.path.join(d, "symbols"))
        for f in ("cambridge_reverb.kicad_pro", "cambridge_reverb.kicad_dru", "sym-lib-table", "fp-lib-table"): shutil.copy(os.path.join(tree, f), d)
        try:
            g.ROOT = d; g.set_profile(ctx.profile); g.write_files(sheets)
            for f in sorted(glob.glob(os.path.join(g.OUTDIR, "*.kicad_sch"))):
                name = os.path.basename(f); (notes, title), (there, title_there) = drawing(f), drawing(os.path.join(os.path.dirname(ctx.sch), name)); n_notes += sum(notes.values())
                bad += [f"{name}: gen_kicad.py has the note '{x[:60]}', the sheet has not" for x in notes - there] + [f"{name}: a note that is not in gen_kicad.py: '{x[:60]}'" for x in there - notes]
                if title != title_there: bad.append(f"{name}: another title block")
            pcb = os.path.join(g.OUTDIR, os.path.basename(ctx.pcb)); now, there = classes(pcb), classes(ctx.pcb)
            bad += [f"net class only in gen_kicad.py: {x}" for x in sorted(now - there)] + [f"net class only in the project: {x}" for x in sorted(there - now)]
            bad += [f"project (reference = what gen_kicad.py writes): {x}" for x in golden.differences(golden.project_state(types.SimpleNamespace(pcb=pcb)), golden.project_state(ctx))]
        finally: g.ROOT, g.OUTDIR = keep
    rep.add("parity", want and n_notes and not bad, f"gen_kicad.py draws these sheets today: the same {len(want)} terminals, {len(C)} values and footprints, {n_notes} notes, net classes and rules" if want and n_notes and not bad
            else f"the sheets are not what gen_kicad.py draws today: {some(bad)} -- run build.sh (it overwrites what was changed in KiCad and not in gen_kicad.py)")

def fit(want, got):
    """Shift and turn (no mirror image) that brings the points `want` best onto `got`: (that mapping, the largest miss)."""
    n = len(want); mean = lambda pts, i: sum(p[i] for p in pts) / n
    wx, wy, gx, gy = mean(want, 0), mean(want, 1), mean(got, 0), mean(got, 1)
    a = sum((w[0] - wx) * (g[0] - gx) + (w[1] - wy) * (g[1] - gy) for w, g in zip(want, got))
    b = sum((w[0] - wx) * (g[1] - gy) - (w[1] - wy) * (g[0] - gx) for w, g in zip(want, got)); r = math.hypot(a, b) or 1.0
    place = lambda p: (gx + (a * (p[0] - wx) - b * (p[1] - wy)) / r, gy + (b * (p[0] - wx) + a * (p[1] - wy)) / r)
    return place, max(math.dist(place(w), g) for w, g in zip(want, got))

def mark_problem(ctx, fp, mark, place, pads):
    """"" when the polarity mark is where it belongs, else what is wrong. `pads` = {number: centre in mm}."""
    pcbnew = ctx.pcbnew; mm = lambda p: (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)); mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    silk = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS]
    if mark[0] in ("line", "arc"):
        at = place(mark[1:]); kind = mark[0].capitalize()
        found = [mm(g.GetArcMid()) if kind == "Arc" else mid(mm(g.GetStart()), mm(g.GetEnd())) for g in silk if g.GetClass() == "PCB_SHAPE" and g.ShowShape() == kind]
        return "" if any(math.dist(f, at) <= 0.4 for f in found) else f"no {mark[0]} drawn at its marked end"
    if mark[0] == "word": found = [mm(g.GetBoundingBox().Centre()) for g in silk if g.GetClass() == "PCB_TEXT" and g.IsVisible() and g.GetText() == mark[1]]
    else:                                                               # a plus sign: the word "+", or two short strokes that cross in their middles
        found = [mm(g.GetBoundingBox().Centre()) for g in silk if g.GetClass() == "PCB_TEXT" and g.IsVisible() and g.GetText() == "+"]
        s = [(mm(g.GetStart()), mm(g.GetEnd())) for g in silk if g.GetClass() == "PCB_SHAPE" and g.ShowShape() == "Line"]
        s = [(mid(p, q), abs(p[0] - q[0]) < 0.01, math.dist(p, q)) for p, q in s if 0.4 <= math.dist(p, q) <= 2.5]
        found += [m for m, up, l in s if up and any(not u2 and abs(l - l2) < 0.05 and math.dist(m, m2) < 0.05 for m2, u2, l2 in s)]
    near = {min(pads, key=lambda n: math.dist(pads[n], f)) for f in found}
    return "" if near == {mark[-1]} else f"its '{mark[1] if mark[0] == 'word' else '+'}' stands at {'pad ' + ', '.join(sorted(near)) if near else 'no pad'}, not at pad {mark[-1]}"

def check_packages(rep, ctx):
    pcbnew, n = ctx.pcbnew, ctx.net; mm = pcbnew.ToMM
    func, place_, holes, marks, unknown, worst, tight, kinds, parts = [], [], [], [], [], (0, ""), (9, ""), set(), 0
    for fp in ctx.board.GetFootprints():
        if golden.bare(fp): continue
        ref, name = fp.GetReference(), fp.GetFPIDAsString().split(":")[-1]; pads = {p.GetNumber(): p for p in fp.Pads()}
        names = {p: n.pinname.get((ref, p), "") for p in pads}; sym = n.lib.get(ref, "")
        k = PACKAGES.get(name) or PACKAGES.get((name, sym))
        if name.startswith("CP_Radial"): k = P({"1": ("+", 0, 0), "2": ("-", float(re.search(r"_P([\d.]+)mm", name)[1]), 0)}, 0.1, None, ("plus", "1"))
        if k is None:
            # a two-pad part without named terminals may lie either way round; everything else must be in one of the tables
            if not WIRED.fullmatch(name) and not (PLAIN.fullmatch(name) and len(pads) == 2 and not any(names.values())): unknown.append(f"{ref} ({name})")
            continue
        parts += 1; kinds.add(name)
        if set(pads) != set(k["pins"]): func.append(f"{ref} has pads {', '.join(sorted(pads))}, the part has {', '.join(k['pins'])}"); continue
        for p, (f, _, _) in k["pins"].items():                         # (KiCad exports a pin called "~" without a name, and the "-" of an electrolytic has none)
            if names[p] != f and not (names[p] == "" and (f == "~" or (f == "-" and sym == "CP"))): func.append(f"{ref}.{p} takes the lead {f}, the symbol's pin is {names[p] or 'unnamed'}")
        at = {p: (mm(q.GetPosition().x), mm(q.GetPosition().y)) for p, q in pads.items()}; order = list(k["pins"])
        place, miss = fit([k["pins"][p][1:] for p in order], [at[p] for p in order]); worst = max(worst, (miss, ref))
        if miss > k["tol"]: place_.append(f"{ref}: a lead misses its pad by {miss:.2f} mm (limit {k['tol']}; mirrored or wrong footprint?)"); continue
        if k["lead"]:
            wide = math.hypot(*k["lead"]) if len(k["lead"]) == 2 else k["lead"][0]
            for p, q in pads.items():
                spare = mm(min(q.GetDrillSize().x, q.GetDrillSize().y)) - HOLE_MINUS - wide; tight = min(tight, (spare, f"{ref}: hole {mm(q.GetDrillSize().x):g} mm, lead {wide:.2f} mm"))
                if spare < 0: holes.append(f"{ref}.{p}: hole {mm(q.GetDrillSize().x):g} - {HOLE_MINUS} mm, lead up to {wide:.2f} mm across")
        if k["mark"]:
            why = mark_problem(ctx, fp, k["mark"], place, at)
            if why: marks.append(f"{ref}: {why}")
    A = lambda ok, text: rep.add("packages", ok, text)
    A(parts and not func, f"{parts} polarised or many-legged parts: each hole is wired as the lead that goes into it" if not func else some(func))
    A(parts and not place_, f"their leads meet the pads as in the package drawings, none mirrored (largest miss {worst[0]:.2f} mm, {worst[1]})" if not place_ else some(place_))
    A(parts and not holes, f"their holes at JLCPCB's lower tolerance still take the thickest lead (least room {tight[0]:.3f} mm, {tight[1]})" if not holes else some(holes))
    A(parts and not marks, "their polarity marks (cathode bar, plus sign, notch, flat, tab) are at the right end" if not marks else some(marks))
    A(not unknown, f"every footprint is known here ({len(kinds)} polarised kinds; the rest may be turned round or is wired by its label)" if not unknown
      else f"no drawing entered in verify.py for: {some(unknown)}")

def check_openings(rep, ctx):
    pcbnew, b = ctx.pcbnew, ctx.board; mm = pcbnew.ToMM; A = lambda ok, text: rep.add("packages", ok, text); bad, smd, tht = [], 0, 0
    for fp in b.GetFootprints():
        if fp.IsFlipped(): bad.append(f"{fp.GetReference()} is on the bottom side")
        for p in fp.Pads():
            on = lambda *ls: all(p.IsOnLayer(l) for l in ls); at = f"{fp.GetReference()}.{p.GetNumber()}"
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                smd += 1
                if not on(pcbnew.F_Mask): bad.append(f"{at}: solder mask over the pad")
                if not golden.bare(fp) and not on(pcbnew.F_Paste): bad.append(f"{at}: no solder paste")
            elif p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                tht += 1
                if not on(pcbnew.F_Mask, pcbnew.B_Mask): bad.append(f"{at}: solder mask over the pad")
                if not on(pcbnew.F_Cu, pcbnew.B_Cu): bad.append(f"{at}: no copper on one side")
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue
            m, s = p.GetSolderMaskExpansion(), p.GetSolderPasteMargin()          # what KiCad plots with: margins of the pad, the footprint AND the board
            if m < 0 or (m > pcbnew.FromMM(0.05) and not golden.bare(fp)): bad.append(f"{at}: mask opening {mm(m):+g} mm on every side of the pad")
            if p.IsOnLayer(pcbnew.F_Paste) and (s.x or s.y): bad.append(f"{at}: solder paste {mm(s.x):+g} / {mm(s.y):+g} mm on every side of the pad")
    A(smd + tht and not bad, f"all parts on the component side; {tht} plated holes open in the mask on both sides" + (f", {smd} surface pads open in mask" + " and (fiducials apart) paste" if smd else "") if not bad else some(bad))
    # the outline is a plain rectangle and an M3 hole stands 5.0 mm in from each corner: standoffs and lid are drilled to that
    e = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]; pts = [(mm(q.x), mm(q.y)) for d in e for q in (d.GetStart(), d.GetEnd())]
    x0, x1, y0, y1 = (f(p[i] for p in pts) for i in (0, 1) for f in (min, max)) if pts else (0, 0, 0, 0)
    want = {(round(x, 2), round(y, 2)) for x in (x0 + 5, x1 - 5) for y in (y0 + 5, y1 - 5)}
    holes = [(round(mm(p.GetPosition().x), 2), round(mm(p.GetPosition().y), 2), mm(p.GetDrillSize().x)) for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    ok = len(e) == 4 and {h[:2] for h in holes} == want and len(holes) == 4 and all(abs(h[2] - 3.2) < 0.01 for h in holes)
    A(ok, f"board {x1 - x0:g} x {y1 - y0:g} mm, four 3.2 mm mounting holes 5.0 mm in from its corners" if ok
      else f"board {x1 - x0:g} x {y1 - y0:g} mm ({len(e)} outline pieces), unplated holes at {some(sorted(holes)) or 'no place'}; wanted four of 3.2 mm at {some(sorted(want))}")

def check_values(rep, ctx):
    v = collections.defaultdict(lambda: float("nan"), {r: quantity(t) for r, t in ctx.vals.items()}); A = lambda ok, text: rep.add("values", ok, text)
    def between(lo, x, hi, text): A(lo <= x <= hi, text)
    r2 = v["R_reg2"] + (v["R_reg2b"] if "R_reg2b" in ctx.vals else 0.0)
    u = 1.25 * (1 + r2 / v["R_reg1"]) + 50e-6 * r2                      # TI SLVS044Z: 1.25 V reference, 50 uA adjust current (typical)
    between(16.5, u, 17.5, f"LM317 output {u:.2f} V from {v['R_reg1']:g} and {r2:g} ohm (16.5 .. 17.5)")
    g = 1 + v["R_fb"] / v["R_gain"]
    between(22.5, g, 23.5, f"power amplifier gain 1 + R_fb / R_gain = {g:.1f} (22.5 .. 23.5; the LM1875 is stable from 10 up)")
    halves = [("R_bias1", "R_bias2"), ("R_vbr1", "R_vbr2"), ("R_vbt1", "R_vbt2"), ("R_vb31", "R_vb32")]
    ratio = lambda hs: ", ".join(f"{a} / {b} = {v[a] / v[b]:.3g}" for a, b in hs) + " (each must be 1)"
    A(all(v[a] == v[b] for a, b in halves), "dividers that make half a supply: " + ratio(halves))
    a, b = v["R_foot"] * v["C_foot"], v["R_bias3"] * v["C_in_pa"]
    between(0.8, a / b, 1.25, f"the LM1875's two inputs follow its bias alike: {a * 1e3:.3g} ms at R_foot / C_foot, {b * 1e3:.3g} ms at R_bias3 / C_in_pa (ratio 0.8 .. 1.25; else the difference comes out 23 times larger, errata #66)")
    t = 0.5 * (1 + v["R_bias2"] / v["R_unmute"])                        # Q_unmute, a 2N3904, takes the 7 uA of R_mute from 0.5 V at its base on; 0.39 V at 60 C, 0.58 V at 0 C
    between(8.5, t, 10, f"the mute lets go when the amplifier's bias has risen to {t:.1f} V (8.5 .. 10: with a warm or a cold transistor still between the 7 V where the inputs of the LM1875 have settled and the 11 V that are left of the bias at 108 V mains when 4 ohm are overdriven; errata #66)")
    # each follower's + input sees half of the signal before it: beyond about 4 V from mid-rail a TL07x turns the signal over (errata #46)
    halves = [("R_ina", "R_inb"), ("R_drvser", "R_drvbias"), ("R_rf3", "R_obuf_b")]
    A(all(v[a] == v[b] for a, b in halves), "dividers that halve the signal in front of an op-amp: " + ratio(halves))
    g = 1 + v["R_mk1"] / v["R_mk2"]; between(3.9, g, 4.1, f"tone make-up gain 1 + R_mk1 / R_mk2 = {g:.2f} (3.9 .. 4.1)")
    g = 1 + v["R_lfo_fb1"] / v["R_lfo_fb2"]; between(3.3, g, 4.0, f"tremolo oscillator gain 1 + R_lfo_fb1 / R_lfo_fb2 = {g:.2f} (3.3 .. 4; it starts from 3 up, errata #48)")
    c = sum(v[r] for r in ctx.vals if r.startswith("C_mrb_600")); f = 1 / (2 * math.pi * math.sqrt(v["L1"] * c)) if v["L1"] * c > 0 else float("nan")
    between(580, f, 660, f"MRB resonance {f:.0f} Hz from L1 {v['L1']:g} H and {c * 1e9:.3g} nF (580 .. 660)")
    g = 1 + v["R_mrb_f"] / (v["R_mrb_s"] + 100); between(4.5, g, 6, f"MRB boost at that frequency 1 + R_mrb_f / (R_mrb_s + 100 ohm of coil) = {g:.1f}, less what the coil's core takes (4.5 .. 6; errata #67)")

def check_electrolytics(rep, ctx):
    net = board_nets(ctx); A = lambda ok, text: rep.add("values", ok, text); wrong, weak, least, n = [], [], (9, ""), 0
    for ref, sym in ctx.net.lib.items():
        if sym != "CP" and not ctx.fps[ref].split(":")[-1].startswith("CP_"): continue
        p, m = net.get((ref, "1"), "nothing"), net.get((ref, "2"), "nothing"); n += 1
        if p not in DC or m not in DC: wrong.append(f"{ref}: no voltage entered in verify.py for {p if p not in DC else m}"); continue
        if ref in AT_ZERO:
            low = num(result("full_amp.txt"), rf"^switch\.lowest_across\.{ref} = (-?[\d.]+) V$")
            if abs(DC[p][0] - DC[m][0]) > 0.5 or not low >= REVERSE: wrong.append(f"{ref} should rest at 0 V: {DC[p][0]} V on {p}, {DC[m][0]} V on {m}, lowest in the simulation {low:g} V (limit {REVERSE:g})")
        elif DC[p][0] <= DC[m][0] + 0.5: wrong.append(f"{ref}: + on {p} ({DC[p][0]} V), - on {m} ({DC[m][0]} V)")
        rated = re.search(r"/(\d+(?:\.\d+)?)V", ctx.vals[ref]); rated = float(rated[1]) if rated else 0.0; high = DC[p][1]
        if high: least = min(least, (rated / high, f"{ref}: {rated:g} V part, {high:g} V"))
        if rated < RESERVE * high: weak.append(f"{ref} on {p}: {f'rated {rated:g} V' if rated else 'no rated voltage in its value'}, up to {high:g} V")
    A(n and not wrong, f"{n} electrolytics: + on the more positive net; {', '.join(sorted(AT_ZERO))} rests at 0 V and never sees more than {-REVERSE:g} V the wrong way round" if not wrong else some(wrong))
    A(n and not weak, f"their rated voltage is at least {RESERVE} x the highest at 132 V mains without load (least {least[0]:.2f} x, {least[1]})" if not weak else some(weak))
    # an output clamp that conducts at idle is a short across the supply; D_ref would hold the amplifier's bias down;
    # D_mrb would tie the gate of Q_mrb to +17V, and the MRB would never come on
    d = [("D1", "+33V5", "PA_OUT", 10), ("D2", "PA_OUT", "PGND", 10), ("D_ref", "AC_OK", "PA_BREF", 5), ("D_mrb", "MRB_CTL", "MRB_G", 5)]
    bad = [f"{r}: cathode {net.get((r, '1'))}, anode {net.get((r, '2'))}" for r, _, _, u in d if not DC.get(net.get((r, "1")), (0, 0))[0] - DC.get(net.get((r, "2")), (0, 0))[0] >= u]
    A(not bad, "D1, D2, D_ref and D_mrb block at idle: " + ", ".join(f"{DC[k][0] - DC[a][0]:.1f} V across {r}" for r, k, a, _ in d) if not bad else some(bad))

def check_voltages(rep, ctx):
    """The table DC against the simulation of the whole amplifier (spice/full_amp.py), so that the two cannot drift apart."""
    sim = [(c, n, float(v)) for c, n, v in re.findall(r"^dc\.(\w+)\.(\S+) = (-?[\d.]+) V$", result("full_amp.txt"), re.M) if n in DC]
    idle = {n: v for c, n, v in sim if c == "120V"}; lost = [n for n in DC if n not in idle and n != "GND"]
    far, net = max(((abs(v - DC[n][0]), n) for n, v in idle.items()), default=(float("nan"), "-")); high = [f"{n} {v} V ({c}), entered {DC[n][1]} V" for c, n, v in sim if v > DC[n][1] + 0.3]
    rep.add("values", far <= 0.6 and not high and not lost, f"the voltages used here are those of spice/results/full_amp.txt: at most {far:.2f} V apart ({net}; limit 0.6), none simulated higher than its worst case here"
            if far <= 0.6 and not high and not lost else f"voltages typed in verify.py against spice/results/full_amp.txt: {some(([f'{net} is {far:.2f} V off'] if far > 0.6 else []) + high + ['no simulated value for ' + n for n in lost])}")

def check_test_points(rep, ctx):
    """What the sheets print beside the test points ("12.0 V (8.5 - 14)") against the same simulation: the voltage at 120 V mains, and those at 108 and
    132 V inside the brackets (which leave room for the parts' tolerances too). LFO moves: its text says how far, and no fixed voltage is right for it."""
    import gen_kicad as g
    sim = {(c, n): float(v) for c, n, v in re.findall(r"^dc\.(\w+)\.(\S+) = (-?[\d.]+) V$", result("full_amp.txt"), re.M)}; sim.update({(c, "GND"): 0.0 for c in ("108V", "120V", "132V")})
    bad, n = [], 0
    for _, ref, _, net, text in g.TEST_POINTS:
        if ref not in ctx.vals or text.startswith("swings"): continue
        n += 1; m = re.fullmatch(r"(\d+(?:\.\d+)?) V(?: \((\d+(?:\.\d+)?) - (\d+(?:\.\d+)?)\))?(?:, [^()]*)?", text); low, idle, high = (sim.get((c, net), float("nan")) for c in ("108V", "120V", "132V"))
        if not m: bad.append(f"{ref} on {net}: '{text}' cannot be compared; write it as in '12.0 V (8.5 - 14)' or '8.5 V, a remark'")
        elif not abs(float(m[1]) - idle) <= max(0.1, 0.015 * idle): bad.append(f"{ref} on {net}: '{text}', simulated {idle:g} V")
        elif m[2] and not (float(m[2]) - 0.5 <= low and high <= float(m[3]) + 0.5): bad.append(f"{ref} on {net}: '{text}', simulated {low:g} V at 108 V and {high:g} V at 132 V mains")
    rep.add("values", n and not bad, f"the voltages printed beside {n} test points are those of spice/results/full_amp.txt" if not bad else f"voltages printed beside the test points: {some(bad)}")

def check_silk(rep, ctx):
    pcbnew, b = ctx.pcbnew, ctx.board; missing, small = [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if golden.bare(fp): continue
        t = fp.Value() if ref.startswith("TP_") else fp.Reference()
        if not t.IsVisible() or t.GetLayer() != pcbnew.F_SilkS: missing.append(ref)
        elif pcbnew.ToMM(t.GetTextSize().y) < 1.0 - 1e-6 or pcbnew.ToMM(t.GetTextThickness()) < 0.15 - 1e-6: small.append(ref)
    rep.add("silkscreen", not missing, "every part labelled on the front silk" if not missing else f"no silk label: {some(missing, 10)}")
    rep.add("silkscreen", not small, "labels >= 1.0 mm high, >= 0.15 mm stroke (JLCPCB legend minimum)" if not small else f"too small: {some(small, 10)}")
    marks = [d.GetText() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS]
    said = {fp.GetReference(): " ".join(t for t, _ in golden.words(pcbnew, fp)) for fp in b.GetFootprints()}
    bad = [f"{r}: '{w}'" for r, ws in WARNINGS.items() for w in ws if w not in said.get(r, "")] + ([] if any("CAMBRIDGE" in m for m in marks) else ["the board's name"])
    rep.add("silkscreen", not bad, f"board name, fuse rating, live tabs, cathodes and the no-centre-tap link are marked ({sum(map(len, WARNINGS.values()))} words)" if not bad else f"missing on the silk: {some(bad)}")

def check_jlc(rep, ctx):
    pro = json.load(open(os.path.splitext(ctx.pcb)[0] + ".kicad_pro")); r = pro["board"]["design_settings"]["rules"]
    low = [f"{k} = {r.get(k)} (JLCPCB: {v}, {note})" for k, v, note in JLC_LIMITS if r.get(k, 0) < v - 1e-9]
    rep.add("JLCPCB limits", not low, f"all {len(JLC_LIMITS)} board constraints at or above JLCPCB's published limits (DRC enforces them)" if not low else some(low))
    gap = re.search(r"silk_clearance \(min ([\d.]+)mm\)", golden.custom_rules(os.path.splitext(ctx.pcb)[0] + ".kicad_dru").get("silk_to_pad", ""))
    rep.add("JLCPCB limits", gap and float(gap[1]) >= 0.15, f"silkscreen text at least {gap[1] if gap else 'no'} mm off every pad (rule silk_to_pad; JLCPCB 0.15)")

CHECKS = (("ERC", check_erc), ("ERC", check_drawings), ("DRC", check_drc), ("DRC", check_rules), ("DRC", check_left_out), ("golden", check_golden), ("by hand", check_by_hand), ("parity", check_parity), ("parity", check_source),
          ("packages", check_packages), ("packages", check_openings), ("values", check_values), ("values", check_electrolytics), ("values", check_voltages), ("values", check_test_points), ("silkscreen", check_silk), ("silkscreen", check_labels), ("JLCPCB limits", check_jlc))
MODULES = (("layout", layout_checks), ("order package", order_checks), ("SPICE", spice_checks))

# ================================================================= the run
def guarded(rep, module, group):
    """A check module's run(), with each of its check_... functions caught on its own: one that crashes costs one failed
    row, and the ones after it still run."""
    plain = {k: f for k, f in vars(module).items() if k.startswith("check_") and callable(f)}
    try:
        for k, f in plain.items(): setattr(module, k, lambda *a, _f=f, **kw: rep.guard(group, _f, *a, **kw))
        rep.guard(group, module.run, rep, rep.ctx)
    finally:
        for k, f in plain.items(): setattr(module, k, f)

def files(ctx):
    """What this report is about: board, schematic sheets, and the package that gets uploaded. The zip is still
    called ...-NOT-VERIFIED while build.sh runs this script; its contents do not change with the name."""
    out = [ctx.pcb] + sorted(f for f in glob.glob(os.path.join(ROOT, "production", ctx.profile, "*")) if f.endswith((".zip", ".csv")))
    out = [f"{os.path.relpath(f, ROOT).replace('-NOT-VERIFIED', '')}  sha256 {sha256(f)}" for f in out if os.path.exists(f)]
    sheets = sorted(glob.glob(os.path.join(os.path.dirname(ctx.sch), "*.kicad_sch")))
    out.insert(1, f"{os.path.relpath(os.path.dirname(ctx.sch), ROOT)}/*.kicad_sch  ({len(sheets)} sheets, `cat` in this order)  sha256 " + hashlib.sha256(b"".join(open(f, "rb").read() for f in sheets)).hexdigest())
    return out

def tools(ctx):
    first = lambda cmd, pat: (re.search(pat, sh(cmd).stdout) or ["", "?"])[1] if shutil.which(cmd[0]) else "missing"
    return f"KiCad {first(['kicad-cli', 'version'], r'([\d.]+)')}, pcbnew {ctx.pcbnew.GetBuildVersion()}, ngspice {first(['ngspice', '--version'], r'ngspice-([\d.]+)')}"

def check_rows(rep, ctx, accept):
    """A check that did not run leaves no failed row behind, so the number of rows per group is part of the reference."""
    want = json.load(open(ROWS)) if os.path.exists(ROWS) else {}; mode = "full" if ctx.spice else "no-spice"; n = rep.counts()
    old = want.get(ctx.profile, {}).get(mode, {}); diff = [f"{g}: {n.get(g, 0)} rows, expected {old.get(g, 0)}" for g in {**old, **n} if n.get(g, 0) != old.get(g, 0)]
    if accept:
        print("\n".join("  accepted: " + d for d in diff) or "  no change in the number of rows")
        want.setdefault(ctx.profile, {})[mode] = n
        write_atomic(ROWS, "{\n" + ",\n".join(f' "{p}": {{\n' + ",\n".join(f'  "{m}": {json.dumps(want[p][m])}' for m in ("full", "no-spice") if m in want[p]) + "\n }" for p in ("smd", "tht") if p in want) + "\n}\n")
        return []
    return diff

def main():
    a = options(); ctx = Context(a.profile, spice=not a.no_spice)
    head = [f"verify [{a.profile}]  (kicad/gen/verify.py)", *files(ctx), tools(ctx)]
    # a run without the simulations is not a complete one: it must not replace the committed report
    rep = Report(None if a.no_spice else os.path.join(REPORTS, f"verify-{a.profile}.txt"), head); rep.ctx = ctx
    print("\n".join(head), flush=True)
    for group, check in CHECKS: rep.guard(group, check, rep, ctx)
    for group, module in MODULES: guarded(rep, module, group)
    lost = check_rows(rep, ctx, a.accept_rows)
    if lost: rep.add("complete", False, f"the run is not the expected one: {some(lost, 12)}  (changed on purpose? verify.py {a.profile}{' --no-spice' if a.no_spice else ''} --accept-rows)")
    rep.finish(); print(rep.verdict())
    if a.no_spice:
        print(f"(--no-spice: kicad/reports/verify-{a.profile}.txt left as it is)")
        old = os.path.join(REPORTS, f"verify-{a.profile}.txt")
        if os.path.exists(old) and head[1] not in open(old).read(): print("(that report belongs to ANOTHER state of the board file)")
    sys.exit(1 if rep.fail or lost else 0)

if __name__ == "__main__":
    main()
