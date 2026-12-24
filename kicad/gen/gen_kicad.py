#!/usr/bin/env python3
"""Generate the schematic of the Vox Cambridge Reverb rebuild (KiCad 8, one root page and eight sheets).

This file IS the circuit: build() lists every part with its value, its footprint and the net on each
pin, and says where it sits on the page. The .kicad_sch files, the boards (gen_pcb.py) and the parts
lists (gen_bom.py) are made from it. Wires, flags and texts are placed by class Sheet from the net
names; `kicad-cli sch erc` and layout_problems() check the result.

    python3 kicad/gen/gen_kicad.py [--profile tht|smd]       # exit code 1 = do not use the result

Symbol coordinates are y-up, page coordinates y-down.
"""
import json, os, re, uuid

ROOT = os.path.join(os.path.dirname(__file__), "..")

# Build PROFILE: "tht" (the primary, all through-hole board, written to kicad/) or
# "smd" (the mixed variant: small passives + small semis on SMD footprints, power
# parts / cans / connectors / op-amps stay THT; written to kicad/smd/). One
# schematic source, two footprint maps -- set with set_profile() before build().
PROFILE = os.environ.get("CR_PROFILE", "tht")
OUTDIR = ROOT
def set_profile(profile):
    global PROFILE, OUTDIR
    assert profile in ("tht", "smd"), profile
    PROFILE = profile
    OUTDIR = ROOT if profile == "tht" else os.path.join(ROOT, "smd")
    os.makedirs(OUTDIR, exist_ok=True)
set_profile(PROFILE)

# ---- identities ----------------------------------------------------------------
# KiCad ties a footprint on the board to its symbol by the symbol's identifier, not by its
# reference. Until 2026-12 every run drew new random ones, so no board ever matched its own
# schematic: "Update PCB from schematic" would have deleted and re-placed every part (errata
# #61). Now an identifier is computed from what the thing IS (project, sheet file, reference,
# pin ...): the same circuit gives byte-identical files and the same links, however often and in
# whatever order the two profiles are generated.
ROOT_SCH = {"tht": "cambridge_reverb.kicad_sch", "smd": "cambridge_reverb_smd.kicad_sch"}
NS = uuid.UUID("6b1f0c52-7a0e-5d0c-9a53-1c4a0e6d2f10")     # fixed name space of this generator
def project(profile=None): return ROOT_SCH[profile or PROFILE][:-len(".kicad_sch")]
def uid(*key): return str(uuid.uuid5(NS, "/".join(map(str, key))))
def root_uuid(): return uid(project(), "root")

def NV(v):
    """Normalize a value string for a tidy/consolidated BOM (cosmetic only):
    drop the ' film' descriptor (footprint conveys it) and standardize resistor
    k-notation (2K2 -> 2.2k, 4K7 -> 4.7k, 100K -> 100k)."""
    s = v.strip().replace(" film", "")
    m = re.fullmatch(r'(\d+)K(\d+)', s)
    if m: return f"{m.group(1)}.{m.group(2)}k"
    if re.fullmatch(r'\d+K', s): return s[:-1] + "k"
    return s

# ----------------------------------------------------------------------------
# Primitive symbol database.
# pins: (number, name, ex, ey, ox, oy)  in SYMBOL (y-up) coords.
#   (ex,ey) = connection endpoint; (ox,oy) = outward unit vector.
# body: the drawing (y-up, mm): (x1,y1,x2,y2) = rectangle or straight line, ("poly", points[, filled]),
#   ("circle", x, y, r), ("arc", start, middle, end), ("text", string, x, y, size).
# len: length of the pins' own lines (2.54), to where the drawing begins.
# ----------------------------------------------------------------------------
def ang(ox, oy):
    # pin graphic is drawn from endpoint toward body = opposite of outward
    if (ox, oy) == (-1, 0): return 0
    if (ox, oy) == (1, 0):  return 180
    if (ox, oy) == (0, 1):  return 270
    if (ox, oy) == (0, -1): return 90
    raise ValueError((ox, oy))

def _ab(x): return [("1","~",-x,0,-1,0),("2","~",x,0,1,0)]        # the two pins of a part drawn lying down
_CIRCLE = ("circle", 0.64, 0, 3.17)                               # round a transistor
_DIODE = [("poly", [(-1.27,1.27),(-1.27,-1.27),(1.27,0),(-1.27,1.27)]), (1.27,-1.27,1.27,1.27)]
def _section(y, letter): return [("poly", [(-2.2,y+2.7),(-2.2,y-2.7),(3.0,y),(-2.2,y+2.7)]), ("text", letter, -0.7, y, 1.27)]   # one op-amp of a package
SYMS = {
 "R":  dict(ref="R", desc="Resistor", hide_nums=True, pins=_ab(5.08), body=[(-2.54,-0.9,2.54,0.9)]),
 "C":  dict(ref="C", desc="Unpolarized capacitor", hide_nums=True, pins=_ab(5.08), len=4.57,
            body=[(-0.51,-1.9,-0.51,1.9),(0.51,-1.9,0.51,1.9)]),
 "CP": dict(ref="C", desc="Polarized capacitor (pin1 +)", hide_nums=True, hide_names=True, len=4.18,
            pins=[("1","+",-5.08,0,-1,0),("2","~",5.08,0,1,0)],
            body=[(-0.9,-1.9,-0.4,1.9),("poly",[(0.4,-1.9),(0.4,1.9),(0.9,1.9),(0.9,-1.9),(0.4,-1.9)],True),(-2.3,1.2,-1.5,1.2),(-1.9,0.8,-1.9,1.6)]),
 "L":  dict(ref="L", desc="Inductor", hide_nums=True, pins=_ab(5.08),
            body=[("arc",(-2.54+1.27*i,0),(-1.905+1.27*i,0.75),(-1.27+1.27*i,0)) for i in range(4)]),
 # Diodes and LEDs follow the KiCad / IPC library convention: pin 1 = CATHODE, pin 2 = anode.
 # Every stock diode footprint (D_SMA, D_SOD-123, D_DO-41, LED_D3.0mm) puts the cathode
 # mark -- silk bar, "K", the LED's flat -- on pad 1. Until 2026-11 these two symbols were
 # numbered 1 = A / 2 = K, so on the board the anode net sat on the pad marked as the
 # cathode: built to the silkscreen (or by a pick-and-place machine), D1 and D2 would have
 # been a forward-biased short from +33V5 to GND (errata #25).
 "D":  dict(ref="D", desc="Diode (1=K 2=A, KiCad convention: pad 1 is the marked cathode)", hide_nums=False, hide_names=True, len=3.81,
            pins=[("2","A",-5.08,0,-1,0),("1","K",5.08,0,1,0)], body=_DIODE),
 "LED":dict(ref="D", desc="LED (1=K 2=A, KiCad convention: pad 1 is the cathode / flat side)", hide_nums=False, hide_names=True, len=3.81,
            pins=[("2","A",-5.08,0,-1,0),("1","K",5.08,0,1,0)],
            body=_DIODE + [("poly",[(-0.3+d,1.5),(0.6+d,2.6),(0.1+d,2.45),(0.6+d,2.6),(0.55+d,2.05)]) for d in (0,1.0)]),
 "ESD":dict(ref="D", desc="Bidirectional ESD / TVS diode (symmetrical: either way round)", hide_nums=True, pins=_ab(5.08), len=3.05,
            body=[("poly",[(-2.03,1.1),(-2.03,-1.1),(0,0),(-2.03,1.1)]),("poly",[(2.03,1.1),(2.03,-1.1),(0,0),(2.03,1.1)]),("poly",[(-0.5,-1.27),(0,-1.0),(0,1.0),(0.5,1.27)])]),
 "FUSE":dict(ref="F", desc="Fuse", hide_nums=True, pins=_ab(5.08), body=[(-2.54,-0.9,2.54,0.9),(-2.54,0,2.54,0)]),
 # Lug numbers as on a real pot seen from the shaft, lugs down: 1 = CCW end, 2 = wiper,
 # 3 = CW end. Every pot here is wired so that CLOCKWISE = more (louder, more reverb,
 # deeper, faster, boost). The two rheostats (speed gangs) tie 1 to the wiper, so the
 # resistance falls clockwise. Until 2026-11 volume / reverb / depth / speed had 1 and 3
 # swapped (clockwise = less) -- errata #29.
 "POT":dict(ref="RV", desc="Potentiometer (1 = CCW end, 2 = wiper, 3 = CW end)", hide_nums=False, hide_names=True,
            pins=[("1","1",-5.08,0,-1,0),("3","3",5.08,0,1,0),("2","W",0,-5.08,0,-1)],
            body=[(-2.54,-0.9,2.54,0.9),(0,-2.54,0,-0.95),("poly",[(-0.55,-1.9),(0.55,-1.9),(0,-0.95),(-0.55,-1.9)],True)]),
 # pin numbers follow the onsemi 2N5457 (TO-92) AND MMBF5457 (SOT-23) datasheets:
 # 1 = Drain, 2 = Source, 3 = Gate. (Before 2026-09 the symbol had 2 = G / 3 = S,
 # which on a real TO-92 2N5457 wires the gate to the source lead -- errata #18.)
 "NJFET":dict(ref="Q", desc="N-channel JFET (1=D 2=S 3=G, onsemi 2N5457/MMBF5457)", hide_nums=False, hide_names=True,
            pins=[("3","G",-5.08,0,-1,0),("1","D",2.54,5.08,0,1),("2","S",2.54,-5.08,0,-1)],
            body=[_CIRCLE,(0,-2.1,0,2.1),(-2.54,0,0,0),("poly",[(-1.4,0.6),(-1.4,-0.6),(-0.05,0),(-1.4,0.6)],True),
                  ("poly",[(0,1.27),(2.54,1.27),(2.54,2.54)]),("poly",[(0,-1.27),(2.54,-1.27),(2.54,-2.54)])]),
 "NPN":dict(ref="Q", desc="NPN BJT (1=E 2=B 3=C: onsemi 2N3904 TO-92; MMBT3904 goes on the EBC-renumbered SOT-23)", hide_nums=False, hide_names=True,
            pins=[("2","B",-5.08,0,-1,0),("3","C",2.54,5.08,0,1),("1","E",2.54,-5.08,0,-1)],
            body=[_CIRCLE,(0,-1.9,0,1.9),(-2.54,0,0,0),("poly",[(0,0.7),(2.54,2.54)]),("poly",[(0,-0.7),(2.54,-2.54)]),
                  ("poly",[(2.2,-2.3),(1.1,-2.05),(1.75,-1.25),(2.2,-2.3)],True)]),
 "BRIDGE":dict(ref="BR", desc="Bridge rectifier (KBP pin order: 1=+ 2=~ 3=~ 4=-)", hide_nums=False,
            pins=[("2","~",-7.62,0,-1,0),("3","~",7.62,0,1,0),
                  ("1","+",0,7.62,0,1),("4","-",0,-7.62,0,-1)],
            body=[("poly",[(-5.08,0),(0,5.08),(5.08,0),(0,-5.08),(-5.08,0)]),("poly",[(-1.1,-1.0),(1.1,-1.0),(0,1.0),(-1.1,-1.0)]),
                  (-1.1,1.0,1.1,1.0),(0,-2.2,0,-1.0),(0,1.0,0,2.2)]),
 "LM317":dict(ref="U", desc="LM317 adj regulator (3=IN 2=OUT 1=ADJ)", hide_nums=False,
            pins=[("3","IN",-10.16,0,-1,0),("2","OUT",10.16,0,1,0),("1","ADJ",0,-7.62,0,-1)],
            body=[(-7.62,-5.08,7.62,5.08)]),
 "LM1875":dict(ref="U", desc="LM1875 power amp (1=+ 2=- 4=OUT 5=V+ 3=V-)", hide_nums=False, hide_names=True, len={"5": 5.71, "3": 5.71},
            pins=[("1","IN+",-10.16,5.08,-1,0),("2","IN-",-10.16,-5.08,-1,0),
                  ("4","OUT",10.16,0,1,0),("5","V+",0,10.16,0,1),("3","V-",0,-10.16,0,-1)],
            body=[("poly",[(-7.62,8.89),(-7.62,-8.89),(7.62,0),(-7.62,8.89)]),(-6.6,5.08,-5.4,5.08),(-6.0,4.48,-6.0,5.68),(-6.6,-5.08,-5.4,-5.08)]),
 "OPAMP8":dict(ref="U", desc="Dual op-amp (TL072 DIP-8 pinout)", hide_nums=False,
            pins=[("2","IN1-",-10.16,10.16,-1,0),("3","IN1+",-10.16,5.08,-1,0),
                  ("5","IN2+",-10.16,-5.08,-1,0),("6","IN2-",-10.16,-10.16,-1,0),
                  ("1","OUT1",10.16,7.62,1,0),("7","OUT2",10.16,-7.62,1,0),
                  ("8","V+",0,15.24,0,1),("4","V-",0,-15.24,0,-1)],
            body=[(-7.62,-12.7,7.62,12.7)] + _section(7.62,"A") + _section(-7.62,"B")),
 "TP":  dict(ref="TP", desc="Test point (header pin / wire loop)", hide_nums=True, hide_names=True, len=1.84,
            pins=[("1","1",2.54,0,1,0)],
            body=[("circle",0,0,0.7)]),
 "OPAMP14":dict(ref="U", desc="Quad op-amp (TL074 DIP-14 pinout)", hide_nums=False,
            pins=[p for (y, a, b, o, n) in ((22.86,"3","2","1",1),(7.62,"5","6","7",2),(-7.62,"10","9","8",3),(-22.86,"12","13","14",4))
                    for p in ((a,f"IN{n}+",-10.16,y+2.54,-1,0),(b,f"IN{n}-",-10.16,y-2.54,-1,0),(o,f"OUT{n}",10.16,y,1,0))]
                 + [("4","V+",0,33.02,0,1),("11","V-",0,-33.02,0,-1)],
            body=[(-7.62,-30.48,7.62,30.48)] + _section(22.86,"A") + _section(7.62,"B") + _section(-7.62,"C") + _section(-22.86,"D")),
 "LINK": dict(ref="JP", desc="Wire link / jumper (2 pads): fitted or left open as a build option", hide_nums=True,
            pins=[("1","1",-5.08,0,-1,0),("2","2",5.08,0,1,0)], hide_names=True,
            body=[("circle",-2.04,0,0.5),("circle",2.04,0,0.5),("arc",(-1.7,0.5),(0,1.3),(1.7,0.5))]),
 "SW_SPST":dict(ref="SW", desc="SPST toggle switch (panel)", hide_nums=True, hide_names=True,
            pins=[("1","1",-5.08,0,-1,0),("2","2",5.08,0,1,0)],
            body=[("circle",-2.04,0,0.5),("circle",2.04,0,0.5),(-1.6,0.25,1.6,1.6)]),
 "PWR_FLAG":dict(ref="#FLG", desc="Power flag", hide_nums=True, hide_names=True, power=True, len=0,
            pins=[("1","pwr",0,0,0,-1)], body=[(0,0,0,1.27),("poly",[(0,1.27),(-1.02,1.9),(0,2.54),(1.02,1.9),(0,1.27)])]),
 "JACK":dict(ref="J", desc="1/4in input jack (1=Tip 2=Sleeve)", hide_nums=False,
            pins=[("1","T",5.08,2.54,1,0),("2","S",5.08,-2.54,1,0)],
            body=[(-2.54,-3.81,2.54,3.81)]),
 "SPEAKER":dict(ref="LS", desc="10in speaker (1=+ 2=-)", hide_nums=False,
            pins=[("1","+",-5.08,2.54,-1,0),("2","-",-5.08,-2.54,-1,0)],
            body=[(-2.54,-3.81,0,3.81),("poly",[(0,1.9),(2.54,3.81),(2.54,-3.81),(0,-1.9)])]),
 "XFMR":dict(ref="T", desc="Power transformer secondary (off-board)", hide_nums=False,
            pins=[("1","A",7.62,10.16,1,0),("2","CT",7.62,0,1,0),("3","B",7.62,-10.16,1,0)],
            body=[(-5.08,-12.7,5.08,12.7)] + [("arc",(-0.6,10.16-2.54*i),(-1.87,8.89-2.54*i),(-0.6,7.62-2.54*i)) for i in range(8)] + [(-2.9,-10.16,-2.9,10.16),(-3.5,-10.16,-3.5,10.16)]),
 # Ground and rail symbols: they join every pin of their net on every sheet. Two different grounds
 # on purpose: the triangle is the SIGNAL ground (the planes), the bars are the POWER ground, and
 # only the two 0R links R_spk_rtn and R_gnd connect them (errata #32).
 "GND": dict(ref="#PWR", desc="Signal ground (the planes)", hide_nums=True, hide_names=True, power=True, len=0, pins=[("1","GND",0,0,0,1)],
            body=[(0,0,0,-1.27),("poly",[(-1.27,-1.27),(1.27,-1.27),(0,-2.54),(-1.27,-1.27)])]),
 "PGND":dict(ref="#PWR", desc="Power ground (reservoir, speaker and output-stage currents)", hide_nums=True, hide_names=True, power=True, len=0, pins=[("1","PGND",0,0,0,1)],
            body=[(0,0,0,-1.27),(-1.27,-1.27,1.27,-1.27),(-0.85,-1.9,0.85,-1.9),(-0.4,-2.53,0.4,-2.53)]),
 "+17V":dict(ref="#PWR", desc="Regulated supply of the op-amps", hide_nums=True, hide_names=True, power=True, len=0, pins=[("1","+17V",0,0,0,-1)],
            body=[(0,0,0,1.27),("poly",[(-0.76,1.27),(0,2.54),(0.76,1.27)])]),
 "+33V5":dict(ref="#PWR", desc="Main supply, behind the fuse F1", hide_nums=True, hide_names=True, power=True, len=0, pins=[("1","+33V5",0,0,0,-1)],
            body=[(0,0,0,1.27),("poly",[(-0.76,1.27),(0,2.54),(0.76,1.27)])]),
}
def pin_len(libsym, num):
    L = SYMS.get(libsym, {}).get("len", 2.54)
    return L.get(num, 2.54) if isinstance(L, dict) else L

# Electrical pin types: KiCad's ERC can only find what the pins admit to being. Until 2026-12 every
# pin here was "passive" and every rail carried a flag, so two shorted outputs, an open supply pin
# or a floating input all passed with 0 violations (errata #61). LM317 IN is an "input", not a
# supply pin: on the Class-A sheet the same part hangs on an amplifier output as a current sink.
# The transformer's leads and the bridge's + and - are supply OUTPUTS: that also makes the bridge's
# "-" on the centre tap (errata #26: a shorted half-winding) an ERC error.
TYPES = {"LM317": dict(IN="input", OUT="power_out", ADJ="input"), "NJFET": dict(G="input"), "NPN": dict(B="input"),
         "XFMR": dict(A="power_out", B="power_out", CT="power_out"), "BRIDGE": {"+": "power_out", "-": "power_out"},
         "PWR_FLAG": dict(pwr="power_out"), **{r: {r: "power_in"} for r in ("GND", "PGND", "+17V", "+33V5")}}
def pin_type(libsym, name):
    if libsym in ("OPAMP8", "OPAMP14", "LM1875"):
        return "output" if name.startswith("OUT") else "input" if name.startswith("IN") else "power_in"
    return TYPES.get(libsym, {}).get(name, "passive")

def sym_body(name, libname=None):
    s = SYMS[name]
    title = libname or name      # top symbol id (may be "lib:Name" when embedding)
    child = name                 # child unit symbols always use the BARE name
    rail = s["ref"] == "#PWR"
    font = lambda z: f'(effects (font (size {z} {z}))'
    hid = f'{font(1.27)} hide)'
    out = [f'  (symbol "{title}"{" (power)" if rail else ""}{" (pin_numbers hide)" if s.get("hide_nums") else ""} (pin_names (offset 0.254){" hide" if s.get("hide_names") else ""}) (in_bom yes) (on_board yes)']
    x0, y0, x1, y1 = body_box(name)
    out.append(f'    (property "Reference" "{s["ref"]}" (at 0 {num(y1 + 3.1)} 0) {hid if s["ref"][0] == "#" else font(1.27) + ")"})')
    out.append(f'    (property "Value" "{name if rail else title}" (at 0 {num(y1 + 1.0 if rail and y1 > 0 else y0 - 1.0)} 0) {font(1.27)}))')
    out.append(f'    (property "Footprint" "" (at 0 0 0) {hid})')
    out.append(f'    (property "Datasheet" "" (at 0 0 0) {hid})')
    out.append(f'    (property "ki_description" "{s["desc"]}" (at 0 0 0) {hid})')
    if s.get("power"):
        out.append(f'    (property "ki_keywords" "power-flag" (at 0 0 0) {hid})')
    out.append(f'    (symbol "{child}_0_1"')      # the drawing
    pen = '(stroke (width 0.254) (type default))'; xy = lambda pts: " ".join(f"(xy {num(x)} {num(y)})" for x, y in pts)
    for g in s["body"]:
        if g[0] == "poly": out.append(f'      (polyline (pts {xy(g[1])}) {pen} (fill (type {"outline" if len(g) > 2 and g[2] else "none"})))')
        elif g[0] == "circle": out.append(f'      (circle (center {num(g[1])} {num(g[2])}) (radius {num(g[3])}) {pen} (fill (type none)))')
        elif g[0] == "arc": out.append(f'      (arc (start {num(g[1][0])} {num(g[1][1])}) (mid {num(g[2][0])} {num(g[2][1])}) (end {num(g[3][0])} {num(g[3][1])}) {pen} (fill (type none)))')
        elif g[0] == "text": out.append(f'      (text "{g[1]}" (at {num(g[2])} {num(g[3])} 0) {font(g[4])}))')
        elif g[0] == g[2] or g[1] == g[3]: out.append(f'      (polyline (pts {xy([g[:2], g[2:]])}) {pen} (fill (type none)))')
        else: out.append(f'      (rectangle (start {num(g[0])} {num(g[1])}) (end {num(g[2])} {num(g[3])}) {pen} (fill (type none)))')
    out.append('    )')
    out.append(f'    (symbol "{child}_1_1"')      # the pins
    for (n, nm, ex, ey, ox, oy) in s["pins"]:
        out.append(f'      (pin {pin_type(name, nm)} line (at {num(ex)} {num(ey)} {ang(ox, oy)}) (length {num(pin_len(name, n))}){" hide" if rail else ""}')
        out.append(f'        (name "{nm}" {font(1.016)}))')
        out.append(f'        (number "{n}" {font(1.016)})))')
    out.append('    )')
    out.append('  )')
    return "\n".join(out)

def write_primitives_lib():
    p = os.path.join(ROOT, "symbols", "cr_primitives.kicad_sym")
    open(p, "w").write("\n".join(['(kicad_symbol_lib (version 20220914) (generator cambridge_reverb_gen)'] + [sym_body(name) for name in SYMS] + [')']) + "\n")
    return p

# ----------------------------------------------------------------------------
# Drawing a sheet
# ----------------------------------------------------------------------------
# comp() puts a part on a 2.54 mm grid; the wiring follows from the NET NAMES given with it. Pins of
# one net that face each other across a free straight line get a wire (node() adds a corner), GND,
# PGND, +17V and +33V5 get a ground or rail symbol, and every other group of joined pins gets ONE
# flag with the net's name. What no wire joins is joined by its name, so a part can be moved about
# without any risk to the circuit. All flags are GLOBAL labels: a net is called "Q1G" in the
# schematic, on the board and in every report, not "/Preamp/Q1G" here and "Q1G" there (errata #61).
# Texts go where nothing is in the way, measured with the letter widths of KiCad's own font;
# layout_problems() lists what still collides, and the generator refuses to pass that on.
G = 2.54                                      # grid step of comp(), node(), frame(), note(), arrow()
PAGE = (12.0, 12.0, 408.0, 285.0)             # inside of the A3 frame, mm
TITLE_BLOCK = (300.0, 253.0, 408.0, 285.0)
RAILS = {"GND": 1, "PGND": 1, "+17V": -1, "+33V5": -1}      # nets with a symbol of their own: 1 hangs down, -1 stands up
_ADV = {c: w for w, s in {8: "`", 10: "!',.:;Iij", 11: "l", 12: "^ft", 13: "r", 14: "()[\\]{}", 15: "~", 16: ' "*JT_vy',
        17: "Lksxz", 18: "?AFVYce", 19: "Eabdghnopqu", 20: "$0123456789SXZ|", 21: "#BCDGKPR", 22: "/HNOQUw", 24: "%MW",
        26: "&+-<=>", 27: "@", 28: "m"}.items() for c in s}    # advance widths of KiCad's stroke font, 1/21 of the text size
def text_w(s, size=1.27): return max(sum(_ADV.get(c, 21) for c in line) for line in s.split("\n")) / 21 * size
def wrap(text, width, size):
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            if line and text_w(line + " " + word, size) > width: out.append(line); line = word
            else: line = f"{line} {word}" if line else word
        out.append(line)
    return "\n".join(out)
def num(v): return f"{round(v, 4) + 0.0:g}"                    # (+ 0.0: no "-0")
def esc(s): return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
# boxes are (x0, y0, x1, y1) in mm on the page, y down
def hit(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def on(p, b): return b[0] < p[0] < b[2] and b[1] < p[1] < b[3]
def grow(b, m): return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
def line_box(a, b, w=0.05): return (min(a[0], b[0]) - w, min(a[1], b[1]) - w, max(a[0], b[0]) + w, max(a[1], b[1]) + w)
def on_page(b): return b[0] >= PAGE[0] and b[1] >= PAGE[1] and b[2] <= PAGE[2] and b[3] <= PAGE[3] and not hit(b, TITLE_BLOCK)
def number_box(p):
    """Where KiCad writes the number of a pin: above its line, or left of it when it stands upright."""
    x, y = ((a + b) / 2 for a, b in zip(p["at"], p["root"])); w = text_w(p["num"], 1.016) / 2
    return (x - w, y - 1.5, x + w, y - .3) if p["dir"][1] == 0 else (x - 1.5, y - w, x - .3, y + w)
def towards(a, b): return ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))
def turn(x, y, r):
    """Symbol coordinates (y up) -> offset on the page (y down) for a symbol turned by r degrees, anticlockwise."""
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[r]
    return (x * c - y * s, -(x * s + y * c))
def body_box(libsym):
    """Bounding box of a symbol's drawing, y up."""
    if libsym in CUSTOM_BOX: return CUSTOM_BOX[libsym]
    xy = [p for g in SYMS[libsym]["body"] for p in (g[1] if g[0] == "poly" else [(g[1] - g[3], g[2] - g[3]), (g[1] + g[3], g[2] + g[3])] if g[0] == "circle"
                                                    else g[1:] if g[0] == "arc" else [] if g[0] == "text" else [g[:2], g[2:]])]
    return (min(x for x, _ in xy), min(y for _, y in xy), max(x for x, _ in xy), max(y for _, y in xy))

class Sheet:
    def __init__(self, title, fname, page=1, root=False):
        """root=True: a drawing of its own (the Class-A sheet), not a page of the amplifier's project."""
        self.title = title; self.fname = fname; self.page = page; self.root = root
        self.project = fname[:-len(".kicad_sch")] if root else project()
        self.uuid = uid(self.project, fname, "file")    # this file's own identifier
        self.inst = uid(self.project, fname, "sheet")   # the sheet symbol on the root page
        self.ids = set(); self.parts = []; self.nodes = []; self.notes = []; self.frames = []; self.arrows = []; self.blocks = []
        self.leaves = {}         # net -> the other pages it appears on (name_neighbours())
        self.done = False

    def uid(self, *key):
        """Identifier of one thing on this sheet; two things with the same name are an error."""
        u = uid(self.project, self.fname, *key)
        if u in self.ids: raise ValueError(f"{self.title}: {' '.join(map(str, key))} is there twice")
        self.ids.add(u)
        return u
    def path(self): return f"/{self.uuid}" if self.root else f"/{root_uuid()}/{self.inst}"     # where this sheet hangs in its project

    # ---- what build() says about a sheet
    def comp(self, libsym, ref, value, x, y, nets, rot=0, t=None):
        """One part: centre at grid step x, y (halves allowed), turned anticlockwise by rot degrees;
        nets = {pin number: net}; t = where its name and value go (see _names())."""
        value = NV(value)            # normalize value strings for a tidy BOM
        if (2 * x) % 1 or (2 * y) % 1: raise ValueError(f"{ref} is off the 1.27 mm grid")
        if set(nets) - {p[0] for p in PINS[libsym]}: raise ValueError(f"{ref}: a {libsym} has no pin {', '.join(sorted(set(nets) - {p[0] for p in PINS[libsym]}))}")
        X, Y = round(x * G, 2), round(y * G, 2)
        fp = footprint_for(libsym, ref, value)
        cu = self.uid("sym", ref)
        COMPONENTS.append(dict(ref=ref, libsym=libsym, value=value, fp=fp,
                               sheet=self.title, x=X, y=Y, nets=dict(nets),
                               pins=PINS[libsym],
                               path=f"/{cu}" if self.root else f"/{self.inst}/{cu}", sheetfile=self.fname))   # the footprint's link (KiCad leaves the root page out)
        self._put(libsym, ref, value, fp, X, Y, rot, nets, cu, t)

    def _put(self, libsym, ref, value, fp, X, Y, rot, nets, cu, t=None):
        def at(x, y): dx, dy = turn(x, y, rot); return (round(X + dx, 2), round(Y + dy, 2))
        b = body_box(libsym); pins = []
        for (n, nm, ex, ey, ox, oy) in PINS[libsym]:
            L = pin_len(libsym, n); dx, dy = turn(ox, oy, rot)
            pins.append(dict(num=n, at=at(ex, ey), root=at(ex - ox * L, ey - oy * L), dir=(round(dx), round(dy)), net=nets.get(n)))
        q = dict(libsym=libsym, ref=ref, value=value, fp=fp, x=X, y=Y, rot=rot, uuid=cu, t=t, pins=pins, text=None, box=line_box(at(*b[:2]), at(*b[2:]), 0))
        self.parts.append(q)
        return q

    def node(self, net, x, y, flag=None):
        """A corner of a wire, or (flag = "l" / "r") the place for the net's flag, pointing left / right."""
        self.nodes.append((net, (round(x * G, 2), round(y * G, 2)), flag))
    def frame(self, x0, y0, x1, y1, caption, note=""):
        """Dashed frame round a group of parts, with its caption and explanation along the upper edge."""
        self.frames.append((x0 * G, y0 * G, x1 * G, y1 * G))
        self.note(caption, x0 + 0.6, y0 + 0.6, x1 - x0 - 1.2, 1.8, True)
        if note: self.note(note, x0 + 0.6, y0 + 2.0, x1 - x0 - 1.2)
    def note(self, text, x, y, w, size=1.5, bold=False):
        """Text with its upper left corner at grid step x, y, wrapped to w steps."""
        s = wrap(text, w * G - 0.5, size); X, Y = x * G, y * G
        self.notes.append(dict(text=s, x=X, y=Y, size=size, bold=bold,
                               box=(X, Y - 0.2 * size, X + text_w(s, size) + 0.4, Y + (1.62 * s.count("\n") + 1.25) * size)))
    def arrow(self, *pts): self.arrows.append([(x * G, y * G) for x, y in pts])
    def block(self, sheet, x0, y0, x1, y1, text):
        """Root page only: the symbol of another sheet, with a few words on what is in it."""
        self.blocks.append((sheet, (x0 * G, y0 * G, x1 * G, y1 * G)))
        self.note(text, x0 + 0.5, y0 + 0.7, x1 - x0 - 0.8)

    # ---- wires
    def finish(self):
        """Work out the drawing. After this the sheet is only read."""
        if self.done: return
        self.done = True
        self.trouble = []; self.net = {}; self.up = {}; self.wires = []      # point -> net; point -> a point it is joined to; [from, to, net]
        for q in self.parts:
            for p in q["pins"]:
                if p["net"] is not None: self._point(p["at"], p["net"], f"{q['ref']} pin {p['num']}")
        for net, p, _ in self.nodes: self._point(p, net, "a node")
        pins = [(q, p) for q in self.parts for p in q["pins"]]
        self.leads = [line_box(p["at"], p["root"]) for _, p in pins]
        # what a wire must not touch: the symbols, and their pins' own lines but for the last 0.3 mm
        self.solid = [grow(q["box"], -.2) for q in self.parts] + [line_box((p["at"][0] - .3 * p["dir"][0], p["at"][1] - .3 * p["dir"][1]), p["root"]) for _, p in pins if p["at"] != p["root"]]
        self.borders = [line_box(a, b) for x0, y0, x1, y1 in self.frames + [b for _, b in self.blocks] for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)))]
        self.texts = [("note", n["text"].split("\n")[0][:40], n["box"]) for n in self.notes]
        self.texts += [("the number of", f"{q['ref']} pin {p['num']}", number_box(p)) for q, p in pins if not SYMS.get(q["libsym"], {}).get("hide_nums")]
        self.texts += [("name of the sheet", z.title, (b[0], b[1] - 3.3, b[0] + text_w(z.title, 1.8) + .4, b[1] - .4)) for z, b in self.blocks]
        corner = {p for _, p, _ in self.nodes}; pairs = []
        for a in self.net:
            for b in self.net:
                if a < b and self.net[a] == self.net[b] and (a[0] == b[0] or a[1] == b[1]):
                    L = round(abs(a[0] - b[0]) + abs(a[1] - b[1]), 2); wanted = a in corner or b in corner
                    if wanted or L <= (15.24 if self.net[a] in RAILS else 101.6): pairs.append((L, a, b, wanted))
        for _, a, b, wanted in sorted(pairs):        # short ones first; a wire crosses others only when a node asks for it
            if self._top(a) != self._top(b):
                n = self._way(a, b)
                if n == 0 or (n and wanted): self._join(a, b)
        self._rails(); self._names(); self._flags()
        ends = [p for a, b, _ in self.wires for p in (a, b)] + [p["at"] for q in self.parts for p in q["pins"] if p["net"] is not None]
        self.dots = sorted(p for p in set(ends) if ends.count(p) >= 3)
        self.trouble += [f"a wire of {self.net[p]} ends in nothing at {p[0]:.0f}, {p[1]:.0f} mm" for p in sorted(set(ends)) if ends.count(p) == 1 and p not in [q for _, q, _, _ in self.flags]]

    def _point(self, p, net, who):
        if self.net.setdefault(p, net) != net: raise ValueError(f"{self.title}: {who} puts {net} on {self.net[p]} at {p[0]:.1f}, {p[1]:.1f} mm")
        self.up.setdefault(p, p)
    def _top(self, p):
        while self.up[p] != p: p = self.up[p]
        return p
    def _join(self, a, b): self.wires.append([a, b, self.net[a]]); self.up[self._top(a)] = self._top(b)
    def _way(self, a, b):
        """How many foreign wires a straight wire a-b would cross; None = something is in its way."""
        s = line_box(a, b); net = self.net[a]; n = 0
        if any(hit(s, o) for o in self.solid) or any(p not in (a, b) and on(p, s) for p in self.net): return None
        for c, d, m in self.wires:
            w = line_box(c, d)
            if not hit(s, w) or (m == net and (a in (c, d) or b in (c, d))): continue
            if m == net or (a[0] == b[0]) == (c[0] == d[0]) or on(a, w) or on(b, w) or on(c, s) or on(d, s): return None
            n += 1
        return n
    def _stub(self, p, q):
        """Can a short wire go from p to the new point q? (Asked before q is there.)"""
        if p == q: return True
        if q in self.net or any(hit(line_box(p, q), t[2]) for t in self.texts): return False
        self.net[q] = self.net[p]; n = self._way(p, q); del self.net[q]
        return n == 0
    def _attach(self, p, q):
        """Join the new point q to p; when p lies on the way of a wire, that wire becomes two."""
        for w in self.wires:
            a, b, net = w
            if p not in (a, b) and on(p, line_box(a, b)):
                self.wires.remove(w); self.wires += [[a, p, net], [p, b, net]]; self.net.setdefault(p, net); self.up.setdefault(p, self._top(a)); break
        if q != p: self._point(q, self.net[p], "a flag"); self._join(p, q)
    def _groups(self):
        """Groups of joined points, each with the places where a flag could hang: [(net, [(point, cost)])]"""
        g = {}
        for p in self.net: g.setdefault(self._top(p), []).append(p)
        out = []
        for pts in sorted(map(sorted, g.values())):
            places = [(p, 0) for p in pts]
            for a, b, _ in self.wires:
                if self._top(a) == self._top(pts[0]):
                    k = round((abs(a[0] - b[0]) + abs(a[1] - b[1])) / 1.27)
                    places += [((round(a[0] + (b[0] - a[0]) * i / k, 2), round(a[1] + (b[1] - a[1]) * i / k, 2)), 1 + abs(i - k / 2) / 100) for i in range(1, k)]
            out.append((self.net[pts[0]], places))
        return out
    def _dirs(self, p):
        """The directions in which a line leaves p already."""
        d = {towards(p, q["root"]) for r in self.parts for q in r["pins"] if q["at"] == p}
        return d | {towards(p, z) for a, b, _ in self.wires if p in (a, b) or on(p, line_box(a, b)) for z in (a, b) if z != p}
    def _free(self, b, own=None):
        """Nothing in this box? (own: a point whose lines may touch it)"""
        return not (any(hit(b, q["box"]) for q in self.parts) or any(hit(b, t[2]) for t in self.texts) or any(hit(b, s) for s in self.borders + self.leads)
                    or any(hit(b, line_box(*w[:2])) and own not in w[:2] for w in self.wires))

    # ---- grounds and rails: one symbol per group of joined pins
    def _rails(self):
        n = 0
        for net, places in self._groups():
            if net not in RAILS: continue
            s = RAILS[net]; b = body_box(net); w = text_w(net) / 2 + .2; best = None
            for p, cost in places:
                d = self._dirs(p)
                for dx, dy, L, c in (0, s, 0, 0), (0, s, 1.27, .5), (0, s, 2.54, .7), (1, 0, 2.54, 1), (-1, 0, 2.54, 1), (1, 0, 5.08, 2), (-1, 0, 5.08, 2):
                    if (dx, dy) in d or (best and cost + c >= best[0]): continue
                    x, y = q = (round(p[0] + dx * L, 2), round(p[1] + dy * L, 2))
                    box = (x + b[0], y - b[3], x + b[2], y - b[1]); text = (x - w, y + s * 3.4 - .8, x + w, y + s * 3.4 + .95)
                    clear = (box[0] - .25, y + .3, box[2] + .25, box[3] + .25) if s > 0 else (box[0] - .25, box[1] - .25, box[2] + .25, y - .3)
                    if self._stub(p, q) and self._free(clear) and self._free(grow(text, .2)) and on_page(text): best = (cost + c, p, q, text)
            if best is None: self.trouble.append(f"no room for a {net} symbol near {places[0][0][0]:.0f}, {places[0][0][1]:.0f} mm"); continue
            _, p, q, text = best; n += 1; ref = f"#PWR{self.page}{n:02d}"
            self._attach(p, q)
            r = self._put(net, ref, net, "", *q, 0, {"1": net}, self.uid("sym", ref)); r["rail"] = (q[0], q[1] + s * 3.4)     # where the net's name is written
            self.solid.append(grow(r["box"], -.2)); self.texts.append(("name of the symbol", net, text))

    # ---- reference and value
    def _names(self):
        for q in self.parts:
            if q.get("rail") or q["libsym"] == "PWR_FLAG": continue
            (x0, y0, x1, y1), said = q["box"], (q["ref"], q["value"]); x, y = (x0 + x1) / 2, (y0 + y1) / 2; X = q["x"]
            places = {"a": ((x, y0 - 3.1, "c"), (x, y0 - 1.15, "c")), "b": ((x, y1 + 1.15, "c"), (x, y1 + 3.1, "c")), "ab": ((x, y0 - 1.15, "c"), (x, y1 + 1.15, "c")),   # above, below, one each
                      "r": ((x1 + .7, y - 1, "l"), (x1 + .7, y + 1, "l")), "l": ((x0 - .7, y - 1, "r"), (x0 - .7, y + 1, "r")),                                      # right, left
                      "ar": ((x + 3.8, y0 - 3.1, "l"), (x + 3.8, y0 - 1.15, "l")), "al": ((x - 3.8, y0 - 3.1, "r"), (x - 3.8, y0 - 1.15, "r")),                      # above, beside a pin and its rail
                      "br": ((x + 3.8, y1 + 1.15, "l"), (x + 3.8, y1 + 3.1, "l")), "tp": ((X - 7.5 * G, y, "l"), (X - 12 * G, y, "l"))}                              # below; the columns of the test-point table
            def boxes(k):
                for (tx, ty, j), s in zip(places[k], said):
                    w = text_w(s) + .4; tx -= {"l": 0, "c": w / 2, "r": w}[j]; yield (tx, ty - .75, tx + w, ty + 1.0)
            lying = q["rot"] in (0, 180); two = len(q["pins"]) == 2
            order = [q["t"]] if q["t"] else ["a", "ab", "b", "ar", "al"] if two and lying else ["r", "l", "a", "b"] if two else ["r", "ar", "al", "br", "l", "a", "b"]
            k = next((k for k in order if all(self._free(grow(b, .15)) and on_page(b) for b in boxes(k))), order[0])
            q["text"] = places[k]
            self.texts += [("text", s, b) for s, b in zip(said, boxes(k))]

    # ---- flags with the nets' names
    def shape(self, net):
        """Arrow out of the sheet that makes a signal, arrow into the others; a plain box = a net of this sheet only."""
        return "passive" if not self.leaves.get(net) else "output" if SOURCE.get(net) == self.title else "input"
    def refs(self, net): return "[" + ",".join(map(str, self.leaves[net])) + "]" if self.leaves.get(net) else ""
    def _flags(self):
        self.flags = []
        for net, places in self._groups():
            if net in RAILS: continue
            r = self.refs(net); w = text_w(net) + (1.33 if self.shape(net) == "passive" else 2.45); full = w + (text_w(r) + .9 if r else 0)
            fixed = next(((p, f) for n, p, f in self.nodes if f and n == net and p in [z[0] for z in places]), None); best = None
            for p, cost in ([(fixed[0], 0)] if fixed else places):
                d = self._dirs(p)
                for side in ([{"l": -1, "r": 1}[fixed[1]]] if fixed else (1, -1)):
                    ways = [(p, (0 if (-side, 0) in d else 1.5) + .6 * (len(d) > 1))] if (side, 0) not in d else []
                    ways += [((round(p[0] + side * 1.27 * k, 2), p[1]), 1.4 + .3 * k) for k in (1, 2, 4) if (side, 0) not in d]
                    ways += [((p[0], round(p[1] + v * 1.27 * k, 2)), 2 + .5 * k + .2 * (v > 0)) for v in (-1, 1) if (0, v) not in d for k in (1, 2, 3, 4, 5, 6)]
                    for (x, y), c in ways:
                        if best and cost + c >= best[0]: continue
                        b = (x + .2, y - 1.27, x + full, y + 1.27) if side > 0 else (x - full, y - 1.27, x - .2, y + 1.27)
                        if on_page(b) and self._free(grow(b, .1)) and self._stub(p, (x, y)): best = (cost + c, p, (x, y), side, b)
            if best is None: self.trouble.append(f"no room for the flag {net} near {places[0][0][0]:.0f}, {places[0][0][1]:.0f} mm"); continue
            _, p, q, side, b = best
            self._attach(p, q); self.flags.append((net, q, side, w)); self.texts.append(("flag", net, b))

    def problems(self):
        """What a reader would trip over on this sheet."""
        self.finish(); out = list(self.trouble); where = lambda b: f"at {b[0]:.0f}, {b[1]:.0f} mm"
        things = [(k, s, grow(b, -.12)) for k, s, b in self.texts] + [("symbol", q["ref"], grow(q["box"], -.12)) for q in self.parts]
        out += [f"a frame is outside the page or in the title block {where(b)}" for b in self.frames + [b for _, b in self.blocks] if not on_page(b)]
        for i, (k, s, b) in enumerate(things):
            if not on_page(b): out.append(f"{k} {s} is outside the frame or in the title block {where(b)}")
            out += [f"{k} {s} lies over {k2} {s2} {where(b)}" for k2, s2, b2 in things[i + 1:] if hit(b, b2) and not s.startswith(s2 + " pin ")]      # (a slanted outline leaves room for its own numbers)
            if any(hit(b, e) for e in self.borders): out.append(f"{k} {s} lies over the edge of a frame {where(b)}")
            out += [f"{k} {s} lies over the wire {net} {where(b)}" for a, c, net in self.wires if hit(grow(b, -.2), line_box(a, c))]
            out += [f"{k} {s} lies over pin {p['num']} of {q['ref']} {where(b)}" for q in self.parts for p in q["pins"]
                    if (k, s) != ("symbol", q["ref"]) and hit(grow(b, -.2), line_box(p["at"], p["root"]))]
        return [f"{self.title}: {s}" for s in out]

    # ---- the file
    def _symbol(self, q):
        """One symbol: position, footprint, texts, pins, and where it hangs in the project."""
        lib = "cr_primitives" if q["libsym"] in PRIM else "cambridge_reverb"; angle = 90 if q["rot"] in (90, 270) else 0
        def field(name, text, x, y, j="c", hide=False):
            if q["rot"] in (90, 180): j = {"l": "r", "r": "l"}.get(j, j)      # KiCad turns the alignment of a text round with its symbol
            just = {"l": " (justify left)", "r": " (justify right)"}.get(j, "")
            return f'    (property "{name}" "{text}" (at {num(x)} {num(y)} {angle}) (effects (font (size 1.27 1.27)){just}{" hide" if hide else ""}))'
        here = (q["x"], q["y"]); name, value = q["text"] or (here, q.get("rail", here))
        s = [f'  (symbol (lib_id "{lib}:{q["libsym"]}") (at {num(q["x"])} {num(q["y"])} {q["rot"]}) (unit 1)',
             f'    (in_bom yes) (on_board yes) (dnp {"yes" if "(opt)" in q["value"] else "no"})',      # optional parts: footprint on the board, part not fitted
             f'    (uuid {q["uuid"]})',
             field("Reference", q["ref"], *name, hide=not q["text"]),
             field("Value", q["value"], *value, hide=not q["text"] and "rail" not in q),
             field("Footprint", q["fp"], *here, hide=True)]
        s += [f'    (pin "{p["num"]}" (uuid {self.uid("pin", q["ref"], p["num"])}))' for p in q["pins"]]
        return "\n".join(s + [f'    (instances (project "{self.project}" (path "{self.path()}" (reference "{q["ref"]}") (unit 1))))', '  )'])

    def _sheets(self):
        """The symbols of the other sheets, on the root page."""
        o = []
        for z, (x0, y0, x1, y1) in self.blocks:
            o.append(f'  (sheet (at {num(x0)} {num(y0)}) (size {num(x1 - x0)} {num(y1 - y0)}) (stroke (width 0.3) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {z.inst})\n'
                     f'    (property "Sheetname" "{z.title}" (at {num(x0)} {num(y0 - .7)} 0) (effects (font (size 1.8 1.8) bold) (justify left bottom)))\n'
                     f'    (property "Sheetfile" "{z.fname}" (at {num(x0)} {num(y1 + .7)} 0) (effects (font (size 1.27 1.27)) (justify left top) hide))\n'
                     f'    (instances (project "{self.project}" (path "/{self.uuid}" (page "{z.page}")))))')
        return o
    def render(self):
        self.finish(); at = lambda p: f"{num(p[0])} {num(p[1])}"; font = lambda z, b=False: f"(font (size {z} {z}){' bold' if b else ''})"
        line = lambda pts, w, kind, fill, *key: f'  (polyline (pts {" ".join(f"(xy {at(p)})" for p in pts)}) (stroke (width {w}) (type {kind})) (fill (type {fill})) (uuid {self.uid(*key)}))'
        o = [self._symbol(q) for q in self.parts]
        o += [f'  (junction (at {at(p)}) (diameter 0) (color 0 0 0 0) (uuid {self.uid("dot", *p)}))' for p in self.dots]
        o += [f'  (wire (pts (xy {at(a)}) (xy {at(b)})) (stroke (width 0) (type default)) (uuid {self.uid("wire", *a, *b)}))' for a, b in sorted(tuple(sorted(w[:2])) for w in self.wires)]
        for net, (x, y), side, w in self.flags:
            just = f'(effects {font(1.27)} (justify {"left" if side > 0 else "right"})'; pages = "[${INTERSHEET_REFS}]" if self.refs(net) else "${INTERSHEET_REFS}"
            o.append(f'  (global_label "{net}" (shape {self.shape(net)}) (at {at((x, y))} {0 if side > 0 else 180}) {just}) (uuid {self.uid("flag", net, x, y)})\n'
                     f'    (property "Intersheetrefs" "{pages}" (at {at((x + side * (w + .3), y))} 0) {just})))')      # KiCad fills in the other pages this net is on: "[4,8]"
        o += [f'  (text "{esc(n["text"])}" (at {num(n["x"])} {num(n["y"])} 0) (effects {font(n["size"], n["bold"])} (justify left top)) (uuid {self.uid("text", n["x"], n["y"])}))' for n in self.notes]
        o += [f'  (rectangle (start {num(x0)} {num(y0)}) (end {num(x1)} {num(y1)}) (stroke (width 0) (type dash)) (fill (type none)) (uuid {self.uid("frame", i)}))' for i, (x0, y0, x1, y1) in enumerate(self.frames)]
        for i, pts in enumerate(self.arrows):
            (x, y), (dx, dy) = pts[-1], towards(pts[-2], pts[-1]); tip = [(x, y), (x - 3 * dx + 1.2 * dy, y - 3 * dy + 1.2 * dx), (x - 3 * dx - 1.2 * dy, y - 3 * dy - 1.2 * dx), (x, y)]
            o += [line(pts, .4, "default", "none", "arrow", i), line(tip, .2, "default", "outline", "tip", i)]
        lib = [sym_body(name, "cr_primitives:" + name) if name in PRIM else CUSTOM_BODIES[name] for name in sorted({q["libsym"] for q in self.parts})]
        out = ['(kicad_sch (version 20230121) (generator cambridge_reverb_gen)', f'  (uuid {self.uuid})', title_block(self.title, self.root),
               '  (lib_symbols', "\n".join(lib), '  )'] + o + self._sheets()
        if self.root or self.blocks: out.append('  (sheet_instances (path "/" (page "1")))')
        p = os.path.join(OUTDIR, self.fname)
        open(p, "w").write("\n".join(s for s in out if s) + "\n)\n")
        return p

PRIM = set(SYMS.keys())
PINS = {name: SYMS[name]["pins"] for name in SYMS}
CUSTOM_BODIES, CUSTOM_BOX = {}, {}
COMPONENTS = []   # structured records for the PCB generator

# Footprint assignment (THT, hand-solderable). Pad numbers match symbol pins.
FOOTPRINTS = {
 "R":   "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P5.08mm_Vertical",
 "C":   "Capacitor_THT:C_Disc_D7.5mm_W2.5mm_P5.00mm",
 "CP":  "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
 "L":   "cambridge_reverb:Inductor_MRB_1H_Toroid",
 "D":   "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
 "LED": "LED_THT:LED_D3.0mm",
 # The holes for Keystone's clip, 23.11 mm over all. KiCad's footprint for the same clip from Eaton (1A5601-01) has 20.80 mm,
 # after a table in Eaton's sheet that contradicts its own drawing: only 18.2 mm would be left between the two end stops, and
 # the fuse is 20 mm long (errata #65). Both clips fit these holes.
 "FUSE":"Fuse:Fuseholder_Clip-5x20mm_Keystone_3517_Inline_P23.11x6.76mm_D1.70mm_Horizontal",
 # Off-board parts (panel pots, jacks, DIN, tank, speaker, transformer) are wired
 # to solder pads on the board's wiring edge, sized per Part 4: signal pads 2.0 mm
 # / 1.2 mm drill on 2.54 mm pitch, power pads (speaker, transformer) 3.0 mm /
 # 1.5 mm drill on 5.08 mm pitch.
 "POT": "cambridge_reverb:WirePad_1x03_P2.54mm_D1.2mm",
 "NJFET":"cambridge_reverb:TO-92_Inline_Wide_D1.0mm",   # 2.54 mm pitch, 1.0 mm holes: takes the pins of a SOT-23 adapter (0.64 mm square)
 "NPN":  "cambridge_reverb:TO-92_Inline_Wide_D1.0mm",
 "ESD":  "Diode_SMD:D_SOD-523",                         # SMD board only
 "BRIDGE":"cambridge_reverb:Bridge_KBP_P3.81mm",            # KBP410G, drawn after its data sheet (kicad/README.md)
 "LM317":"cambridge_reverb:TO-220-3_Vertical_D1.3mm",                # KiCad's 1.1 mm holes are too tight for ST's largest lead
 "LM1875":"cambridge_reverb:TO-220-5_StaggerOdd_P3.4x4.0mm_Vertical_LM1875",  # formed leads in two rows, as TI ships it (errata #44)
 "OPAMP8":"Package_DIP:DIP-8_W7.62mm",
 "OPAMP14":"Package_DIP:DIP-14_W7.62mm",
 "LINK": "cambridge_reverb:WirePad_1x02_P5.08mm_D1.5mm",     # wire link between two 3.0 mm power pads
 "SW_SPST":"cambridge_reverb:WirePad_1x02_P2.54mm_D1.2mm",   # panel toggle, wired
 "JACK":"cambridge_reverb:WirePad_1x02_P2.54mm_D1.2mm",
 "SPEAKER":"cambridge_reverb:WirePad_1x02_P5.08mm_D1.5mm",     # 3.0 mm power pads (Part 4)
 "XFMR":"cambridge_reverb:WirePad_1x03_P5.08mm_D1.5mm",        # 3.0 mm power pads (Part 4)
 "TP":  "cambridge_reverb:TestPoint_THT_D2.0mm_Label",   # value (= net alias) printed on silk
 "PWR_FLAG":"",   # virtual, no board footprint
 "VTL5C1":"cambridge_reverb:VTL5C1",
 "Reverb_Tank_4FB2A1C":"cambridge_reverb:WirePad_1x04_P2.54mm_D1.2mm",
 "Footswitch_DIN6":"cambridge_reverb:WirePad_1x06_P2.54mm_D1.2mm",
}

# Value-aware footprint sizing: the generic CP/R footprints above are right for
# small parts, but the bulk electrolytics and power resistors are physically much
# bigger (Rubycon PK 4700uF/50V is D18 x L40; a 1 W resistor is up to L12.5 x D5.1: hand_parts.py).
# Sizes per the BOM part numbers / standard can sizes; pitch follows the can.
def _uf(value):
    m = re.match(r'(\d+(?:\.\d+)?)\s*uF', value)
    return float(m.group(1)) if m else None
FP_BY_REF = {
 "R_spk_rtn": "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",  # 0R link carries the full speaker current: fat pads, 1 W-size jumper
 "F2":        "cambridge_reverb:PTC_Radial_Bourns_MF-R010_P5.10mm",              # resettable fuse, not a 5 x 20 mm clip
}
# ---- "smd" profile: mixed SMD / THT ------------------------------------------
# Small passives and small semis go SMD (hand- or JLCPCB-assembly friendly sizes:
# 0805 R, 1206/1210 C, SMA/SOD-123 diodes, SOT-23 JFET). Deliberately THT:
#  * power parts (LM1875, LM317, bridge, 1 W resistors, R_zobel, the 0R link, both fuses)
#  * ALL electrolytics -- radial cans standing up use LESS board than SMD cans
#  * the TL072s in DIP-8 sockets (component-availability audit: swappable)
#  * the three JFET source resistors: they set each stage's bias, and are what one changes first when
#    a JFET sits outside its range (errata #52)
#  * the diagnostic LED, test points, vactrol, toroid, fuse clip, wire pads
SMD_KEEP_THT = {"R_s1", "R_s2", "R_rec2",          # JFET bias
                "R_zobel", "C_zobel", "R_spk_rtn", # speaker-current parts (C_zobel: film, see the Power Amp sheet)
                "C_treble"}                        # the bright cap: a voicing part, fitted (and swapped) by hand
SMD_R_1206 = {"R_spk_bl",                          # across the loudspeaker: 0.1 W at full power, 0.2 W clipped -- a 0.25 W part
              "R_det1"}                            # 0.02 W, but 0.3 W for as long as a shorted C_det goes unnoticed
# capacitor values that are JLCPCB BASIC parts in 0805 (and not in 1206): C0G 33 pF / 100 pF /
# 2.2 nF, and the 100 nF 100 V X7R -- see jlc_parts.py. Everything else stays 1206.
SMD_C_0805 = {"33pF", "100pF", "2.2nF", "100nF/100V"}
def footprint_smd(libsym, ref, value):
    if ref in SMD_KEEP_THT or ref in FP_BY_REF: return None
    if libsym == "R":
        if value.endswith(("/5W", "/1W", "/2W")): return None
        return ("Resistor_SMD:R_1206_3216Metric" if ref in SMD_R_1206
                else "Resistor_SMD:R_0805_2012Metric")
    if libsym == "C":
        if value in SMD_C_0805:
            return "Capacitor_SMD:C_0805_2012Metric"
        return "Capacitor_SMD:C_1206_3216Metric"   # 1 uF X7R 50 V (JLC basic) and the 22 nF / 100 nF C0G
    if libsym == "D":
        return "Diode_SMD:D_SMA" if "4007" in value else "Diode_SMD:D_SOD-123"      # M7 / 1N4148W
    if libsym == "ESD":
        return "Diode_SMD:D_SOD-523"
    if libsym == "NJFET":
        return "Package_TO_SOT_SMD:SOT-23"                                          # MMBF5457 as-is, no adapter
    if libsym == "NPN":
        return "cambridge_reverb:SOT-23_MMBT3904_as_EBC"                            # MMBT3904 (B-E-C) on pads numbered E-B-C
    return None

def footprint_for(libsym, ref, value):
    if PROFILE == "smd":
        fp = footprint_smd(libsym, ref, value)
        if fp: return fp
    if ref in FP_BY_REF: return FP_BY_REF[ref]
    if libsym == "CP":
        uf = _uf(value) or 0
        if uf >= 4700: return "Capacitor_THT:CP_Radial_D18.0mm_P7.50mm"
        if uf >= 2200: return "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm"
        if uf >= 1000: return "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm"
        if uf >= 47:   return "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
        return "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"
    if libsym == "D" and "4148" in value: return "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
    if libsym == "R":
        if value.endswith("/5W"): return "Resistor_THT:R_Axial_Power_L20.0mm_W6.4mm_P25.40mm"
        if value.endswith(("/1W", "/2W")): return "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal"
    return FOOTPRINTS.get(libsym, "")

# ----------------------------------------------------------------------------
# Custom-part symbols, kept by hand in symbols/cambridge_reverb.kicad_sym: the text of each (to embed
# it in a sheet), its pins (to wire them) and its outline, the first rectangle in it.
# ----------------------------------------------------------------------------
def load_custom():
    src = open(os.path.join(ROOT, "symbols", "cambridge_reverb.kicad_sym")).read()
    for name in ("VTL5C1", "Reverb_Tank_4FB2A1C", "Footswitch_DIN6"):
        i = j = src.index(f'(symbol "{name}"'); depth = 0
        while True:
            depth += {"(": 1, ")": -1}.get(src[j], 0); j += 1
            if depth == 0: break
        block = src[i:j]
        CUSTOM_BODIES[name] = "  " + block.replace(f'(symbol "{name}"', f'(symbol "cambridge_reverb:{name}"', 1)       # lib:name, as in a sheet
        x0, y1, x1, y0 = map(float, re.search(r'\(rectangle \(start (\S+) (\S+)\) \(end (\S+) (\S+)\)', block).groups()); CUSTOM_BOX[name] = (x0, y0, x1, y1)
        PINS[name] = [(n, fn, float(x), float(y), *{"0": (-1, 0), "180": (1, 0), "270": (0, 1), "90": (0, -1)}[a])
                      for x, y, a, fn, n in re.findall(r'\(pin \w+ line \(at (\S+) (\S+) (\d+)\) \(length 2\.54\)\s+\(name "(\w+)".*?\(number "(\w+)"', block, re.S)]

# The sheets, in page order (page 1 is the root), and their files.
SHEET_FILES = {"Power Supply": "power_supply.kicad_sch", "Preamp": "preamp.kicad_sch", "Tone Stack": "tone_stack.kicad_sch",
               "Reverb": "reverb.kicad_sch", "Tremolo": "tremolo.kicad_sch", "MRB": "mrb.kicad_sch",
               "Power Amp": "power_amp.kicad_sch", "Switching / I-O": "switching.kicad_sch"}
SHEETS_BUILT = []        # the sheets of the last build(): what layout_problems() looks at
# Which sheet makes a signal that others use: its flag points out there and in on the others.
SOURCE = {"GUITAR_IN": "Switching / I-O", "PREAMP_OUT": "Preamp", "TONE_OUT": "Tone Stack", "FX_RET": "Tone Stack", "BLEND": "Reverb",
          "MRB_FB": "MRB", "PA_IN": "Tremolo", "SPK_P": "Power Amp", "SPK_N": "Switching / I-O",
          "+17V_PRE": "Power Supply", "VBIAS_R": "Power Supply", "VBIAS_T": "Power Supply",
          "FS_REV": "Switching / I-O", "FS_TREM": "Switching / I-O", "FS_MRB": "Switching / I-O"}
def name_neighbours(sheets):
    """Tell every sheet on which other pages its nets go on (KiCad prints that next to the flag)."""
    on = {}
    for s in sheets:
        for q in s.parts:
            for p in q["pins"]: on.setdefault(p["net"], set()).add(s.page)
    for s in sheets:
        s.leaves = {n: sorted(v - {s.page}) for n, v in on.items() if n not in RAILS and s.page in v and len(v) > 1}

# FS_REV/FS_TREM/FS_MRB are the footswitch lines. Each pedal switch closes its line to
# GND (pads 4 to 6 of FS1; the plug of the original pedal counts otherwise, errata #68): FS_REV shorts the reverb-recovery output (reverb off), FS_TREM
# shorts the tremolo LED driver's base (tremolo off), FS_MRB opens Q_mrb (MRB ON; that line
# carries DC only). With no pedal plugged in: reverb and tremolo follow their panel pots and
# the MRB is off (errata #27, #67). The original's pedal works the same way: two latching
# switches that ground a line for "off", and a momentary button that grounds one for "MRB on".

# Bench test points (Part 5 build order: rails -> preamp bias -> effects -> power
# amp). One per node you actually put a meter/scope on, plus a GND pin per zone
# for the probe clip. The LABEL is what the silkscreen prints (<= 6 chars). The last column is
# the DC voltage to expect, printed on the sheet: from the operating point of the whole amplifier
# in simulation (120 V mains, no signal). Nothing has been measured yet.
TEST_POINTS = [
  # sheet            ref            label     net           DC, simulated
  ("Power Supply",   "TP_VRAW",     "VRAW",   "VRAW",       "33 V (30 - 37)"),
  ("Power Supply",   "TP_33V5",     "+33V5",  "+33V5",      "33 V (30 - 37)"),
  ("Power Supply",   "TP_VREG_IN",  "VREG",   "VREG_IN",    "31 V (27 - 34)"),
  ("Power Supply",   "TP_17V",      "+17V",   "+17V",       "17.0 V (16.4 - 17.7)"),
  ("Power Supply",   "TP_GND_PSU",  "GND",    "GND",        "0 V"),
  ("Preamp",         "TP_Q1D",      "Q1D",    "Q1D",        "12.0 V (8.5 - 14)"),
  ("Preamp",         "TP_Q2D",      "Q2D",    "Q2D",        "12.0 V (8.5 - 14)"),
  ("Preamp",         "TP_PRE_OUT",  "PRE",    "PREAMP_OUT", "8.5 V"),
  ("Preamp",         "TP_GND_PRE",  "GND",    "GND",        "0 V"),
  ("Tone Stack",     "TP_TONE_OUT", "TONE",   "TONE_OUT",   "0 V"),
  ("Tone Stack",     "TP_MK_OUT",   "TMK",    "MK_OUT",     "8.5 V"),
  ("Tone Stack",     "TP_VBIAS_3",  "VB_3",   "VBIAS_3",    "8.5 V"),
  ("Reverb",         "TP_VBIAS_R",  "VB_R",   "VBIAS_R",    "8.5 V"),
  ("Reverb",         "TP_TANK_IN",  "TK_IN",  "TANK_IN",    "0 V"),
  ("Reverb",         "TP_TANK_OUT", "TK_OUT", "TANK_OUT",   "0 V"),
  ("Reverb",         "TP_QRD",      "QRD",    "QRD",        "12.0 V (8.5 - 14)"),
  ("Reverb",         "TP_BLEND",    "BLEND",  "BLEND",      "8.5 V"),
  ("Reverb",         "TP_GND_REV",  "GND",    "GND",        "0 V"),
  ("Tremolo",        "TP_VBIAS_T",  "VB_T",   "VBIAS_T",    "8.5 V, moves a little"),
  ("Tremolo",        "TP_LFO",      "LFO",    "LFO_OUT",    "swings, 6 - 11 V"),
  ("Tremolo",        "TP_TREM_OUT", "TREM",   "TREM_OUT",   "8.5 V"),
  ("Tremolo",        "TP_PA_IN",    "PA_IN",  "PA_IN",      "8.5 V"),
  ("Tremolo",        "TP_GND_TREM", "GND",    "GND",        "0 V"),
  ("MRB",            "TP_MRB_CTL",  "MRB",    "MRB_CTL",    "17 V, pedal pressed: 0.8 V"),
  ("Power Amp",      "TP_PA_BIAS",  "PA_B",   "PA_BIAS",    "15.7 V, half of VREG_IN"),
  ("Power Amp",      "TP_PA_OUT",   "PA_OUT", "PA_OUT",     "17.2 V, half of +33V5"),
  ("Power Amp",      "TP_SPK",      "SPK",    "SPK_P",      "0 V"),
  ("Power Amp",      "TP_GND_PA",   "GND",    "GND",        "0 V"),
  ("Power Amp",      "TP_PGND",     "PGND",   "PGND",       "0 V"),        # power ground: must read 0 ohm to GND (through the two 0R links only). SMD board only -- on the THT board probe the T1 "CT" pad
]
def add_test_points(s, x, y):
    """This sheet's test points as a table, upper left corner at grid step x, y."""
    tps = [t for t in TEST_POINTS if t[0] == s.title and not (t[1] == "TP_PGND" and PROFILE != "smd")]
    if not tps: return
    s.frame(x, y, x + 46, y + 5.5 + 2.5 * len(tps), "TEST POINTS",
            "Name on the board, reference, net, DC voltage to expect against GND (simulated: 120 V mains, no signal; in brackets what is normal with 108 to 132 V and the parts' tolerances).")
    for i, (_, ref, label, net, dc) in enumerate(tps):
        yy = y + 6 + 2.5 * i
        s.comp("TP", ref, label, x + 15, yy, {"1": net}, t="tp")
        s.note(dc, x + 32, yy - 0.3, 13.5)

def build():
    load_custom(); COMPONENTS.clear()
    sheets = SHEETS_BUILT; sheets.clear()
    def sheet(title):
        s = Sheet(title, SHEET_FILES[title], page=len(sheets) + 2); sheets.append(s); return s

    # ---- page 2: Power Supply ----
    s = sheet("Power Supply")
    s.frame(6, 6, 108, 40, "1  TRANSFORMER, RECTIFIER, RESERVOIR",
        "T1 has a centre tap (48 V CT, or 2 x 24 V in series): a two-diode full wave, only the bridge's two \"+\" diodes work. The centre tap goes to the CT pad = PGND and nowhere else, "
        "not to a GND pad and not to the chassis. JP_BR stays OPEN; it is fitted only for a transformer with ONE 24 V winding and no tap, and then the CT pad stays empty. "
        "Never both: that shorts half the winding through BR1 (errata #26).\n"
        "F1 opens at once on a short. It does not protect the transformer against an overload: T1.6A may carry 2.4 A for an hour. "
        "F2 (resettable, 0.1 A) opens on a short behind it, which F1 cannot see: that draws only 0.3 A (errata #51).")
    s.comp("XFMR","T1","reuse / AnTek AS-0524",12,28,{"1":"AC1","2":"PGND","3":"AC2"},t="b")
    # PGND is the POWER ground: the copper the big currents return through -- the reservoir's
    # charging pulses (T1 centre tap -> C_main-), the loudspeaker (R_spk_rtn -> C_main- and the
    # LM1875's ground pin) and the LM1875's own decoupling and Zobel. It is routed as traces,
    # and the signal ground (GND = the planes) hangs off the speaker's return terminal by ONE
    # 0R link, R_gnd (Switching sheet), so none of those currents flows in the planes the
    # preamp is referenced to (errata #32; ground_audit.py has the numbers).
    # T1 pad 2 is the secondary CENTRE TAP -> PGND. With a centre-tapped transformer (the
    # original, 48 V CT; or a 2 x 24 V toroid wired in series) the rectifier is the classic
    # two-diode full wave: only the bridge's two "+" diodes work and its "-" pin must float.
    # Until 2026-11 that pin was tied to GND as well, which shorts each half-winding through
    # a "-" diode on alternate half-cycles (errata #26). It now ends on its own net BR_NEG,
    # and JP_BR links it to PGND ONLY for a transformer with a single winding and no tap.
    s.comp("BRIDGE","BR1","KBP410G",32,24,{"1":"VRAW","2":"AC1","3":"AC2","4":"BR_NEG"},t="br")  # KBP pin order + ~ ~ -
    s.node("VRAW",32,20)
    s.comp("LINK","JP_BR","no-CT link (opt)",32,31,{"1":"BR_NEG","2":"PGND"},270)   # OPEN for a centre-tapped T1 (default); fit for a single 24 V winding and leave the CT pad empty
    # F1 carries the charging PULSES, not the average: 1.1 A rms at full sine power and 1.4 A rms
    # overdriven into a loudspeaker, 1.2 and 1.6 A with 132 V mains (spice/results/full_amp.txt) -- a T1A fuse sat
    # above its rating there, T1.6A carries it. It clears a hard short at once, but it is no overload
    # protection: it holds 1.5 x its rating = 2.4 A for an hour (163 % of the winding's rating) and is
    # only sure to open at 2.1 x = 3.36 A (228 %; Littelfuse 218 data sheet) -- errata #33.
    s.comp("FUSE","F1","T1.6A",49,20,{"1":"VRAW","2":"+33V5"})
    s.comp("CP","C_main","4700uF/50V",57,22,{"1":"+33V5","2":"PGND"},270)
    if PROFILE == "smd":     # (the THT board has no room for it: use TP GND in the supply corner there)
        s.comp("LINK","J_CHS","chassis bond",134,34,{"1":"GND","2":"GND"})   # two 3 mm pads on signal ground: the ONE wire to the chassis (docs/03 "Star grounding"), and a place for the scope's ground clip
    # across the reservoir itself, on POWER ground: it still discharges C_main when one of the two
    # 0R ground links is open or not fitted yet. (Until 2026-12 it returned to signal ground and
    # did nothing in exactly that case.) 0.11 W: a 1 W part. With everything that hangs on the rail
    # (6700 uF, 8.2 k) the time constant is 55 s: 1 V after a good three minutes (errata #51)
    s.comp("R","R_bleed","10k/1W",65,22,{"1":"+33V5","2":"PGND"},270)
    # rectifier snubbers across the four bridge diodes (Part 2 C101-104)
    # (100 nF since 2026-11: the same 100 V X7R as the rail bypass caps -- one JLCPCB basic
    # part instead of two extended ones; anything from 10 to 100 nF does this job)
    s.comp("C","C101","100nF/100V",22,22,{"1":"AC1","2":"VRAW"},90)
    s.comp("C","C102","100nF/100V",42,22,{"1":"AC2","2":"VRAW"},90)
    s.comp("C","C103","100nF/100V",22,26,{"1":"AC1","2":"PGND"},270)
    s.comp("C","C104","100nF/100V",42,26,{"1":"AC2","2":"PGND"},270)
    # A short on VREG_IN or +17V draws only 0.3 A through R_27V: 6 to 11 W in a 1 W resistor, and F1
    # does not open (errata #51). F2 is a resettable fuse (Bourns MF-R010: holds 0.10 A, 0.06 A at
    # 60 C): the rail draws 0.024 A, and at the 0.25 to 0.33 A of a short it trips after 7 to 25 s.
    # Charging C_filt1/2 at switch-on (0.3 A falling with tau = 0.2 s) does not trip it.
    s.comp("FUSE","F2","MF-R010",77,20,{"1":"+33V5","2":"+33V5_F"})
    s.comp("R","R_27V","100R/1W",88,20,{"1":"+33V5_F","2":"VREG_IN"})
    s.comp("CP","C_filt1","1000uF/50V",94,22,{"1":"VREG_IN","2":"GND"},270)
    s.comp("CP","C_filt2","1000uF/50V",101,22,{"1":"VREG_IN","2":"GND"},270)  # extra pre-filter bulk
    s.node("VREG_IN",94,20); s.node("VREG_IN",101,20)
    s.frame(6, 42, 82, 71, "2  +17 V REGULATOR",
        "17.0 V = 1.25 V x (1 + 3 k / 240 R) + 50 uA x 3 k. R_27V with C_filt1 and C_filt2 takes the ripple off VREG_IN (31 V). +17V_PRE feeds only the three JFET stages, "
        "which have no supply rejection of their own (100 R + 220 uF, 7 Hz). The capacitors here are aluminium on purpose: no tantalum beads (errata #51).")
    s.comp("LM317","U1","LM317T",26,54,{"3":"VREG_IN","2":"+17V","1":"ADJ17"},t="ar")
    s.comp("R","R_reg1","240R",36,56,{"1":"+17V","2":"ADJ17"},270)
    s.node("ADJ17",26,58)
    # 3.0k. With the LM317's 50 uA adjust current: 1.25 x (1 + 3000/240) + 50 uA x 3k = 17.0 V
    # typical, 16.4-17.7 V over the reference's 1.20-1.30 V -- the E96 3.09k of errata #10
    # chased a tolerance the regulator does not have (errata #34). SMD board: two 1.5k in
    # series (42 mW each in 0805, a JLCPCB basic part; 3.0k x 83 mW would need a 1206, which
    # is not). THT board: one 3k 0.25 W resistor.
    if PROFILE == "smd":
        s.comp("R","R_reg2","1.5k",36,60,{"1":"ADJ17","2":"ADJ_M"},270)
        s.comp("R","R_reg2b","1.5k",36,64,{"1":"ADJ_M","2":"GND"},270)
    else:
        s.comp("R","R_reg2","3k",36,60,{"1":"ADJ17","2":"GND"},270)
    # aluminium, not the tantalum beads specified until 2026-12: a bead at two thirds of its rated
    # voltage behind 2000 uF is the likeliest part on the board to fail SHORT (errata #51). For 1 uF
    # of tantalum at the output the LM317 sheet takes 25 uF of aluminium; above 25 uF it wants a diode
    # from output to input, or a short on VREG_IN discharges the capacitor through the chip. 22 uF does both.
    s.comp("CP","C_reg_in","10uF/50V",15,56,{"1":"VREG_IN","2":"GND"},270)
    s.node("VREG_IN",13,54,"l")
    s.comp("CP","C_reg_out1","22uF/50V",44,56,{"1":"+17V","2":"GND"},270)
    s.comp("CP","C_adj","10uF/50V",26,60,{"1":"ADJ17","2":"GND"},270)        # ripple rejection 65 -> 80 dB, output noise /10 (noise_frontend.cir)
    s.comp("R","R_pre","100R",63,54,{"1":"+17V","2":"+17V_PRE"})
    s.comp("CP","C_pre","220uF/25V",68,56,{"1":"+17V_PRE","2":"GND"},270)
    s.node("+17V_PRE",72,54,"r")
    s.comp("C","C_reg_out2","100nF/100V",53,56,{"1":"+17V","2":"GND"},270)
    # Mid-rail references for single-supply op-amps. SPLIT into VBIAS_R (reverb)
    # and VBIAS_T (tremolo) so LFO current on the tremolo ref cannot modulate the
    # reverb stage. Each: 4.7k/4.7k + 47uF bypass, up 0.1 s after the rail. With the
    # 100k/100k used until 2026-12 it took 2.4 s: for the first second the op-amp inputs sat below
    # the TL07x input range, an older-die part held its output HIGH in that state and dropped it
    # when the limit was crossed -- a 10 V step into the power amplifier just after it had woken,
    # 25 V at the loudspeaker with the old feedback values and still 10 V with the new ones. Now
    # the op-amps are at rest before the LM1875 wakes: 2-4 V in the whole-amplifier model, whatever
    # the die (errata #50). Costs 1.8 mA per divider.
    s.frame(84, 42, 158, 71, "3  MID-RAIL REFERENCES (8.5 V)",
        "Half of +17V: the zero line of the op-amps, which work from a single supply. Two dividers, so that the LFO's current in VBIAS_T cannot reach the audio path on VBIAS_R (errata #37). "
        "4.7 k, not 100 k, so that they are up before the power amplifier wakes (errata #50). The tone stack has its own, VBIAS_3.")
    s.comp("R","R_vbr1","4.7k",92,56,{"1":"+17V","2":"VBIAS_R"},270)
    s.comp("R","R_vbr2","4.7k",92,60,{"1":"VBIAS_R","2":"GND"},270)
    s.comp("CP","C_vbr","47uF/25V",99,60,{"1":"VBIAS_R","2":"GND"},270)
    s.node("VBIAS_R",105,58,"r")
    s.comp("R","R_vbt1","4.7k",126,56,{"1":"+17V","2":"VBIAS_T"},270)
    s.comp("R","R_vbt2","4.7k",126,60,{"1":"VBIAS_T","2":"GND"},270)
    s.comp("CP","C_vbt","47uF/25V",133,60,{"1":"VBIAS_T","2":"GND"},270)
    s.node("VBIAS_T",139,58,"r")
    # Power flags tell the rule check where a supply enters. It does not look through a fuse or a
    # 0R link, so +33V5 (behind F1) and GND (behind R_gnd) have one each. PGND is driven by the
    # transformer's centre tap and +17V by U1's output pin: no flag there, or a dead regulator would
    # go unnoticed (errata #61).
    s.comp("PWR_FLAG","#FLG1","",71,20,{"1":"+33V5"})
    for x in (57, 65, 71): s.node("+33V5",x,20)
    s.frame(110, 6, 158, 40, "GROUNDS",
        "Two grounds, two symbols. Bars = PGND, the power ground: the charging pulses of C_main, the loudspeaker and the LM1875 return in it, in traces of their own. "
        "Triangle = GND, the signal ground: everything else, the two planes. They meet ONLY through the two 0R links on page 9: SPK_N - R_spk_rtn - PGND and SPK_N - R_gnd - GND (errata #32)."
        + (" The chassis is bonded in ONE place: by the sleeves of metal input jacks (then J_CHS stays empty) or, with insulated jacks, by one wire from J_CHS." if PROFILE == "smd" else "")
        + "\nThe diamonds (PWR_FLAG) are for KiCad's rule check only: +33V5 is fed through a fuse and GND through a link, and it does not look through either.")
    s.comp("PWR_FLAG","#FLG4","",118,34,{"1":"GND"})

    # ---- page 3: Preamp ----
    s = sheet("Preamp")
    s.frame(6, 6, 158, 37, "TWO JFET STAGES (common source)",
        "Input: 1.1 M for the guitar (R_jb and R_g1, 2.2 M each). C_in_pre keeps a pedal's DC out, R_jb holds its jack side at 0 V so that nothing thumps when a guitar is plugged in (errata #39). R_rf1 / C_rf1: RF stopper, 1.6 MHz."
        + (" D_in: ESD diode behind the capacitor (errata #55).\n" if PROFILE == "smd" else "\n") +
        "Bias: R_s1 and R_s2 stay 2.2 k; with C_s1 and C_s2 left out they set the gain as well. A typical JFET puts the drains at 12 V (sources 1.1 V), 8.5 to 14 V is normal. Above 15 V: fit another JFET. Below 8.5 V: the same, or 3.3 k at its source (errata #52).\n"
        "Voicing: as delivered, without C_s1 and C_s2: 21 dB, 2 % distortion at 0.3 V peak of guitar. With C_s1: 33 dB, 1 % at 0.1 V and breaking up above that. With both: 45 dB, 8 % at 20 mV (spice/tran_preamp_headroom.cir, errata #28).")
    s.node("GUITAR_IN",15,25,"l")
    s.comp("C","C_in_pre","100nF",23,25,{"1":"GUITAR_IN","2":"RF1"})
    # DC path for the jack side of C_in_pre: with nothing plugged in GUITAR_IN was a node
    # between a capacitor and two open jack tips, free to drift -- and whatever it had
    # drifted to went through the full gain as a thump when a guitar pulled it to 0 V
    # (errata #39). 2.2 M here and 2.2 M at the gate (R_g1) load the guitar with 1.1 M together;
    # it was 10 M and 1 M until JLCPCB's stock of the 10 M part fell from 56000 to 75 (2026-12).
    s.comp("R","R_jb","2.2M",17,27,{"1":"GUITAR_IN","2":"GND"},270)
    # The tip of the input jack is touched by people in socks: 5 V bidirectional ESD diode (20 pF)
    # behind the coupling capacitor, so no pedal's DC ever reaches it (errata #55). SMD board only.
    if PROFILE == "smd":
        s.comp("ESD","D_in","H5VND5B",28,27,{"1":"RF1","2":"GND"},270)
    # RF stopper at the gate (the guitar cable is the antenna): 1k + 100 pF = 1.6 MHz corner,
    # nothing at audio; 1k adds 4 nV/rtHz against the pickup's own 10 (2026-09-08)
    s.comp("R","R_rf1","1k",35,25,{"1":"RF1","2":"Q1G"})
    s.comp("C","C_rf1","100pF",40,27,{"1":"Q1G","2":"GND"},270)
    s.comp("R","R_g1","2.2M",46,27,{"1":"Q1G","2":"GND"},270)
    s.comp("NJFET","Q1","MMBF5457",54,25,{"3":"Q1G","1":"Q1D","2":"Q1S"})   # 1=D 2=S 3=G
    s.comp("R","R_d1","10k",55,19,{"1":"+17V_PRE","2":"Q1D"},270)
    s.comp("R","R_s1","2K2",55,31,{"1":"Q1S","2":"GND"},270)
    s.comp("CP","C_s1","10uF/25V (opt)",62,31,{"1":"Q1S","2":"GND"},270)
    s.comp("C","C_cpl12","100nF",65,21,{"1":"Q1D","2":"Q2G"})
    s.node("Q2G",75,21); s.node("Q2G",75,25)
    s.comp("R","R_g2","1M",75,27,{"1":"Q2G","2":"GND"},270)
    s.comp("NJFET","Q2","MMBF5457",82,25,{"3":"Q2G","1":"Q2D","2":"Q2S"})
    s.comp("R","R_d2","10k",83,19,{"1":"+17V_PRE","2":"Q2D"},270)
    s.comp("C","C_pres","100pF",94,23,{"1":"Q2D","2":"GND"},270)
    s.comp("R","R_s2","2K2",83,31,{"1":"Q2S","2":"GND"},270)
    s.comp("CP","C_s2","10uF/25V (opt)",90,31,{"1":"Q2S","2":"GND"},270)
    s.comp("C","C_cpl_out","1uF",102,21,{"1":"Q2D","2":"PREAMP_OUT"})   # full-band coupling (errata #20: the generated sheet had only the 470 pF chime cap here = a 1.3 kHz high-pass)
    s.node("PREAMP_OUT",107,21,"r")

    # ---- page 4: Tone Stack -- passive James (Vox-style) Bass/Treble + switchable MID CUT (errata #20) ----
    s = sheet("Tone Stack")
    s.frame(6, 6, 60, 68, "1  IC3: INPUT BUFFER (A), FOLLOWER (B), GYRATOR (C), MAKE-UP GAIN (D)",
        "R_ina / R_inb halve the preamp's signal, so that its full swing stays inside the op-amp's input range; IC3-D makes up for it and for the network with a gain of 4 (errata #46).")
    s.frame(6, 70, 60, 97, "5  REFERENCE AND DECOUPLING", "VBIAS_3 is the zero line of this page only. C_byp3 sits at pin 4 of IC3.")
    # own mid-rail reference (split-bias policy) + bypass
    s.comp("R","R_vb31","4.7k",14,82,{"1":"+17V","2":"VBIAS_3"},270)
    s.comp("R","R_vb32","4.7k",14,86,{"1":"VBIAS_3","2":"GND"},270)
    s.comp("CP","C_vb3","47uF/25V",21,86,{"1":"VBIAS_3","2":"GND"},270)
    s.node("VBIAS_3",27,84,"r")
    s.comp("C","C_byp3","100nF/100V",44,84,{"1":"+17V","2":"GND"},270)
    # A TL07x is specified for inputs down to V- + 4 V. On a 17 V rail with the bias at 8.5 V that is
    # 4.5 V of swing, and Q2 delivers up to 8 V: below the limit an older-die part does not clip,
    # its output flips to the other rail (phase reversal). As a follower IC3-A passed that limit at
    # 0.4 V pk of guitar at ANY volume setting, IC3-D at 0.22 V with Bass at maximum. So the signal
    # is halved in front of IC3-A (R_ina / R_inb) and the gain, x2 in IC3-B before, is x4 in IC3-D:
    # same level at the volume pot, no input below 4.2 V up to 1 V pk at any tone setting, +0.7 dB
    # of hiss (errata #46). Do not put a voltage gain back in front of a follower here.
    s.comp("OPAMP14","IC3","TL074CN",42,36,{"3":"BUFIN","2":"BUF","1":"BUF",            # A: input buffer (low-Z drive for the passive network)
                                               "5":"JOUT","6":"MK_OUT","7":"MK_OUT",       # B: follower behind the passive network
                                               "10":"GYP","9":"GYO","8":"GYO",            # C: gyrator follower (simulated inductor)
                                               "12":"MID","13":"MKN","14":"OBUF",         # D: make-up gain 1 + R_mk1/R_mk2 = 4, drives the volume pot
                                               "4":"+17V","11":"GND"})
    s.node("PREAMP_OUT",19,26,"l")
    s.comp("R","R_ina","100k",23,26,{"1":"PREAMP_OUT","2":"BUFIN"})        # 2:1 with R_inb (PREAMP_OUT is AC-coupled from Q2D)
    s.comp("R","R_inb","100k",29,28,{"1":"BUFIN","2":"VBIAS_3"},270)           # ... and the buffer's input bias
    # James network, bass ladder: BUF -R_j1- JA -[POT_BASS]- JB -R_j2- VBIAS_3 ; C_j1/C_j2 across the pot halves ; wiper -R_j3- JOUT
    # (pot pin 3 = clockwise = the input end = BOOST)
    s.frame(62, 6, 158, 38, "2  BASS AND TREBLE (passive James network)",
        "Both pots at noon = flat. Bass +5 / -7 dB at 100 Hz, treble +6 / -16 dB at 10 kHz: more cut than boost, as in the originals (spice/sweep_tonestack.cir). Clockwise (lug 3) = boost.")
    s.node("BUF",70,30,"l")
    s.comp("R","R_j1","10k",74,30,{"1":"BUF","2":"JA"})
    s.comp("POT","POT_BASS","250k lin",84,30,{"3":"JA","2":"JWB","1":"JB"},180,t="b")
    s.node("JA",80,30); s.node("JB",88,30)
    s.comp("C","C_j1","22nF",82,26,{"1":"JA","2":"JWB"})
    s.comp("C","C_j2","22nF",86,26,{"1":"JWB","2":"JB"})
    s.comp("R","R_j2","10k",94,30,{"1":"JB","2":"VBIAS_3"})
    s.node("VBIAS_3",97,30,"r")
    s.comp("R","R_j3","68k",84,22,{"1":"JWB","2":"JOUT"},90,t="l")
    # treble ladder: BUF -C_j3- JTA -[POT_TREB]- JTB -C_j4- VBIAS_3 ; wiper -R_j4- JOUT
    s.node("BUF",116,30,"l")
    s.comp("C","C_j3","2.2nF",120,30,{"1":"BUF","2":"JTA"})
    s.comp("POT","POT_TREB","250k lin",128,30,{"3":"JTA","2":"JWT","1":"JTB"},180,t="b")
    s.comp("C","C_j4","2.2nF",136,30,{"1":"JTB","2":"VBIAS_3"})
    s.node("VBIAS_3",139,30,"r")
    s.comp("R","R_j4","1k",128,24,{"1":"JWT","2":"JOUT"},90)
    s.node("JOUT",128,20); s.node("JOUT",134,20,"r")
    # make-up gain x4 about VBIAS_3, in IC3-D (behind the tone network and the mid cut)
    s.comp("R","R_mk1","30k",42,55,{"1":"OBUF","2":"MKN"},180)
    s.node("OBUF",49,45); s.node("OBUF",49,55)
    s.comp("R","R_mk2","10k",33,57,{"1":"MKN","2":"VBIAS_3"},270)
    s.node("MKN",33,46); s.node("MKN",33,55)
    # mid cut: series R, then a SWITCHED series-resonant gyrator shunt. L = R_gL*R_gg*C_gg = 4.7k*180k*2.2n = 1.86 H,
    # C_res 22 nF -> f0 ~790 Hz; depth ~10 dB (R_gL vs R_mid), Q ~0.6 (broad 'honk' band). Off = flat.
    s.frame(62, 40, 158, 68, "3  MID CUT (panel switch SW_MID)",
        "Closed: 9 dB less in a broad band round 790 Hz. Open: flat. IC3-C makes R_gg, C_gg and R_gL behave like a 1.9 H coil, which resonates with C_res. R_midb keeps the switch from clicking (errata #39).")
    s.node("MK_OUT",72,54,"l")
    s.comp("R","R_mid","10k",76,54,{"1":"MK_OUT","2":"MID"})
    s.node("MID",82,54)
    s.comp("SW_SPST","SW_MID","MID CUT",86,54,{"1":"MID","2":"MIDSW"})
    # 1 M across the switch: with the switch OPEN its far side (MIDSW) was a floating plate
    # of C_res. "Sitting at mid-rail, no pop" only holds while that node is kept there; left
    # to leak towards 0 V it gave a 5.8 V, 0.3 ms click on closing (errata #39). 1 M against
    # the 10 k of R_mid leaves 0.09 dB of the notch in the "off" position.
    s.comp("R","R_midb","1M",86,60,{"1":"MID","2":"MIDSW"})
    s.node("MID",82,60); s.node("MIDSW",90,60); s.node("MIDSW",90,54)
    s.comp("C","C_res","22nF",96,54,{"1":"MIDSW","2":"GYA"})
    s.node("GYA",102,54)
    s.comp("R","R_gL","4.7k",107,54,{"1":"GYA","2":"GYO"})
    s.node("GYO",111,54,"r")
    s.comp("C","C_gg","2.2nF",107,60,{"1":"GYA","2":"GYP"})
    s.node("GYA",102,60); s.node("GYP",114,60)
    s.comp("R","R_gg","180k",119,60,{"1":"GYP","2":"VBIAS_3"})
    s.node("VBIAS_3",122,60,"r")
    # output buffer -> volume pot (chime cap as a BRIGHT cap across the top half) -> TONE_OUT feeds summer / tank driver / FX send
    s.frame(62, 70, 158, 97, "4  VOLUME",
        "C_treble (\"chime\") lifts the treble at low volume settings. Input 3 is a TAP on the wiper through R_fx_pad, not a guitar input and not an effects return: "
        "leave it unwired, or use it as a line output into 100k or more. Whatever is plugged in there loads the volume control; a shorted plug costs 8 to 13 dB over most of its travel (errata #63).")
    s.node("OBUF",70,82,"l")
    s.comp("C","C_tout","1uF",74,82,{"1":"OBUF","2":"VOLTOP"})
    s.comp("POT","POT_VOL","250k log",86,87,{"3":"VOLTOP","2":"TONE_OUT","1":"GND"},90,t="l")   # 3 = CW = input end: clockwise is louder
    s.node("VOLTOP",86,82)
    s.comp("C","C_treble","470pF",92,82,{"1":"VOLTOP","2":"TONE_OUT"})   # Vox 'chime' -> bright cap (treble lift at low volume)
    s.node("TONE_OUT",97,82); s.node("TONE_OUT",97,87); s.node("TONE_OUT",97,92)
    s.comp("R","R_fx_pad","10k",102,92,{"1":"TONE_OUT","2":"FX_RET"})       # tap for IN3
    s.node("FX_RET",106,92,"r"); s.node("TONE_OUT",106,87,"r")

    # ---- page 5: Reverb (netlist-notes sheet 4) ----
    s = sheet("Reverb")
    s.frame(6, 6, 158, 56, "TANK DRIVER (IC1-A), TANK, RECOVERY (Q_rec), DRY / WET SUMMER (IC1-B)",
        "Driver: half the dry signal (R_drvser / R_drvbias) times 22 = 11 times; halved, it stays inside the op-amp's input range (errata #46). The tank's input is a COIL, 200 ohm + 0.23 H (1475 ohm is its impedance at 1 kHz only); "
        "R_drv3 feeds it a current and keeps it from resonating with C_rev1 (errata #47). R_tg opens the hum loop that the shields of the two tank cables would otherwise close.\n"
        "Recovery: the pedal's reverb switch shorts FS_REV to ground = reverb off; open or no pedal = reverb on, set by POT_REV.\n"
        "Summer: BLEND = -(1.8 x dry + 6 x wet) about VBIAS_R. C_mixfb keeps the stage from peaking at some hundred kHz (errata #31). R_mixp protects pin 5 when +17V is shorted (errata #51). C_byp4 sits at pin 8 of IC1 (errata #49).")
    # IC1-A = tank driver (pins 1,2,3) ; IC1-B = wet/dry summing mixer (pins 5,6,7)
    s.comp("OPAMP8","IC1","TL072CP",58,32,{"3":"DRVP","2":"R_INV","1":"R_DRVO",
            "8":"+17V","4":"GND","5":"MIXP","6":"SUMJ","7":"BLEND"})
    # Tank driver: half the dry signal (R_drvser / R_drvbias), then x22 = 11x as before. Fed directly,
    # its + input followed the volume pot down to 0.9 V with a hot guitar and everything up, where an
    # older-die TL072 turns its output over (input range V- + 4 V); halved it stays above 4.6 V
    # (errata #46). C_drymix is its coupling capacitor too, so C_drvin is gone.
    s.comp("R","R_drvser","220k",29,30,{"1":"DRMX","2":"DRVP"})
    s.comp("R","R_drvbias","220k",37,32,{"1":"DRVP","2":"VBIAS_R"},270)   # lower half of the divider = mid-rail bias
    s.comp("R","R_drv1","100k",58,22,{"1":"R_INV","2":"R_DRVO"})
    s.node("R_INV",51,28); s.node("R_INV",51,22); s.node("R_DRVO",66,22); s.node("R_DRVO",66,29)
    s.comp("R","R_drv2","4.7k",46,28,{"1":"R_INV","2":"VBIAS_R"},180)    # AC gnd via VBIAS_R
    # The one op-amp input that would hang straight on a reference capacitor (C_vbr, 47 uF at 8.5 V): with
    # +17V shorted by a slipping probe it discharged through the input's clamp, 0.2 to 2 A where the data
    # sheet allows 10 mA. 1 k makes that 8 mA (errata #51). The JFET input draws no current: no DC error.
    s.comp("R","R_mixp","1k",46,34,{"1":"VBIAS_R","2":"MIXP"})
    s.node("MIXP",50,34)
    s.comp("C","C_byp4","100nF/100V",74,20,{"1":"+17V","2":"GND"},270)    # at IC1 pin 8
    s.comp("CP","C_rev1","1uF/50V",74,29,{"1":"R_DRVO","2":"TKDRV"})
    # The tank's input is a COIL, 200 ohm + 0.23 H; "1475 ohm" is its impedance at 1 kHz. With the
    # 10 ohm fitted until 2026-12 it resonated with C_rev1 at 330 Hz: +16 dB there, 5 times the
    # coil's rated peak current at full power, and little splash above 2 kHz. 1 k makes the drive
    # a current source over the tank's band (+3.4 dB at 330 Hz); R_wetmix makes up the level
    # (errata #47, spice/ac_reverb_driver.cir).
    s.comp("R","R_drv3","1k",82,29,{"1":"TKDRV","2":"TANK_IN"})
    # The 4FB2A1C grounds BOTH its connectors to the tank chassis ("A"), so the two cable
    # shields and the board make a closed loop -- the largest hum loop in the amplifier: a
    # stray field through the area between the cables drives a current round it, and its
    # drop along the OUTPUT shield is in series with a millivolt signal ahead of a gain of
    # up to 500 (40 milliohm of shield: 20 mV at the loudspeaker per mA; loop_audit.py). The
    # input-cable shield pad returns through R_tg, 10 ohm -- 250 times the shield's own
    # resistance, so the loop is open for hum while the drive coil still has its return
    # (through the output shield with an "A" tank, through R_tg with an insulated-input one).
    s.comp("Reverb_Tank_4FB2A1C","REV1","4FB2A1C",94,31,
            {"1":"TANK_IN","2":"TANK_G","3":"TANK_OUT","4":"GND"})
    s.comp("R","R_tg","10R",87,35,{"1":"TANK_G","2":"GND"},270)
    s.node("TANK_G",87,33)
    s.comp("C","C_rev2","22nF",104,29,{"1":"TANK_OUT","2":"RF2"})
    s.comp("R","R_rf2","1k",112,29,{"1":"RF2","2":"QRG"})            # RF stopper: the tank cable is the other antenna
    s.comp("C","C_rf2","100pF",117,31,{"1":"QRG","2":"GND"},270)
    s.comp("NJFET","Q_rec","MMBF5457",130,29,{"3":"QRG","1":"QRD","2":"QRS"})
    s.comp("R","R_rec_bias","1M",123,31,{"1":"QRG","2":"GND"},270)
    s.comp("R","R_rec1","10k",131,23,{"1":"+17V_PRE","2":"QRD"},270,t="l")
    s.comp("R","R_rec2","2K2",131,35,{"1":"QRS","2":"GND"},270)
    s.comp("CP","C_rec_byp","10uF/50V",138,35,{"1":"QRS","2":"GND"},270)
    # FS_REV = the recovery stage's output node (top of the reverb-level pot, ~10 k source):
    # the pedal's reverb switch shorts it to GND = reverb off. Line open / no pedal = reverb on.
    s.comp("C","C_rev4","100nF",140,25,{"1":"QRD","2":"FS_REV"})
    s.node("FS_REV",144,25,"r")
    s.comp("POT","POT_REV","100k log",18,47,{"3":"FS_REV","2":"WET","1":"GND"},90,t="l")  # reverb-level (wet send); 3 = CW = signal end
    s.node("FS_REV",18,44); s.node("FS_REV",15,44,"l")
    # IC1-B active inverting summer: dry always on, wet via POT_REV.
    # Out = -(1.8 x dry + 6 x wet) about VBIAS_R, low-Z. The wet side is 30k because the tank is
    # driven through 1 k now (errata #47); the 1.8 is taken back by R_rf3 / R_obuf_b (errata #46).
    s.comp("R","R_mixfb","180k",58,44,{"1":"SUMJ","2":"BLEND"})        # summer feedback: makes up for the divider at IC2-B
    # 33 pF across the feedback resistor: the summing node's stray capacitance (op-amp input,
    # socket, pads, trace -- 5 to 25 pF) otherwise puts a pole inside the loop, and the stage peaks
    # by up to 12 dB between 250 and 670 kHz, worst with the reverb pot unplugged
    # (spice/ac_summer_stability.cir, errata #31). The price is 0.35 dB at 7.5 kHz.
    s.comp("C","C_mixfb","33pF",58,50,{"1":"SUMJ","2":"BLEND"})
    s.node("SUMJ",50,36); s.node("SUMJ",50,44); s.node("BLEND",66,44); s.node("BLEND",66,35); s.node("BLEND",70,35,"r")
    s.node("TONE_OUT",15,30,"l")
    s.comp("C","C_drymix","1uF",19,30,{"1":"TONE_OUT","2":"DRMX"})     # dry in (AC)
    s.comp("R","R_drymix","100k",23,34,{"1":"DRMX","2":"SUMJ"},270)        # dry -> summer
    s.node("DRMX",23,30)
    s.comp("C","C_wetmix","1uF",26,47,{"1":"WET","2":"WMX"})         # wet in (post POT_REV)
    s.comp("R","R_wetmix","30k",34,47,{"1":"WMX","2":"SUMJ"})        # wet -> summer
    s.node("SUMJ",44,47); s.node("SUMJ",44,36)
    # (R_fs_rev removed: the level pot already returns FS_REV to GND)

    # ---- page 6: Tremolo (netlist-notes sheet 5) ----
    s = sheet("Tremolo")
    s.frame(6, 6, 62, 78, "1  LFO (IC2-A) AND SPEED",
        "Wien oscillator, 0.6 to 10 Hz, about 5 V peak to peak, limited by the two LEDs in its feedback. LED_rate does not visibly blink (13 uA on average): put a meter on TP_LFO to see it swing. "
        "The two gangs of the speed pot keep both arms of the Wien network equal (errata #19). C_byp5 sits at pin 8 of IC2 (errata #49).")
    # IC2-A = LFO (pins 1,2,3) ; IC2-B = output buffer (pins 5,6,7), drives PA_IN; its feedback is the MRB page
    s.comp("OPAMP8","IC2","TL072CP",38,38,{"3":"LFO_P","2":"LFO_N","1":"LFO_OUT",
            "8":"+17V","4":"GND","5":"OBUF_P","6":"MRB_FB","7":"PA_IN"})
    s.comp("C","C_byp5","100nF/100V",53,46,{"1":"+17V","2":"GND"},270)    # at IC2 pin 8
    s.frame(64, 58, 158, 78, "3  OUTPUT BUFFER (IC2-B)",
        "R_rf3 / R_obuf_b halve the signal for the op-amp's input range (errata #46). Biased from the reverb's VBIAS_R, not from the LFO's reference (errata #37). "
        "Its feedback, from pin 7 to pin 6, is on page 7: gain 1, or with the MRB button pressed up to 5 near 620 Hz.")
    s.node("TREM_OUT",76,69,"l")
    s.comp("C","C_obuf_in","1uF",85,69,{"1":"TREM_OUT","2":"OBUF_IN"})
    # 2:1 in front of the follower (R_rf3 / R_obuf_b), so that the summer's full swing stays inside
    # the TL072's input range: it reached 2.4 V with everything up, and an output that turns over
    # there is a full-scale step into the power amplifier (errata #46). C_rf3: 32 kHz corner, against
    # radio (errata #55).
    s.comp("R","R_rf3","100k",95,69,{"1":"OBUF_IN","2":"OBUF_P"})
    s.comp("C","C_rf3","100pF",101,71,{"1":"OBUF_P","2":"GND"},270)
    # The output buffer is in the AUDIO path: it is biased from the reverb / mixer reference
    # VBIAS_R, not from the tremolo's VBIAS_T. The LFO moves VBIAS_T at its own frequency, by 0.2
    # to 1.0 V pp, most at the slowest speed (R_lfo_fb2 and the Wien shunt arm); through this resistor
    # that used to be 0.35 V pp of sub-audio at the loudspeaker with the depth at zero, and a 2.5 V
    # thump when the footswitch dumped C_drv into the rail (errata #37, tran_tremolo_thump.cir).
    s.comp("R","R_obuf_b","100k",109,71,{"1":"OBUF_P","2":"VBIAS_R"},270)
    s.node("OBUF_P",116,69,"r")
    # Wien network -- SYMMETRIC, dual-gang speed pot (errata #19). The recovered
    # single-arm pot (10k+500k vs a fixed 33k) only oscillates for ~5 % of the pot
    # travel, at 45-80 Hz (spice/sweep_lfo_speed_recovered.cir). With one gang in
    # each arm the attenuation stays 1/3 at every setting: f = 1/(2*pi*(15k+pot)*1u)
    # = 10.6 Hz (pot 0) .. 0.60 Hz (pot 250k); 10.2 and 0.58 Hz in spice/sweep_lfo_speed.cir.
    s.node("LFO_OUT",15,58,"l")
    s.comp("R","R_lfo_ser","15k",19,58,{"1":"LFO_OUT","2":"SPD_A"})   # series arm min-R floor
    s.comp("POT","POT_SPD_A","250k lin dual",29,58,{"3":"SPD_A","2":"WN1","1":"WN1"},180,t="b")  # SPEED gang A (rheostat), series arm
    s.node("WN1",29,55); s.node("WN1",33,55); s.node("WN1",33,58)
    s.comp("C","C_lfo1","1uF",38,58,{"1":"WN1","2":"LFO_P"})
    s.comp("R","R_lfo_sh","15k",44,60,{"1":"LFO_P","2":"SPD_B"},270)     # shunt arm min-R floor
    s.comp("POT","POT_SPD_B","250k lin dual",44,67,{"3":"SPD_B","2":"VBIAS_T","1":"VBIAS_T"},90,t="l")  # SPEED gang B (rheostat), shunt arm -> mid-rail
    s.node("VBIAS_T",47,67); s.node("VBIAS_T",47,71); s.node("VBIAS_T",44,71); s.node("VBIAS_T",40,71,"l")
    s.comp("C","C_lfo2","1uF",52,64,{"1":"LFO_P","2":"VBIAS_T"},270)
    s.node("LFO_P",52,58); s.node("LFO_P",54,58,"r"); s.node("VBIAS_T",52,71)
    s.comp("R","R_lfo_fb1","10k",38,28,{"1":"LFO_OUT","2":"LFO_N"},180)
    s.node("LFO_N",31,34); s.node("LFO_N",31,19); s.node("LFO_OUT",46,35); s.node("LFO_OUT",46,19); s.node("LFO_OUT",49,35,"r")
    # 3.9k: gain 3.56 against the 3 a Wien bridge needs with perfect parts. The 4.7k until 2026-12
    # gave 3.13: 13 % of mismatch between the two arms stopped it, and two gangs 10 % apart with two
    # 10 % capacitors can come to that (errata #48, spice/tran_tremolo_lfo.cir).
    s.comp("R","R_lfo_fb2","3.9k",25,34,{"1":"LFO_N","2":"VBIAS_T"},180) # AC gnd via VBIAS_T
    s.comp("LED","LED_rate","3mm red",38,24,{"2":"LFO_OUT","1":"LFO_N"},180)   # limiter, positive half-cycle (13 uA average: too little to see it blink)
    s.comp("LED","LED_lim","3mm red",38,19,{"2":"LFO_N","1":"LFO_OUT"})   # limiter, negative half-cycle
    # The cold end of the DEPTH pot rests on a capacitor of its own, not on VBIAS_T: the LFO's own
    # currents move VBIAS_T (0.5 V pp at 2.9 Hz, 1.0 V pp at 0.6 Hz), so with DEPTH at zero the
    # level still wobbled by 2 dB, 4 dB at the slow end; now it is 0.1 and 0.9 dB. C_dpt charges to
    # the LFO's mean through the pot and holds still. Do not tie pin 1 to GND itself (8.5 V DC across
    # the pot: every turn of it jerks the LED driver) or to VBIAS_R (the LFO's current back in the
    # audio path, errata #37) -- errata #48.
    s.frame(64, 6, 158, 56, "2  DEPTH, LED DRIVER, VACTROL",
        "Q_trem drives the vactrol's LED with up to 6 mA. It is biased ON: 0.5 mA with the depth at zero (base 0.88 V). The depth pot's cold end rests on a capacitor of its own, C_dpt, so that the level hardly moves there: 0.1 dB, 0.9 dB at the slowest speed (errata #48). "
        "The pedal's tremolo switch shorts FS_TREM, the base, to ground: LED dark, full level, the LFO keeps running. Open or no pedal = tremolo on.\n"
        "R_trem1 and the vactrol's light-dependent resistor are a voltage divider: light = quiet. At full depth the level swings by about 16 dB in the model, a little more at the slowest speed and less at the fastest "
        "(spice/results/tran_tremolo_depth.txt); with the scatter of real vactrols 11 to 21 dB. R_tb keeps TREM_S at 0 V while the cell is dark (errata #38).")
    s.node("LFO_OUT",72,32,"l")
    s.comp("POT","POT_DPT","100k lin",76,36,{"3":"LFO_OUT","2":"DPT_W","1":"DPT_B"},90,t="l")  # DEPTH: scales LFO into the LED
    s.node("LFO_OUT",76,32)
    s.comp("CP","C_dpt","100uF/25V",76,42,{"1":"DPT_B","2":"GND"},270)
    # LED driver: depth-pot wiper -> C_drv -> base -> emitter follower, R_e sets about 5 mA peak; vactrol
    # LED in the collector from +17V via R_c. R_b1 / R_b2 bias the base at 0.88 V, i.e. ABOVE
    # conduction: 0.49 mA flow with no modulation (0.38-0.62 mA over 0-60 C and hFE 100-300). That
    # costs 1.2 dB of level with the depth at zero, and it is what makes the lower half of the depth
    # pot do something. For a weak vactrol lower R_e (330 or 220 ohm; the LED stands 40 mA), and
    # R_b2 only together with it.
    # FS_TREM = the driver's BASE node: the pedal's tremolo switch shorts it to GND -> Q_trem
    # off, vactrol dark, signal at full level (tremolo off, no thump: the LFO keeps running).
    # R_qb isolates the depth-pot wiper / LFO output from that short (1 k, not a dead short
    # through C_drv). Line open / no pedal = tremolo on, set by the depth pot.
    s.comp("CP","C_drv","100uF/25V",83,36,{"1":"DPT_W","2":"QDRV"})
    s.comp("R","R_qb","1k",91,36,{"1":"QDRV","2":"FS_TREM"})
    s.comp("R","R_b1","180k",96,34,{"1":"+17V","2":"FS_TREM"},270)
    s.comp("R","R_b2","10k",96,38,{"1":"FS_TREM","2":"GND"},270)
    s.comp("NPN","Q_trem","2N3904",109,36,{"2":"FS_TREM","3":"QC","1":"QE"})
    # ESD diode on the pedal's tremolo line, which ends directly at a transistor's base (errata
    # #55). FS_REV cannot have one of these: it carries up to 6 V of audio. SMD board only.
    if PROFILE == "smd":
        s.comp("ESD","D_fst","H5VND5B",101,38,{"1":"FS_TREM","2":"GND"},270)
    s.comp("R","R_e","470R",110,42,{"1":"QE","2":"GND"},270)
    s.comp("R","R_c","100R",110,22,{"1":"+17V","2":"VLED"},270)
    s.comp("VTL5C1","VTL1","VTL5C1",130,28,{"2":"VLED","1":"QC","3":"TREM_S","4":"GND"})   # PerkinElmer numbering: 1 = LED cathode, 2 = LED anode (errata #25)
    s.node("VLED",110,27); s.node("QC",110,29)
    s.node("BLEND",136,20,"l")
    s.comp("R","R_trem1","10k",140,20,{"1":"BLEND","2":"TREM_OUT"})  # series; VTL1 LDR shunts to GND
    s.node("TREM_OUT",145,20); s.node("TREM_OUT",147,20,"r")
    # C_dc_blk holds off the 8.5 V of the summer output. As a 10 uF electrolytic its leakage
    # had nowhere to go while the vactrol was dark (50 M): TREM_S crept up to 3-7 V over
    # minutes, and the next time the LED lit that charge was dumped into the audio --
    # 8 V pp at the loudspeaker with a typical capacitor, rail to rail with a leaky one
    # (errata #38). Now a ceramic (2.2 uF X7R: leakage in nanoamps) and a bleeder that pins
    # TREM_S to ground: 220 k costs 0.4 dB of depth.
    s.comp("C","C_dc_blk","2.2uF",145,24,{"1":"TREM_OUT","2":"TREM_S"},270)
    s.node("TREM_S",145,27)
    s.comp("R","R_tb","220k",145,30,{"1":"TREM_S","2":"GND"},270)
    # (R_fs_trem removed: R_b2 is the base node's return)

    # ---- page 7: MRB (netlist-notes sheet 6) ----
    # Until 2026-12 the coil hung as a parallel circuit across the signal: a band-pass that made nothing louder and most of
    # it 13 to 30 dB quieter. The original's button is a boost, +14 dB near 600 Hz (spice/ac_mrb_original.cir). This one is
    # too: the coil and its capacitor in series, at the foot of IC2-B's feedback (errata #67). It sits behind VOLUME, so it
    # does the same at every setting of the controls; the original's went down to nothing with TREBLE.
    s = sheet("MRB")
    s.frame(6, 6, 158, 45, "MRB: MID-RESONANCE BOOST",
        "The feedback of the output buffer IC2-B (page 6). At rest Q_mrb conducts and shorts R_mrb_f: gain 1. With the pedal's button pressed FS_MRB pulls the gate down, Q_mrb opens, and the gain is 1 + R_mrb_f / (R_mrb_s + L1 + C_mrb_600): "
        "+13 dB near 620 Hz, where coil and capacitor cancel each other, 6 dB at 420 and 920 Hz, next to nothing below 200 Hz and above 3 kHz (spice/ac_mrb.cir, errata #67). Nothing gets quieter.\n"
        "Less of it: R_mrb_f 3.3 k = 11 dB, 2.2 k = 9 dB. Lower: 56 nF at C_mrb_450 = 455 Hz. Higher: " + ("leave C_mrb_600c out = 755 Hz. " if PROFILE == "smd" else "47 nF for C_mrb_600 = 735 Hz. ") +
        "Without L1 the button does nothing and the amplifier plays on.\n"
        "The pedal's line carries DC only. For the MRB without a pedal: a switch between the pads MRB and G of FS1.")
    s.node("PA_IN",16,23,"l"); s.node("PA_IN",44,21); s.node("MRB_FB",16,27,"l")
    s.comp("R","R_mrb_f","4.7k",24,25,{"1":"PA_IN","2":"MRB_FB"},270)
    # 100 pF across it: the stray capacitance at pin 6 and in the coil's winding would leave IC2-B 24 degrees of phase
    # margin in the worst case with the button pressed; with it 66 (spice/ac_mrb.cir).
    s.comp("C","C_mrb_f","100pF",32,25,{"1":"PA_IN","2":"MRB_FB"},270)
    # A JFET as a switch, on without a gate voltage: when anything in its control fails open, or without a pedal, the MRB is
    # off. The gate hangs on PA_IN, so it follows the signal and 1 M is no load. Pulled down by the pedal it is 7 V below the
    # channel, pinch-off is 3 V at most, and PA_IN needs 0.5 V to drive the power amplifier fully.
    s.comp("NJFET","Q_mrb","MMBFJ113" if PROFILE == "smd" else "J113",45,25,{"3":"MRB_G","1":"MRB_FB","2":"PA_IN"},180,t="l")
    s.comp("R","R_mrb_g","1M",52,23,{"1":"PA_IN","2":"MRB_G"},270)
    # D_mrb keeps the +17 V of the open line away from the gate
    s.comp("D","D_mrb","1N4148",59,25,{"2":"MRB_G","1":"MRB_CTL"})
    # Pulled up to +17 V; 10 k and 100 nF take the click, and whatever the pedal's cable catches, off the line
    s.comp("R","R_mrb_pu","220k",68,23,{"1":"+17V","2":"MRB_CTL"},270)
    s.comp("C","C_mrb_ctl","100nF/100V",77,27,{"1":"MRB_CTL","2":"GND"},270)
    s.comp("R","R_mrb_fs","10k",86,25,{"1":"MRB_CTL","2":"FS_MRB"})
    s.node("FS_MRB",92,25,"r")
    # The resonance: 1 H with 66 nF (SMD board: 3 x 22 nF C0G, a part the board has anyway) or 68 nF (THT board: one film
    # capacitor). R_mrb_s with the coil's own losses sets the height of the peak, and its width.
    s.node("MRB_FB",24,35)
    s.comp("R","R_mrb_s","1k",30,35,{"1":"MRB_FB","2":"MRB_L"})
    s.comp("L","L1","1H toroid",40,35,{"1":"MRB_L","2":"MRB_T"})
    if PROFILE == "smd":
        s.comp("C","C_mrb_600","22nF",50,37,{"1":"MRB_T","2":"GND"},270)
        s.comp("C","C_mrb_600b","22nF",59,37,{"1":"MRB_T","2":"GND"},270)
        s.comp("C","C_mrb_600c","22nF",68,37,{"1":"MRB_T","2":"GND"},270)
    else:
        s.comp("C","C_mrb_600","68nF",50,37,{"1":"MRB_T","2":"GND"},270)
    s.comp("C","C_mrb_450","56nF (opt)",79,37,{"1":"MRB_T","2":"GND"},270)

    # ---- page 8: Power Amp (netlist-notes sheet 7) ----
    s = sheet("Power Amp")
    s.frame(6, 6, 158, 61, "POWER AMPLIFIER: LM1875, gain 23 (27 dB)",
        "R_lp / C_lp roll the treble off at the INPUT, -3 dB at 8.1 kHz; the feedback stays purely resistive, because the LM1875 needs a noise gain of 10 or more at every frequency (errata #35). Bass: -3 dB at 19 Hz with a loudspeaker, 22 Hz into 8 ohm. PA_INV is a high-impedance node: short, and away from PA_OUT. "
        "Pin 3, the decoupling, the Zobel network and D2 return on PGND; C_byp1 sits right across pins 3 and 5 (errata #49). C_zobel is a film type and R_zobel a fusible one: a shorted C_zobel puts some 16 W into the resistor, and F1 does not open (errata #51).\n"
        "NO BANG when the mains comes on or comes back (errata #66): Q_mute joins the + input with the foot of the feedback and so takes the signal gain away while the supplies are down. It conducts without a supply. When PA_BREF has risen to 9.5 V, some 1.8 s after switching on, Q_unmute pulls its gate to ground, and it is out of the way. "
        "D_det charges C_det from the transformer: AC_OK is 22 V while the mains is there. When it goes, D_ref pulls the reference down within 0.1 s, long before the rail falls, and the amplifier is muted again. R_foot / C_foot let the feedback's foot follow the reference exactly as the + input does.")
    output_stage(s)

    # ---- page 9: Switching / I-O ----
    s = sheet("Switching / I-O")
    s.frame(6, 6, 50, 50, "1  INPUT JACKS",
        "Inputs 1 and 2 are in parallel: guitar. Input 3 is NOT a third input: it is a tap on the volume control's wiper through 10 k. There is no effects loop: nothing returns here. Leave it unwired, or use it as a line output (errata #63).")
    s.comp("JACK","J_IN1","Input 1",16,19,{"1":"GUITAR_IN","2":"GND"},t="a")
    s.comp("JACK","J_IN2","Input 2",16,31,{"1":"GUITAR_IN","2":"GND"},t="a")
    s.node("GUITAR_IN",24,18); s.node("GUITAR_IN",24,30); s.node("GUITAR_IN",27,18,"r")
    s.comp("JACK","J_IN3","IN3 / line tap",16,43,{"1":"FX_RET","2":"GND"},t="a")
    s.node("FX_RET",27,42,"r")
    s.frame(52, 6, 100, 50, "2  FOOTSWITCH",
        "Every pedal switch closes its line to ground. The numbers here are the pads on the board, NOT the pins of the plug: on the original's 6-pin DIN plug 1 is tremolo, 3 reverb, 4 MRB and 6 the common (errata #68). FS_REV closed = reverb off. FS_TREM closed = tremolo off. FS_MRB closed = MRB on (a push button on the original pedal). With no pedal: reverb and tremolo follow their panel pots, the MRB is off (errata #27).")
    s.comp("Footswitch_DIN6","FS1","DIN-6",82,27,
            {"1":"FS_REV","2":"FS_TREM","3":"FS_MRB","4":"GND","5":"GND","6":"GND"},t="b")
    s.frame(102, 6, 158, 50, "3  LOUDSPEAKER AND THE STAR POINT",
        "The loudspeaker's minus terminal, SPK_N, is the only place where the grounds meet. R_spk_rtn takes the speaker's current back to the reservoir on PGND; R_gnd hangs the signal ground on the same point, so the amplifier's output is measured from exactly where the speaker sits (errata #32). The original loudspeaker has 4 ohm. Leave the socket AUXILIARY SPEAKER unwired: two of 4 ohm in parallel are too little for the LM1875 (errata #68).")
    speaker_and_star(s, 136, 24)

    for sh, (x, y) in zip(sheets, ((6, 73), (6, 39), (62, 99), (6, 58), (6, 80), (6, 47), (6, 63), (6, 52))):
        add_test_points(sh, x, y)
    name_neighbours(sheets)
    return list(sheets)

def output_stage(s):
    """The LM1875 stage: on the Power Amp sheet, and again on the Class-A sheet (gen_classa.py), so
    that the two cannot drift apart as they did until 2026-12 (errata #60)."""
    # The guitar's treble roll-off (-3 dB at 8.1 kHz) is an RC in front of the + input. Until 2026-11
    # it was C_fb_hf, 1 nF across R_fb: that takes the amplifier's noise gain from 23 down to 1 above
    # ~160 kHz, and the LM1875 is only compensated for gains of 10 or more (data sheet, "Stability"):
    # 16 to -9 degrees of phase margin in ac_pa_stability.cir, 80 to 56 with the roll-off here. R_lp is
    # also the RF stopper the data sheet asks for at the input (errata #35). It is 10 k (1 k until 2026-12), so that
    # Q_mute has something to work against.
    s.node("PA_IN",14,34,"l")
    s.comp("C","C_in_pa","100nF",18,34,{"1":"PA_IN","2":"PA_LP"})
    s.comp("R","R_lp","10k",26,34,{"1":"PA_LP","2":"PA_BIAS"})
    s.comp("C","C_lp","2.2nF",33,36,{"1":"PA_BIAS","2":"GND"},270)
    # The reference: half of VREG_IN, the filtered supply of the small stages, then C_bref, then R_bias3 into the
    # + input. On the rail itself and without C_bref its ripple would make 0.7 mV of hum at the loudspeaker, 4 mV at full
    # power (ac_hum_psrr.cir, errata #21); either of the two filters is enough. C_bref's work is the slow rise: the output
    # follows the reference through C_out into the loudspeaker (errata #66). VREG_IN lies 2.5 V below the rail; the current of
    # R_mute, which has to pass R_fb, lifts the output 1.5 V above the reference: 0.6 V above the middle of the rail.
    s.comp("R","R_bias1","180k",29,20,{"1":"VREG_IN","2":"PA_BREF"},270)
    s.comp("R","R_bias2","180k",29,24,{"1":"PA_BREF","2":"MUTE_B"},270)
    s.comp("R","R_unmute","10k",29,28,{"1":"MUTE_B","2":"GND"},270)          # the foot of the divider feeds the base of Q_unmute, see 2. below
    s.comp("CP","C_bref","10uF/50V",36,24,{"1":"PA_BREF","2":"GND"},270)
    s.comp("R","R_bias3","100k",45,28,{"1":"PA_BREF","2":"PA_BIAS"},270)
    s.node("PA_BREF",45,22); s.node("PA_BIAS",45,34); s.node("PA_BREF",50,22,"r")
    s.comp("LM1875","IC_PA","LM1875T",60,36,{"1":"PA_BIAS","2":"PA_INV","4":"PA_OUT","5":"+33V5","3":"PGND"},t="ar")
    # 220k / 10k / 2.2 uF, the impedance level of the data sheet's own single-supply circuit (Fig. 2: 200k / 10k),
    # so that C_gain can be a small one (errata #50). PA_INV is a 9.6 k node: keep it short and away from PA_OUT (class HiZ).
    s.comp("R","R_fb","220k",60,46,{"1":"PA_INV","2":"PA_OUT"})
    s.node("PA_INV",51,38); s.node("PA_INV",51,46); s.node("PA_OUT",69,46); s.node("PA_OUT",69,36)
    s.comp("R","R_gain","10k",51,48,{"1":"PA_INV","2":"PA_GAIN"},270)
    # ---- no bang when the mains comes on or comes back (errata #66). Three things, and it takes all three:
    # 1. The foot of the feedback stands on the reference, not on ground: R_foot / C_foot follow PA_BREF with the same
    #    10 ms as the + input does through R_bias3 / C_in_pa. A moving reference is then no difference between the two
    #    inputs, and the output follows it one to one instead of 23 times.
    s.comp("CP","C_gain","2.2uF/50V",51,52,{"1":"PA_GAIN","2":"PA_FOOT"},270)
    s.comp("CP","C_foot","10uF/50V",56,56,{"1":"PA_FOOT","2":"GND"},270)
    s.comp("R","R_foot","1k",62,54,{"1":"PA_FOOT","2":"PA_BREF"})
    s.node("PA_FOOT",56,54); s.node("PA_BREF",66,54,"r")
    # 2. Q_mute joins the + input with the foot of the feedback: the amplifier's gain for what comes from the
    #    preamplifier is then gone, its loop gain is not. A JFET conducts without a voltage at its gate, so it mutes
    #    by itself while the supplies are down. Q_unmute ends it: its base sits at the foot of the bias divider and gets its
    #    0.5 V when the reference has risen to 9.5 V, some 1.8 s after switching on. It pulls the gate to ground, and Q_mute is
    #    out of the way. The window (errata #66): below 7 V the inputs of the LM1875, which rest near 6 V until it wakes, are not
    #    settled, and a step of 3 V goes out; 11 V is all that is left of the reference at 108 V mains when 4 ohm are overdriven.
    #    From 60 to 0 C the 9.5 V become 7.4 to 11 V: it just fits. R_bias1 / R_bias2 are 180k and not 100k so that C_gain has
    #    lost, through R_bias3, what the sleeping LM1875 put into it.
    #    On REV E a zener diode of 6.8 V held the gate, a few volts below the signal only: with some J113s the mute closed on
    #    the negative peaks of an overdriven amplifier, and with early parts it let go before the op-amps had settled.
    #    R_mute has to hang on PA_GAIN. On PA_FOOT the gate loses its hold on the channel after a cut of 2 to 3 s: 25 V. On PA_BIAS
    #    its 7 uA, which come and go with the mute, would be a signal, 23 times amplified. And no capacitor at the gate.
    s.comp("NJFET","Q_mute","MMBFJ113" if PROFILE == "smd" else "J113",41,44,{"3":"MUTE_G","1":"PA_BIAS","2":"PA_GAIN"},t="r")
    s.node("PA_BIAS",42,34); s.node("PA_GAIN",42,50)
    s.comp("R","R_mute","2.2M",37,47,{"1":"MUTE_G","2":"PA_GAIN"},270); s.node("MUTE_G",37,44); s.node("PA_GAIN",37,50)
    s.comp("NPN","Q_unmute","2N3904",26,48,{"2":"MUTE_B","3":"MUTE_G","1":"GND"}); s.node("MUTE_G",27,44)
    # 3. D_ref pulls the reference down as soon as the mains is gone, long before the rail is. C_det holds 22 V, topped
    #    up from one end of the winding 60 times a second; without the mains it falls below the reference in 30 ms.
    #    So every return of the mains, after 0.05 s or after an hour, is a start from the muted state.
    #    R_det1 limits the current of a shorted C_det (0.3 W, no fuse needed).
    s.node("AC1",86,21,"l")
    s.comp("D","D_det","1N4007",90,21,{"2":"AC1","1":"AC_PK"})
    s.comp("R","R_det1","1k",97,21,{"1":"AC_PK","2":"AC_OK"})
    s.comp("CP","C_det","10uF/50V",103,23,{"1":"AC_OK","2":"PGND"},270)
    s.comp("R","R_det2","10k",111,23,{"1":"AC_OK","2":"PGND"},270)
    s.comp("D","D_ref","1N4007",120,21,{"1":"AC_OK","2":"PA_BREF"},180)
    s.node("AC_OK",103,21); s.node("AC_OK",111,21); s.node("PA_BREF",125,21,"r")
    # Zobel 10 ohm + 100 nF, not the data sheet's 1 ohm + 220 nF: the loop model keeps more phase
    # margin with these (62 degrees against 35 if the chip has 5 ohm of output resistance, which its
    # data sheet does not give). C_zobel is all that keeps 16 V DC off R_zobel: shorted, it puts 12
    # to 19 W into it and F1 does not open. So the capacitor is a film type (on the SMD board too) and
    # the resistor a flameproof FUSIBLE one (Vishay NFR25H, opens within seconds at that power) --
    # errata #51.
    s.comp("R","R_zobel","10R/0.5W",90,38,{"1":"PA_OUT","2":"ZOB"},270)
    s.comp("C","C_zobel","100nF/100V",90,42,{"1":"ZOB","2":"PGND"},270)
    s.node("PA_OUT",90,36)
    s.comp("CP","C_out","2200uF/35V",102,36,{"1":"PA_OUT","2":"SPK_P"})
    # Holds the loudspeaker side of C_out at 0 V when no speaker is connected. Without it that side
    # sat at 16 V, and plugging the speaker into the running amplifier sent 2.5 A through it (errata #50)
    s.comp("R","R_spk_bl","1k",112,38,{"1":"SPK_P","2":"SPK_N"},270)
    s.node("SPK_P",120,36,"r")
    s.comp("D","D1","1N4007",79,34,{"2":"PA_OUT","1":"+33V5"},90)   # anode (2) on the output, cathode (1) on the rail
    s.comp("D","D2","1N4007",79,38,{"2":"PGND","1":"PA_OUT"},90)    # anode (2) on power ground, cathode (1) on the output
    s.comp("C","C_byp1","100nF/100V",138,38,{"1":"+33V5","2":"PGND"},270)   # pin 5 to pin 3, at the IC (its place: gen_pcb.py)
    s.comp("CP","C_byp2","47uF/50V",146,38,{"1":"+33V5","2":"PGND"},270)

def speaker_and_star(s, x, y):
    """Loudspeaker and the two 0R links (also on the Class-A sheet)."""
    s.comp("SPEAKER","LS1","10in Bulldog",x,y,{"1":"SPK_P","2":"SPK_N"})
    s.node("SPK_P",x-6,y-1,"l")
    s.comp("R","R_spk_rtn","0R",x-6,y+6,{"1":"SPK_N","2":"PGND"},270,t="l")
    # THE star: the only connection between the signal ground (the planes) and everything
    # else. It taps SPK_N, the loudspeaker's own return terminal: the power amp then amplifies
    # exactly "input minus the potential of the speaker's - terminal", and no drop in the 0R
    # link R_spk_rtn or anywhere on the power ground can appear in series with the signal.
    # The star is in the NETLIST (three nets), not in the placement: wherever the router
    # puts these traces, the reservoir's charging pulses have no path through SPK_N or GND.
    s.comp("R","R_gnd","0R",x-3,y+6,{"1":"SPK_N","2":"GND"},270)
    s.node("SPK_N",x-3,y+1); s.node("SPK_N",x-6,y+1); s.node("SPK_N",x-10,y+1,"l")

# ----------------------------------------------------------------------------
# What must be true of the drawings (the generator stops on it, and the gate asks for the list)
# ----------------------------------------------------------------------------
def layout_problems():
    """Texts and symbols of the last build() that lie over something else or outside the frame,
    the root page included: a list of sentences, empty = good."""
    return [p for s in SHEETS_BUILT + ([root_page(SHEETS_BUILT)] if SHEETS_BUILT else []) for p in s.problems()]

def net_problems():
    """Nets that end on a single pin (a misspelt name: KiCad's ERC says nothing when that pin is a
    passive one), and references used twice."""
    pins, refs = {}, [c["ref"] for c in COMPONENTS]
    for c in COMPONENTS:
        if c["libsym"] != "PWR_FLAG":
            for p, n in c["nets"].items(): pins.setdefault(n, []).append(f"{c['ref']} pin {p}")
    return [f"net {n} has only one pin, {v[0]}" for n, v in sorted(pins.items()) if len(v) < 2] + [f"{r} is there twice" for r in sorted({r for r in refs if refs.count(r) > 1})]

REV, DATE = "F", "2026-12"           # printed on the board too. Another letter whenever circuit or copper change after an order package was published. Not the day of the run: the same circuit gives the same files
def title_block(title, root=False):
    where = "exploration only: on neither board" if root else {"smd": "SMD board (kicad/smd/)", "tht": "through-hole board (kicad/)"}[PROFILE]
    return (f'  (paper "A3")\n  (title_block (title "Vox Cambridge Reverb rebuild: {title}") (date "{DATE}") (rev "{REV}") (company "{where}")\n'
            f'    (comment 1 "Generated: change kicad/gen/{"gen_classa" if root else "gen_kicad"}.py, not this drawing.")\n'
            '    (comment 2 "Voltages and levels are simulated. Nothing has been built or measured yet."))')

def root_page(sheets):
    """Page 1: the signal path as a block diagram. The blocks are the other pages."""
    s = Sheet("Overview", ROOT_SCH[PROFILE]); s.uuid = root_uuid(); of = {z.title: z for z in sheets}
    s.note("SIGNAL PATH", 7, 7, 60, 2.5, True)
    s.note("One circuit, two boards. A signal keeps its name on every page and on the board; the numbers in brackets beside a flag are the other pages it goes to. "
           "GND, PGND, +17V and +33V5 have symbols of their own and are the same net on every page.\n"
           "The drawings are generated from kicad/gen/gen_kicad.py. To change the circuit, change that file and run kicad/gen/build.sh; what is changed here by hand is lost with the next run. "
           "Do not annotate in KiCad: the references are fixed names that the board, the parts lists and the documents use.", 7, 9.5, 148)
    s.block(of["Switching / I-O"], 8, 24, 30, 66, "page 9\n\nInput jacks 1 and 2, footswitch socket, loudspeaker, and the star point where signal ground and power ground meet.")
    s.block(of["Preamp"], 42, 24, 64, 36, "page 3\n\nTwo JFET stages, 21 dB as delivered.")
    s.block(of["Tone Stack"], 76, 24, 98, 36, "page 4\n\nBass, treble, mid cut, volume.")
    s.block(of["Reverb"], 110, 24, 132, 36, "page 5\n\nTank driver, recovery, dry / wet summer.")
    s.block(of["Tremolo"], 110, 50, 132, 62, "page 6\n\nLFO, vactrol; output buffer.")
    s.block(of["MRB"], 139, 50, 157, 62, "page 7\n\nMRB: mid-resonance boost, switched by the pedal.")
    s.block(of["Power Amp"], 62, 50, 84, 62, "page 8\n\nLM1875, gain 23.")
    s.block(of["Power Supply"], 62, 78, 98, 90, "page 2\n\nTransformer 48 V CT, two-diode full wave, 4700 uF; LM317 for +17 V; two mid-rail references.")
    for a, b, name, x, y in (((30, 30), (42, 30), "GUITAR_IN", 31, 28.8), ((64, 30), (76, 30), "PREAMP_OUT", 65, 28.8), ((98, 30), (110, 30), "TONE_OUT", 99, 28.8),
                             ((121, 36), (121, 50), "BLEND", 122, 42), ((132, 54), (139, 54), "PA_IN", 133.5, 52.8), ((139, 58), (132, 58), "MRB_FB", 133, 56.8),
                             ((110, 56), (84, 56), "PA_IN", 95, 54.8), ((62, 56), (30, 56), "SPK_P, SPK_N", 42, 54.8), ((73, 78), (73, 62), "+33V5", 74, 69)):
        s.arrow(a, b); s.note(name, x, y, 12)
    s.arrow((92, 78), (92, 72), (104, 72)); s.note("+17V, +17V_PRE and the mid-rails, to pages 3 to 7", 105, 71.5, 40)
    return s
def write_root(sheets): root_page(sheets).render()

# ----------------------------------------------------------------------------
# Project files
# ----------------------------------------------------------------------------
# Net classes: the widths and clearances of the router and the custom DRC rules (.kicad_dru) go by them.
NET_CLASSES = {
 "HighCurrent": "+33V5 SPK_P SPK_N PA_OUT VRAW AC1 AC2 ZOB BR_NEG PGND PGND_CT",     # charging pulses, output stage, loudspeaker (PGND_CT: stitch.py's name for T1's own branch while it routes)
 "Power":       "VREG_IN +17V GND +17V_PRE +33V5_F",                                # supplies of some 30 mA
 "TankDrive":   "R_DRVO TKDRV TANK_IN",                                             # 3 V rms, to be kept away from the 20 mV that come back
 # nodes that pick up: millivolts, or a high impedance in front of a lot of gain. (Not here although they are 17 to 66 k at 1 kHz, because
 # they carry volts and little gain follows: DRMX, WMX, SUMJ, GYP, FX_RET. Nor the MRB's nets: 5 k at most, or DC. More nets only make the routing harder.)
 "HiZ":         "GUITAR_IN RF1 Q1G Q2G RF2 QRG TANK_OUT JA JB JWB JTA JTB JWT JOUT TONE_OUT DRVP OBUF_IN WN1 LFO_P PA_BIAS FS_REV WET BUFIN OBUF_P PA_INV"}
def project_settings(pro, profile):
    """Put into a project file what follows from this file: name, sheets, net classes, page numbers beside the flags."""
    name = project(profile); root = uid(name, "root")
    pro["meta"]["filename"] = name + ".kicad_pro"
    pro["sheets"] = [[root, name]] + [[uid(name, f, "sheet"), t] for t, f in SHEET_FILES.items()]
    pro["schematic"]["top_level_sheets"] = [dict(filename=ROOT_SCH[profile], name=name, uuid=root)]
    pro["schematic"]["drawing"].update(intersheets_ref_show=True, intersheets_ref_own_page=False, intersheets_ref_prefix="", intersheets_ref_suffix="")
    pro["net_settings"]["netclass_patterns"] = [dict(netclass=c, pattern=n) for c, nets in NET_CLASSES.items() for n in nets.split()]
    return pro
def write_project_file():
    """kicad/cambridge_reverb.kicad_pro holds the design rules, kept by hand; the rest is renewed here.

    One test is switched off in it: lib_footprint_mismatch. The boards leave out the copper that a
    through-hole pad has no use for on the inner layers (rf_audit.py), so nearly every such footprint
    differs from its library. The other entries at "ignore" are names that came after KiCad 8.0;
    they do nothing here and are off by default there."""
    p = os.path.join(ROOT, "cambridge_reverb.kicad_pro"); pro = project_settings(json.load(open(p)), "tht")
    open(p, "w").write(json.dumps(pro, indent=2) + "\n")

SMD_RULES = {"hc_to_signal": 0.4, "tank_drive_to_return": 0.6}      # mm, on the smaller board (route_board.CLASS_CLEARANCE_UM has the same numbers for the router)
def smd_rules(text):
    """The custom DRC rules of the SMD board: the master's, with the distances of SMD_RULES in the rule and in its comment."""
    out, todo = [], dict(SMD_RULES)
    for part in re.split(r"(?m)^(?=# \d+\. )", text):               # one numbered comment and its rule
        m = re.search(r"\(rule (\w+).*?\(min ([\d.]+)mm\)", part, re.S)
        if m and m[1] in todo: part = re.sub(rf"\b{re.escape(m[2])}( ?)mm\b", rf"{todo.pop(m[1]):g}\1mm", part)
        out.append(part)
    if todo: raise ValueError(f"cambridge_reverb.kicad_dru has no rule {', '.join(todo)}")
    return "".join(out).replace("(version 1)\n", "(version 1)\n# SMD board. Written by gen_kicad.py from ../cambridge_reverb.kicad_dru: change that file, not this one.\n", 1)

def write_smd_project_files():
    """kicad/smd/ is a self-contained KiCad project: the main project's settings and custom rules with
    the smaller board's sizes, library tables pointing one level up."""
    pro = project_settings(json.load(open(os.path.join(ROOT, "cambridge_reverb.kicad_pro"))), "smd")
    # Rail vias sized to fit the 1.2 mm gaps between parts (a 1.2 / 1.4 mm via never found room and the
    # +17V / +33V5 links stayed open). 0.5 mm of track is plenty for the 30 mA of the +17V rail, a 0.6 mm
    # hole for the 1.7 A peak of PA_OUT / +33V5.
    SMD_CLASS = {"HighCurrent": dict(track_width=1.5, clearance=0.25, via_diameter=1.2, via_drill=0.6),
                 "Power":       dict(track_width=0.5, clearance=0.25, via_diameter=0.8, via_drill=0.4),
                 "HiZ":         dict(track_width=0.3, clearance=0.25, via_diameter=0.8, via_drill=0.4)}
    for cls in pro["net_settings"]["classes"]: cls.update(SMD_CLASS.get(cls["name"], {}))
    smd = lambda name: os.path.join(ROOT, "smd", name)
    open(smd("cambridge_reverb_smd.kicad_pro"), "w").write(json.dumps(pro, indent=2) + "\n")
    open(smd("cambridge_reverb_smd.kicad_dru"), "w").write(smd_rules(open(os.path.join(ROOT, "cambridge_reverb.kicad_dru")).read()))
    for tbl in ("sym-lib-table", "fp-lib-table"):
        open(smd(tbl), "w").write(open(os.path.join(ROOT, tbl)).read().replace("${KIPRJMOD}/", "${KIPRJMOD}/../"))

def write_files(sheets):
    """Everything this script writes, for the profile that is set and the sheets of its build(). (verify.py does it in a copy and compares.)"""
    write_primitives_lib()
    for sh in sheets: sh.render()
    write_root(sheets); write_project_file()
    if PROFILE == "smd": write_smd_project_files()

if __name__ == "__main__":
    import argparse, sys
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", choices=("tht", "smd"), default=PROFILE,
                    help="footprint profile / output dir: tht -> kicad/, smd -> kicad/smd/")
    set_profile(ap.parse_args().profile)
    sheets = build(); bad = net_problems() + layout_problems()
    write_files(sheets)                      # (also when something is wrong: to look at it)
    for b in bad: print(b)
    print(f"{len(bad)} PROBLEMS in the {PROFILE} schematic, see above" if bad else
          f"generated root + {len(sheets)} sheets, {len(COMPONENTS)} parts  [profile {PROFILE} -> {os.path.relpath(OUTDIR, os.path.join(ROOT, '..'))}]")
    sys.exit(1 if bad else 0)
