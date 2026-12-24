#!/usr/bin/env python3
"""The whole amplifier, transformer to loudspeaker, simulated from the schematic itself.

kicad-cli exports the netlist of the schematic, and every part in it becomes one element of an ngspice deck:
its own value, its own nets, the three grounds included. Nothing is typed by hand, so a wrong net, a wrong value
or a swapped pin in the schematic is in the simulation as well. The .cir decks beside this file look at one stage
each; this one shows what the stages do to each other and to the supply.

  python3 spice/full_amp.py               every run, writes spice/results/full_amp.txt
  python3 spice/full_amp.py --quick       dc, signal and range only; prints them and what changed against the
                                          results file, writes nothing
  options   --only dc,signal,range,mrb,power,switch,fault,model   some of the runs (prints, writes nothing)
            --jobs N          ngspice processes at a time (default: one per core)
            --netlist B=FILE  use this exported netlist for board B (smd or tht), not the schematic
            --out FILE        write there;  --keep DIR  keep decks, raw data and logs

The runs, all of the SMD board's schematic; dc, signal and mrb are repeated with the THT board's and must agree:
  dc       voltage of every net, no signal, 108 / 120 / 132 V mains, all slow capacitors settled
  signal   1 kHz from the input jack: level at every test point and the frequency response of the whole chain
  range    lowest and highest input voltage of every op-amp with a loud guitar (errata #46)
  mrb      the pedal's MRB button: how much louder the middle gets, the hiss, and the click (errata #67)
  power    clean output into 8 ohm with the supply sagging: sustained, and at the start of a note
  switch   the thump at switching on, off and after power cuts of 0.05 to 30 s, played into and not; and the bang without
           the parts that prevent it (errata #66)
  fault    shorts and opens in the supply and at the output: what burns, what opens (errata #51)
  model    the LM1875 model on the test circuit of its data sheet, against the data sheet's figures

Exit code 0 only when every run finished and every number was found. Models and their limits: spice/models/
(lm1875.sub, tl07x.sub, lm317.sub, amp_parts.lib). Nothing in the results has been measured on an amplifier.
"""
import argparse, hashlib, math, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCH = {"smd": "kicad/smd/cambridge_reverb_smd.kicad_sch", "tht": "kicad/cambridge_reverb.kicad_sch"}
RESULTS = os.path.join(HERE, "results", "full_amp.txt")
QUICK = ["dc", "signal", "range"]
ALL = QUICK + ["mrb", "power", "switch", "fault", "model"]

# ---- what the schematic does not say ----
# Series resistance of the large electrolytics, ohm (typical low-impedance types; assumed). Below 100 uF it does not matter here.
ESR = {"C_main": 0.03, "C_out": 0.04, "C_filt1": 0.06, "C_filt2": 0.06}
ESR_OTHER = 0.15
LINK_OHM = {"R_gnd": 0.02, "R_spk_rtn": 0.003}     # "0R": a chip link and a soldered wire link, as in kicad/gen/ground_audit.py
FUSE_OHM = {"T1.6A": 0.07,      # Littelfuse 218: 0.034 ohm cold, at most 0.15 V at 1.6 A
            "MF-R010": 3.5}     # Bourns MF-R: 2.5 to 4.5 ohm as delivered
POT_OHM = {"POT_REV": 100e3}    # its value says "reuse": the pot of the old amplifier, assumed 100 k
COIL = {"L1": (100.0, 30, 600)}  # the 1 H toroid: ohms of its wire; quality factor its core alone would give, and at how many Hz (assumed, as in models/coils.lib)
TUNED = {"MRB_L", "MRB_T"}      # nets inside the resonance of the MRB: 66 nF on the SMD board, 68 nF on the other, so their levels differ on purpose
LAMP = 40                       # ohm: a 60 W / 120 V bulb is 240 ohm hot and about 16 cold; at the 50 mA of an idling amplifier in between (estimate)
# What the model of each part stands for. Another value in the schematic is another part: the tool stops, it does not simulate the old one.
MODEL_OF = dict(NPN="3904", OPAMP8="TL072", OPAMP14="TL074", LM1875="LM1875", LM317="LM317", BRIDGE="KBP410",
                LED="red", ESD="H5VND5B", VTL5C1="VTL5C1", Reverb_Tank_4FB2A1C="4FB2A1C", XFMR="AS-0524")
JFET_OF = {"5457": "2N5457", "J113": "J113"}; DIODE_OF = {"4007": "D4007", "4148": "D4148"}      # part of the value -> model
J113S = {"typ": "J113", "low": "J113_LOW", "high": "J113_HIGH"}                                  # pinch-off 1.4 V; 0.5 and 3 V, the ends of the sheet
OPAMPS = {"old": "cmlo=3 rev=1", "old4": "cmlo=4 rev=1", "new": "cmlo=1.5 rev=0",   # see models/tl07x.sub; unequal: chips of different lots side by side
          "unequal1": {"IC1": "cmlo=3.4 rev=1", "IC2": "cmlo=2.6 rev=1", "IC3": "cmlo=3 rev=1"}, "unequal2": {"IC1": "cmlo=2.6 rev=1", "IC2": "cmlo=3.4 rev=1", "IC3": "cmlo=3 rev=1"}}

class Fail(Exception): pass

# ---- netlist ----
def export(board):
    """The schematic's netlist as text, by kicad-cli."""
    if not shutil.which("kicad-cli"):
        raise Fail("kicad-cli not found: this tool builds its decks from the KiCad schematic. Install KiCad 8 or later "
                   "(it brings kicad-cli), or export the netlist elsewhere and pass it with --netlist")
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", d + "/n.net",
                            os.path.join(ROOT, SCH[board])], capture_output=True, text=True)
        if r.returncode or not os.path.exists(d + "/n.net"):
            raise Fail(f"kicad-cli could not export {SCH[board]}: {(r.stderr or r.stdout).strip()[-300:]}")
        return open(d + "/n.net").read()

def parse(text):
    """{ref: dict(kind = symbol name, value, pins {pin number: net})}"""
    stack = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', text):
        if t == "(": stack.append([])
        elif t == ")": x = stack.pop(); stack[-1].append(x)
        else: stack[-1].append(t[1:-1] if t[0] == '"' else t)
    try: sec = {s[0]: s[1:] for s in stack[0][0] if isinstance(s, list)}; components, nets = sec["components"], sec["nets"]
    except (IndexError, KeyError): raise Fail("this is not a netlist of kicad-cli (sch export netlist --format kicadsexpr)")
    get = lambda x, k: next((y[1] for y in x if isinstance(y, list) and y[0] == k and len(y) > 1), "")
    parts, full = {}, {}
    for c in components:
        lib = next(x for x in c if isinstance(x, list) and x[0] == "libsource")
        parts[get(c, "ref")] = dict(kind=get(lib, "part"), value=get(c, "value"), pins={})
    for n in nets:
        # A net that stays on one page is called /Page/NAME. Two pages with the same NAME are two nets, and must not become one here.
        name = get(n, "name"); short = name.split("/")[-1]
        if full.setdefault(node(short), name) != name: raise Fail(f"{full[node(short)]} and {name} are not connected in the schematic, but would be here: rename one of them")
        for p in (x for x in n if isinstance(x, list) and x[0] == "node"): parts[get(p, "ref")]["pins"][get(p, "pin")] = short
    return parts

def circuit_id(pins, vals):
    """Fingerprint of a circuit: pins {(ref, pin): net}, vals {ref: value}. The gate compares it with the schematic's,
    so results of an older circuit are noticed."""
    s = "\n".join(sorted(f"{r}.{p}={n}" for (r, p), n in pins.items()) + sorted(f"{r}:{v}" for r, v in vals.items()))
    return hashlib.sha256(s.encode()).hexdigest()[:16]

MODELS = ("lm1875.sub", "tl07x.sub", "lm317.sub", "amp_parts.lib", "jfet_2n5457.lib")
def tool_id():
    """Fingerprint of this file and its models, for the same reason."""
    return hashlib.sha256(b"".join(open(p, "rb").read() for p in [os.path.join(HERE, "full_amp.py")] + [os.path.join(HERE, "models", m) for m in MODELS])).hexdigest()[:16]

UNIT = {"": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6, "pF": 1e-12, "nF": 1e-9, "uF": 1e-6, "mH": 1e-3, "H": 1}
def number(ref, s):
    """'4.7k' '2K2' '100nF/100V' '2.2uF/50V' '1H toroid' -> SI value. What it cannot read to the end stops the tool: '22 k' is not 22 ohm."""
    word, _, rest = s.replace("\u00b5", "u").replace("\u03bc", "u").split("/")[0].partition(" ")     # both characters for micro
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([a-zA-Z]*)(\d*)", word); unit = m.group(2) if m else None
    if unit not in UNIT or (rest and not unit) or (unit[-1:] if unit[-1:] in ("F", "H") else "") != {"C": "F", "L": "H"}.get(ref[0], ""):
        raise Fail(f"{ref}: cannot read the value '{s}'")
    return float(m.group(1) + ("." + m.group(3) if m.group(3) else "")) * UNIT[unit]

# ---- netlist -> deck ----
def node(net):
    return "0" if net == "GND" else re.sub(r"[^a-z0-9_]", "", net.lower().replace("+", "p"))

def audio(k):
    """Audio-taper track: 15 % of the resistance at half rotation."""
    return 0.15 * k / 0.5 if k <= 0.5 else 0.15 + 0.85 * (k - 0.5) / 0.5

def deck(parts, analysis, save=(), mains=120.0, freq=60.0, rail=None, hold=False, ripple=0, on=None, vol=1.0, bass=0.5, treb=0.5,
         rev=0.0, depth=0.0, speed=0.5, pedal="", lamp=0, r8=1.7e3, opamp="old", j113="typ", spk="real", jack=None, change=None, remove=(),
         move=None, extra=(), det=None):
    """The ngspice deck of `parts` as a string.
    rail    the operating point is calculated with +33V5 held at this voltage by a source that lets go at t = 0;
            hold=True: it never does (an ideal supply; `ripple` = its AC voltage for .ac). rail=None: everything starts at 0 V.
            The mains detector, C_det, is held with it at `det` (None: 0.64 x the rail, about what it settles at): without, the
            operating point would be that of an amplifier which has just lost the mains.
    on      switching times of the mains, starting with "on" (None: on from t = 0; () = never)
    vol .. speed   pots, 0 .. 1 clockwise;  pedal: letters of the closed contacts, T = tremolo off, R = reverb off, M = MRB on
    lamp    ohms in series with the transformer's primary;  r8: mute threshold of the LM1875 (lm1875.sub);  opamp: key of OPAMPS;  j113: key of J113S
    spk     "real" (a loudspeaker of 8 ohm), "real4" (4 ohm), "none", or the ohms of a resistor;  jack: source card of a generator plugged into the input (None: nothing plugged)
    change  {ref: value}, remove: refs, move {(ref, pin): net}, extra: lines -- faults and what-ifs"""
    change, move = change or {}, move or {}
    lost = [r for r in (*change, *remove) if r not in parts] + [f"{r} pin {q}" for r, q in move if q not in parts.get(r, {}).get("pins", {})]
    if lost: raise Fail(f"not in the schematic: {', '.join(lost)}")      # a misspelt what-if would change nothing and look like a result
    L = ["* whole amplifier, written by spice/full_amp.py from the schematic"]
    L += [f'.include "{HERE}/models/{f}"' for f in MODELS]
    pots = dict(POT_BASS=bass, POT_TREB=treb, POT_VOL=vol, POT_REV=rev, POT_DPT=depth, POT_SPD_A=speed, POT_SPD_B=speed)
    for ref in sorted(parts):
        c = parts[ref]; kind = c["kind"]
        p = {k: node(move.get((ref, k), n)) for k, n in c["pins"].items()}
        if ref in remove or kind in ("TP", "PWR_FLAG", "JACK") or "(opt)" in c["value"] or c["value"] == "chassis bond": continue     # (opt) = not fitted
        known = {"FUSE": FUSE_OHM, "NJFET": JFET_OF, "D": DIODE_OF}.get(kind) or (MODEL_OF.get(kind, ""),)
        if not any(k in c["value"] for k in known):
            raise Fail(f"{ref} is a '{c['value']}', and spice/full_amp.py has a model of {' and '.join(known)} only: add one, or the simulation is not of this circuit")
        v = change.get(ref)
        if kind in ("R", "L", "C", "CP") and v is None: v = LINK_OHM.get(ref, 0.02) if c["value"] == "0R" else number(ref, c["value"])
        if kind == "R": L.append(f"R{ref} {p['1']} {p['2']} {v:.6g}")
        elif kind == "L":
            ohm, q, f0 = COIL[ref]
            L += [f"L{ref} {p['1']} {ref.lower()}_x {v:.6g}", f"R{ref} {ref.lower()}_x {p['2']} {ohm}", f"R{ref}core {p['1']} {p['2']} {q * 2 * math.pi * f0 * v:.6g}"]
        elif kind in ("C", "CP"):
            if v >= 100e-6: L += [f"C{ref} {p['1']} {ref.lower()}_x {v:.6g}", f"R{ref} {ref.lower()}_x {p['2']} {ESR.get(ref, ESR_OTHER)}"]
            else: L.append(f"C{ref} {p['1']} {p['2']} {v:.6g}")
        elif kind == "POT":      # 3 = clockwise end, 2 = wiper, 1 = counter-clockwise end; two pins on one net = used as a rheostat
            r = POT_OHM[ref] if c["value"] == "reuse" else number(ref, c["value"]); k = audio(pots[ref]) if "log" in c["value"] else pots[ref]
            if p["3"] != p["2"]: L.append(f"R{ref}_h {p['3']} {p['2']} {max(r * (1 - k), 0.5):.6g}")
            if p["2"] != p["1"]: L.append(f"R{ref}_l {p['2']} {p['1']} {max(r * k, 0.5):.6g}")
        # Active parts by the pin NUMBERS of their data sheets, not by the names the symbol gives them: a symbol with
        # wrong numbers then is a dead amplifier here, as it would be on the bench.
        elif kind == "NJFET":
            m = next(x for k, x in JFET_OF.items() if k in c["value"]); L.append(f"J{ref} {p['1']} {p['3']} {p['2']} {J113S[j113] if m == 'J113' else m}")
        elif kind == "NPN": L.append(f"X{ref} {p['3']} {p['2']} {p['1']} Q2N3904")
        elif kind in ("OPAMP8", "OPAMP14"):
            o75 = OPAMPS[opamp]; vp, vm, secs = (("8", "4", "321 567") if kind == "OPAMP8" else ("4", "11", "3,2,1 5,6,7 10,9,8 12,13,14"))
            for i, s in enumerate(secs.split()):
                a, b, o = s.split(",") if "," in s else s
                L.append(f"X{ref}{'ABCD'[i]} {p[a]} {p[b]} {p[o]} {p[vp]} {p[vm]} TL07X PARAMS: {o75[ref] if isinstance(o75, dict) else o75}")
        elif kind == "LM1875":   # with ammeters in the output and the supply pin, for its dissipation
            L += [f"X{ref} {p['1']} {p['2']} {p['3']} pin4 pin5 LM1875T PARAMS: r8={r8:g}", f"Vpin4 pin4 {p['4']} 0", f"Vpin5 {p['5']} pin5 0"]
        elif kind == "LM317": L.append(f"X{ref} {p['3']} {p['2']} {p['1']} LM317X")
        elif kind == "BRIDGE":   # + ~ ~ -;  10 Mohm = the voltmeter without which the unused minus pin has no defined voltage
            L += [f"D{ref}1 {p['2']} {p['1']} DKBP", f"D{ref}2 {p['3']} {p['1']} DKBP", f"D{ref}3 {p['4']} {p['2']} DKBP",
                  f"D{ref}4 {p['4']} {p['3']} DKBP", f"R{ref} {p['4']} 0 10meg"]
        elif kind == "FUSE": L += [f"V{ref} {p['1']} {ref.lower()}_x 0", f"R{ref} {ref.lower()}_x {p['2']} {change.get(ref, FUSE_OHM[c['value']])}"]
        elif kind == "D": L.append(f"D{ref} {p['2']} {p['1']} {next(x for k, x in DIODE_OF.items() if k in c['value'])}")
        elif kind == "LED": L.append(f"D{ref} {p['2']} {p['1']} DLEDR")
        elif kind == "ESD": L += [f"D{ref}a {p['1']} {ref.lower()}_x DESD", f"D{ref}b {p['2']} {ref.lower()}_x DESD"]
        elif kind == "VTL5C1": L.append(f"X{ref} {p['1']} {p['2']} {p['3']} {p['4']} VTL5C1_TYP")
        elif kind == "Reverb_Tank_4FB2A1C": L.append(f"X{ref} {p['1']} {p['2']} {p['3']} {p['4']} TANK_4FB2A1C")
        elif kind == "SW_SPST": L.append(f"R{ref} {p['1']} {p['2']} 1e12")     # MID CUT switch open
        elif kind == "Footswitch_DIN6":
            L += [f"R{ref}{k} {p[pin]} 0 {0.5 if k in pedal else 1e12:g}" for k, pin in (("R", "1"), ("T", "2"), ("M", "3"))]
        elif kind == "SPEAKER":
            L.append(f"Vspk {p['1']} spk_x 0")
            L.append(f"X{ref} spk_x {p['2']} SPK_10IN PARAMS: z={0.5 if spk == 'real4' else 1}" if str(spk).startswith("real") else f"R{ref} spk_x {p['2']} {1e9 if spk == 'none' else spk:g}")
        elif kind == "XFMR":     # A CT B
            sw = "DC 1" if on is None else "DC 0" if not on else \
                 "PWL(0 0 " + " ".join(f"{t:g} {i % 2} {t + 1e-5:.8g} {1 - i % 2}" for i, t in enumerate(on)) + ")"
            L += [f"X{ref} {p['1']} {p['2']} {p['3']} mains_on AS0524 PARAMS: vm={mains:g} f={freq:g} lamp={lamp:g}", f"Vmains mains_on 0 {sw}"]
        else: raise Fail(f"{ref}: the symbol '{kind}' has no model in spice/full_amp.py; add one, or the simulation is not of this circuit")
    if jack: L += [f"Vjack jack 0 {jack}", "Rjack jack guitar_in 100"]
    if rail is not None:         # C_main's voltage, held for the operating point
        L += [f"Vhold hold pgnd DC {rail:.6g} AC {ripple:g}", "Bhold hold p33v5 I = v(hold_on)*(v(hold)-v(p33v5))*1000",   # (with a switch element ngspice finds no operating point)
              "Vhold_on hold_on 0 " + ("DC 1" if hold else "PWL(0 1 1u 1 2u 0)")]
        if "C_det" in parts and "C_det" not in remove: L.append(f"Bhold_det pgnd {node(parts['C_det']['pins']['1'])} I = v(hold_on)*({det or 0.64 * rail:.6g} - v({node(parts['C_det']['pins']['1'])}) + v(pgnd))*10")
    L += list(extra)
    L += [".options method=gear reltol=2e-3 abstol=1e-9 vntol=1e-5 chgtol=1e-13 gmin=1e-11 rshunt=1e10 itl1=500 itl4=300",
          ".save " + " ".join(save) if save else ".save all", analysis, ".end"]
    return "\n".join(L) + "\n"

# ---- running ngspice ----
def read_raw(path):
    """[{vector: array}] of the plots in an ngspice binary raw file"""
    b = open(path, "rb").read(); plots, at = [], 0
    while (end := b.find(b"Binary:\n", at)) >= 0:
        head = b[at:end].decode(errors="replace")
        nv, np_ = (int(re.search(k + r": *(\d+)", head).group(1)) for k in ("No. Variables", "No. Points"))
        names = [l.split()[1].lower() for l in head.split("Variables:\n")[1].splitlines()[:nv]]
        cplx = "complex" in re.search(r"Flags: *(.*)", head).group(1); at = end + 8
        a = np.frombuffer(b, dtype=complex if cplx else float, count=nv * np_, offset=at).reshape(np_, nv)
        at += nv * np_ * (16 if cplx else 8)
        plots.append({n: a[:, i] for i, n in enumerate(names)})
    return plots

class Runner:
    """Runs decks in a pool, each in its own directory; a run that ngspice did not finish is an error, not a gap."""
    def __init__(self, jobs, keep=None):
        if not shutil.which("ngspice"): raise Fail("ngspice not found (apt install ngspice)")
        self.version = (re.search(r"ngspice-(\S+)", subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout) or [0, "?"])[1]
        self.pool = ThreadPoolExecutor(jobs); self.keep = keep; self.dir = keep or tempfile.mkdtemp(prefix="full_amp_"); self.count = 0
    def close(self):
        self.pool.shutdown(cancel_futures=True)
        if not self.keep: shutil.rmtree(self.dir, ignore_errors=True)
    def submit(self, name, text, timeout=1500): self.count += 1; return self.pool.submit(self._run, name, text, timeout)
    def _run(self, name, text, timeout):
        d = os.path.join(self.dir, name); os.makedirs(d, exist_ok=True)
        for go in range(4):
            open(d + "/deck.cir", "w").write(text)
            if os.path.exists(d + "/out.raw"): os.remove(d + "/out.raw")
            # -n: a personal .spiceinit (ngbehavior=..., temp=...) must not change the results
            try: r = subprocess.run(["ngspice", "-n", "-b", "-r", "out.raw", "deck.cir"], cwd=d, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired: raise Fail(f"{name}: ngspice still running after {timeout} s, stopped")
            out = r.stdout + r.stderr; open(d + "/log.txt", "w").write(out)
            # "Transient op": ngspice found no operating point and took the end of a pseudo-transient instead, which is not one.
            # "too small": it found no first time step. Both happen now and then at one exact value of the supply, and not 5 mV beside it.
            if not re.search("Transient op|Timestep too small", out) or "\nVhold " not in text: break
            text = re.sub(r"(\nVhold hold pgnd DC )(\S+)", lambda m: f"{m[1]}{float(m[2]) + 0.005:.6g}", text)
        bad = re.search(r"^.*(\berror\b|aborted|unknown subckt|no such vector|too small|singular|Transient op).*$", out, re.I | re.M)
        if r.returncode or bad or not os.path.exists(d + "/out.raw"):
            raise Fail(f"{name}: ngspice stopped (exit {r.returncode}): {bad.group(0).strip() if bad else out.strip()[-300:]}")
        plots = read_raw(d + "/out.raw")
        if "\n.noise " in text: plots = plots[:1]                                      # the density only: ngspice's own total overflows to NaN with a fine grid
        if not self.keep: os.remove(d + "/out.raw")
        if not plots or not all(np.all(np.isfinite(x)) for p in plots for x in p.values()): raise Fail(f"{name}: no data, or not a number in it")
        stop = re.search(r"^\.tran \S+ (\S+)", text, re.M)
        if stop and plots[-1]["time"][-1] < 0.9999 * float(stop.group(1)): raise Fail(f"{name}: the run ended at {plots[-1]['time'][-1]:g} s")
        return plots

# ---- reading the curves ----
def cut(t, y, a, b, n=20001):
    """y on a uniform grid from a to b (ngspice chooses its own time points)"""
    g = np.linspace(a, b, n); return g, np.interp(g, t, y)
def mean(t, y, a, b): return cut(t, y, a, b)[1][:-1].mean()
def rms(t, y, a, b): return math.sqrt((cut(t, y, a, b)[1][:-1] ** 2).mean())
def tone(t, y, f, a, b):
    """(amplitude of the fundamental, total harmonic distortion as a fraction of it); a .. b = whole cycles of f"""
    g, v = cut(t, y, a, b, 2 ** 16 + 1); s = np.abs(np.fft.rfft(v[:-1])) * 2 / 2 ** 16; k = round(f * (b - a))
    return s[k], math.sqrt((s[2 * k:21 * k:k] ** 2).sum()) / s[k]
def cross(x, y, level):
    """x at which y first passes `level`, by straight lines between the points; NaN if it never does"""
    for i in range(len(y) - 1):
        if (y[i] - level) * (y[i + 1] - level) <= 0 and y[i] != y[i + 1]: return x[i] + (level - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i])
    return math.nan

class Out:
    """Collects the result lines in the order they are put; a value that is not a number stops the tool."""
    def __init__(self): self.lines = []
    def note(self, text): self.lines.append("# " + text)
    def put(self, name, x, unit="", nd=2):
        if isinstance(x, str): s = x
        else:
            if not math.isfinite(x): raise Fail(f"{name}: no value")
            s = f"{x:.{nd}f}"; s = s.lstrip("-") if float(s) == 0 else s
        self.lines.append(f"{name} = {s} {unit}".rstrip())

def names(parts):
    """nets and test points of a board: (sorted nets, {test point label: net})"""
    nets = sorted({n for c in parts.values() for n in c["pins"].values()} - {"GND"})
    return nets, {c["value"]: c["pins"]["1"] for r, c in sorted(parts.items()) if c["kind"] == "TP"}

# ---- the runs: each function submits its decks at once and yields; what follows the yield reads them and puts the lines ----
MAINS = (108, 120, 132)
def rail_guess(mains): return 33.1 + 0.29 * (mains - 120)     # only a starting value, for the operating point before the mains comes in

def run_dc(run, B, out):
    """Operating point. The mains run gives the rail with its ripple; the operating point at that rail gives every other net as it
    is after minutes, whatever the capacitors behind it (C_dpt behind the DEPTH pot needs most of a minute)."""
    P = B["smd"]; nets, _ = names(P); idle = dict(vol=0.5, rev=0.5, depth=0.0); RIPPLING = ("VRAW", "AC_PK", "AC_OK")
    probe = ["v(vraw)", "v(p33v5)", "v(p17v)", "v(vreg_in)", "v(ac1)", "v(br_neg)", "i(vf1)", "i(vf2)", "i(vpin4)", "i(vpin5)", "v(pa_out)", "v(pgnd)", "v(ac_pk)", "v(ac_ok)", "v(pa_bref)", "v(pa_bias)"]
    def supply(name, parts, mains, **k): return run.submit(name, deck(parts, ".tran 1m 0.6 0 0.1m", probe, mains=mains, rail=rail_guess(mains), **idle, **k))
    tr = {m: supply(f"dc_{m}", P, m) for m in MAINS}
    bare = [r for r in P if P[r]["kind"] in ("OPAMP8", "OPAMP14", "LM1875")]      # first power-up: the ICs still out of the board
    first = {"ics_out": supply("dc_bare", P, 120, remove=bare), "ics_out_132V": supply("dc_bare132", P, 132, remove=bare),
             "ics_out_lamp": supply("dc_bare_lamp", P, 120, remove=bare, lamp=LAMP), "lamp": supply("dc_lamp", P, 120, lamp=LAMP)}
    yield
    a, b = 0.35, 0.6                                            # 15 cycles of 60 Hz, after the reservoir has settled
    sup, op = {}, {}
    for m, f in tr.items():
        d = f.result()[-1]; t = d["time"]; d = {k: d[k] for k in probe}
        sup[m] = d | {"t": t, "rail": mean(t, d["v(p33v5)"], a, b)}
        op[m] = run.submit(f"op_{m}", deck(P, ".op", mains=m, rail=sup[m]["rail"], hold=True, det=mean(t, d["v(ac_ok)"], a, b), **idle))
    op["tht"] = run.submit("op_tht", deck(B["tht"], ".op", mains=120, rail=sup[120]["rail"], hold=True, det=mean(sup[120]["t"], sup[120]["v(ac_ok)"], a, b), **idle))
    yield
    out.note("dc: voltage to GND, no signal, nothing plugged in, loudspeaker connected, pots at half, DEPTH at 0, settled.")
    out.note("VRAW, +33V5, AC_PK and AC_OK are means of a rippling voltage; AC1 and AC2 carry AC (see idle.*) and BR_NEG, the unused pin of BR1, swings to its peak below GND.")
    V = {m: f.result()[-1] for m, f in op.items()}
    for m in MAINS:
        for n in nets:
            if n in ("AC1", "AC2", "BR_NEG"): continue
            out.put(f"dc.{m}V.{n}", mean(sup[m]["t"], sup[m][f"v({node(n)})"], a, b) if n in RIPPLING else V[m][f"v({node(n)})"][0], "V")
    for m in MAINS:
        d = sup[m]; t = d["t"]; k = f"idle.{m}V."; r = cut(t, d["v(p33v5)"], a, b)[1]
        i5 = mean(t, d["i(vpin5)"], a, b); i2 = mean(t, d["i(vf2)"], a, b); vi, vo = mean(t, d["v(vreg_in)"], a, b), mean(t, d["v(p17v)"], a, b)
        out.put(k + "AC1_rms", rms(t, d["v(ac1)"], a, b), "V", 1)
        out.put(k + "BR_NEG_peak", cut(t, d["v(br_neg)"], a, b)[1].min(), "V", 1)
        out.put(k + "ripple_+33V5", np.ptp(r), "V pp"); out.put(k + "ripple_+33V5_rms", r.std(), "V rms", 3)
        out.put(k + "AC_OK_lowest", cut(t, d["v(ac_ok)"], a, b)[1].min(), "V", 1); out.put(k + "AC_OK_above_PA_BREF", (d["v(ac_ok)"] - d["v(pa_bref)"])[t > a].min(), "V", 1)
        out.put(k + "F1_rms", rms(t, d["i(vf1)"], a, b), "A"); out.put(k + "F2", i2 * 1e3, "mA", 1)
        out.put(k + "LM1875_current", i5 * 1e3, "mA", 1); out.put(k + "LM1875_power", mean(t, (d["v(p33v5)"] - d["v(pgnd)"]) * d["i(vpin5)"], a, b), "W")
        out.put(k + "LM317_power", i2 * (vi - vo), "W"); out.put(k + "R_27V_power", i2 ** 2 * number("R_27V", P["R_27V"]["value"]), "W", 3)
    out.note(f"first power-up: the rails with IC1, IC2, IC3 and IC_PA not fitted (ics_out), and with a lamp in the mains lead ({LAMP} ohm, a 60 W / 120 V bulb that hardly glows)")
    for k, f in first.items():
        d = f.result()[-1]
        for n in ("+33V5", "VREG_IN", "+17V", "AC_OK", "PA_BIAS") + (("PA_OUT",) if k == "lamp" else ()): out.put(f"dc.{k}.{n}", mean(d["time"], d[f"v({node(n)})"], a, b), "V")
    # the THT board's schematic: the same circuit, so the same voltages
    com = [n for n in names(B["tht"])[0] if n in nets and f"v({node(n)})" in V["tht"]]
    out.put("boards.dc_largest_difference", max(abs(V["tht"][f"v({node(n)})"][0] - V[120][f"v({node(n)})"][0]) for n in com) * 1e3, "mV", 1)
    out.put("boards.nets_compared", str(len(com)))
    run.rail = {m: sup[m]["rail"] for m in MAINS}; run.ripple = cut(sup[120]["t"], sup[120]["v(p33v5)"], a, b)[1].std()

PICKUP = ("Vpick pick 0 DC 0 AC 1", "Xpick pick guitar_in 0 GUITAR")     # what a guitar is to the noise of the input
def noise(d):
    """V rms of a .noise run, 20 Hz to 20 kHz. Own sum: with so fine a grid (the tank's coil resonates) ngspice's total is NaN."""
    f, y2 = d["frequency"].real, np.abs(d["onoise_spectrum"]) ** 2; return math.sqrt(((y2[1:] + y2[:-1]) / 2 * np.diff(f)).sum())

RESPONSE = (40, 80, 160, 400, 1000, 2500, 5000, 7500, 10000)
SUPPLY_NETS = {"GND", "PGND", "VRAW", "+33V5", "VREG_IN", "+17V", "VBIAS_3", "VBIAS_R", "VBIAS_T"}
def run_signal(run, B, out):
    """Small-signal analysis around the operating point: exact for the 10 mV of the bring-up, which no stage clips.
    With it, what the loudspeaker does without a signal: noise with a pickup plugged in, hum from the ripple of the rail."""
    P = B["smd"]; k = dict(rail=rail_guess(120), hold=True, vol=1.0, rev=0.0, pedal="T"); ac = ".ac dec 60 10 100k"
    F = {b: run.submit(f"ac_{b}", deck(B[b], ac, jack="DC 0 AC 1", **k)) for b in ("smd", "tht")}
    F["on"] = run.submit("ac_on", deck(P, ac, jack="DC 0 AC 1", **(k | dict(pedal="")))); F["hum"] = run.submit("ac_hum", deck(P, ac, ripple=1, **k))
    N = {n: run.submit("noise_" + n, deck(P, ".noise v(spk_p) Vpick dec 200 20 20k", extra=PICKUP, **(k | x)))
         for n, x in (("VOLUME_full", {}), ("VOLUME_full_REVERB_full", dict(rev=1.0)), ("VOLUME_0", dict(vol=0.0)))}
    yield
    D = {b: f.result()[-1] for b, f in F.items()}; f = D["smd"]["frequency"].real; nets, tp = names(P)
    at = lambda b, n, hz: np.interp(math.log(hz), np.log(f), np.abs(D[b][f"v({node(n)})"])); db = lambda x: 20 * math.log10(x)
    out.note("signal: 10 mV peak at the input jack, 1 kHz, VOLUME full, BASS and TREBLE at half, REVERB 0, tremolo off at the pedal. Peak values.")
    out.note("tp.<name> = the net a test point (name on the board) sits on; sig.<net> = level there")
    for name, n in tp.items(): out.put(f"tp.{name}", n)
    for n in sorted(set(tp.values()) - SUPPLY_NETS): out.put(f"sig.{n}", at("smd", n, 1000) * 10, "mV pk", 1)
    g = at("smd", "SPK_P", 1000); out.put("sig.gain_jack_to_loudspeaker", g, "times", 1); out.put("sig.gain_jack_to_PREAMP_OUT", at("smd", "PREAMP_OUT", 1000), "times", 2)
    out.put("sig.gain_PREAMP_OUT_to_PA_IN", at("smd", "PA_IN", 1000) / at("smd", "PREAMP_OUT", 1000), "times", 2); out.put("sig.gain_PA_IN_to_loudspeaker", g / at("smd", "PA_IN", 1000), "times", 1)
    for hz in RESPONSE: out.put(f"sig.response_{hz}Hz", db(at("smd", "SPK_P", hz) / g), "dB", 1)
    out.put("sig.tremolo_on_DEPTH_0", db(at("on", "SPK_P", 1000) / g), "dB", 1)
    com = [n for n in names(B["tht"])[0] if n in nets and n not in TUNED and at("smd", n, 1000) > 1e-3]
    out.put("boards.signal_largest_difference", max(abs(db(at("tht", n, hz) / at("smd", n, hz))) for n in com for hz in RESPONSE), "dB", 3)
    out.note("noise at the loudspeaker, 20 Hz to 20 kHz, a pickup plugged in; hum from the ripple at idle (idle.120V.ripple_+33V5_rms), LM1875 rejection as modelled")
    for n, x in N.items(): out.put(f"noise.{n}", noise(x.result()[0]) * 1e3, "mV rms")
    out.put("hum.rail_to_loudspeaker_120Hz", db(at("hum", "SPK_P", 120)), "dB", 1); out.put("hum.idle", at("hum", "SPK_P", 120) * run.ripple * 1e3, "mV rms", 3)

def run_range(run, B, out):
    """A loud guitar against the op-amps' input range. Constant supply; the lowest and highest voltage of either input
    from the first cycle on, because the first cycles of a note push the coupling capacitors furthest."""
    P = B["smd"]; sec = {}
    for r in sorted(P):
        if P[r]["kind"] in ("OPAMP8", "OPAMP14"):
            for x, (i, j) in zip("ABCD", (("3", "2"), ("5", "6"), ("10", "9"), ("12", "13"))):
                if i in P[r]["pins"] and j in P[r]["pins"]: sec[f"{r}-{x}"] = [f"v({node(P[r]['pins'][q])})" for q in (i, j)]
    probe = sorted({v for s in sec.values() for v in s} | {"v(spk_p)", "v(p17v)"}); k = dict(rail=rail_guess(120), hold=True, vol=1.0, rev=1.0, pedal="T")
    F = {}
    for vin in (0.1, 0.3, 1.0):
        for name, x in (("noon", 0.5), ("max", 1.0)):
            for hz in (100, 1000):
                F[f"{vin}V_{name}_{hz}Hz"] = run.submit(f"range_{vin}_{name}_{hz}", deck(P, f".tran 1m 0.1 0 {0.02 / hz:g}", probe, jack=f"SIN(0 {vin} {hz})", bass=x, treb=x, **k))
            F[f"{vin}V_{name}_620Hz_MRB"] = run.submit(f"range_{vin}_{name}_mrb", deck(P, ".tran 1m 0.1 0 30u", probe, jack=f"SIN(0 {vin} 620)", bass=x, treb=x, **(k | dict(pedal="TM"))))
    # the tremolo oscillator, started by a push at its timing capacitor
    F["lfo"] = run.submit("range_lfo", deck(P, ".tran 1m 6 0 1m", probe + ["v(lfo_out)"], extra=("Ikick 0 lfo_p PULSE(0 1m 10m 1u 1u 1m)",), **(k | dict(speed=0.5))))
    yield
    out.note("range: lowest and highest voltage at the inputs of each op-amp. TL07x, old die: guaranteed from 4 V above GND to 4 V below +17V (13 V),")
    out.note("typically from 3 V; below that the output jumps to the wrong end. Guitar 0.1 / 0.3 / 1.0 V peak at the jack, VOLUME and REVERB full,")
    out.note("BASS and TREBLE at half (noon) or full (max), 100 Hz and 1 kHz, and 620 Hz with the MRB button pressed; the lines per op-amp are the worst of all cases.")
    D = {n: f.result()[-1] for n, f in F.items()}; ext = lambda d, s: (min(d[v].min() for v in sec[s]), max(d[v].max() for v in sec[s]))
    for n, d in D.items():
        if n != "lfo": out.put(f"range.{n}.lowest", min(ext(d, s)[0] for s in sec), "V")
    for s in sec:
        e = [ext(d, s) for d in D.values()]; out.put(f"range.{s}.min", min(x[0] for x in e), "V"); out.put(f"range.{s}.max", max(x[1] for x in e), "V")
    e = [ext(d, s) for d in D.values() for s in sec]; out.put("range.lowest", min(x[0] for x in e), "V"); out.put("range.highest", max(x[1] for x in e), "V")
    t, y = D["lfo"]["time"], D["lfo"]["v(lfo_out)"]; g, v = cut(t, y, 4, 6); up = np.nonzero((v[:-1] < v.mean()) & (v[1:] >= v.mean()))[0]
    if len(up) < 2 or np.ptp(v) < 0.1: raise Fail(f"range: LFO_OUT swings by {np.ptp(v):.2f} V and passes its mean {len(up)} times upwards in 2 s: the tremolo oscillator is dead or far too slow")
    out.put("lfo.LFO_OUT.min", v.min(), "V", 1); out.put("lfo.LFO_OUT.max", v.max(), "V", 1); out.put("lfo.frequency_SPEED_half", (len(up) - 1) / (g[up[-1]] - g[up[0]]), "Hz", 1)

def run_mrb(run, B, out):
    """The MRB button of the pedal (errata #67). Pressed against open, from the input jack to the loudspeaker; the hiss while it is pressed; and what the
    loudspeaker does without a signal when it is pressed and let go. The contact bounces: 0.5 ms closed, 1 ms open, then closed."""
    P = B["smd"]; k = dict(rail=rail_guess(120), hold=True, vol=1.0, rev=0.0); F = {}
    for b in SCH:
        for n, p in (("open", "T"), ("pressed", "TM")): F[b, n] = run.submit(f"mrb_{b}_{n}", deck(B[b], ".ac dec 400 20 20k", ["v(spk_p)"], jack="DC 0 AC 1", pedal=p, **k))
    hiss = run.submit("mrb_noise", deck(P, ".noise v(spk_p) Vpick dec 200 20 20k", extra=PICKUP, pedal="TM", **k)); rest = run.submit("mrb_op", deck(P, ".op", pedal="M", **k))
    button = "Bbutton fs_mrb 0 I = v(fs_mrb)*(((time > 0.3 && time < 0.3005) || (time > 0.3015 && time < 0.6)) ? 2 : 1e-9)"
    click = {j: run.submit(f"mrb_click_{j}", deck(P, ".tran 1m 0.9 0 50u", ["v(spk_p)", "v(spk_n)"], j113=j, extra=(button,), **k)) for j in J113S}
    yield
    out.note("mrb: the level at the loudspeaker with the pedal's MRB button pressed against the level with the pedal open; VOLUME full, BASS and TREBLE at half")
    for b in SCH:
        o, p = (F[b, n].result()[-1] for n in ("open", "pressed")); f = o["frequency"].real; y = 20 * np.log10(np.abs(p["v(spk_p)"] / o["v(spk_p)"]))
        out.put(f"mrb.{b}.boost", y.max(), "dB", 1); out.put(f"mrb.{b}.boost_at", f[y.argmax()], "Hz", 0)
        for hz in (100, 200, 400, 1000, 2000, 5000): out.put(f"mrb.{b}.boost_{hz}Hz", np.interp(math.log(hz), np.log(f), y), "dB", 1)
        out.put(f"mrb.{b}.lowest", y.min(), "dB", 1)
    out.note("noise as in noise.VOLUME_full, with the button pressed; voltages with the button pressed")
    out.put("noise.VOLUME_full_MRB", noise(hiss.result()[0]) * 1e3, "mV rms")
    for n in ("MRB_CTL", "MRB_G", "PA_IN"): out.put(f"mrb.pressed.{n}", rest.result()[-1][f"v({node(n)})"][0], "V")
    out.note("click: the highest voltage at the loudspeaker (mean over 1 ms) when the button is pressed and let go, no signal; J113 typical, and with a pinch-off of 0.5 and 3 V")
    for j, c in click.items():
        d = c.result()[-1]; out.put(f"mrb.click.{j}.press", thump(d, 0.3, 0.5, 1e-3) * 1e3, "mV", 1); out.put(f"mrb.click.{j}.release", thump(d, 0.6, 0.9, 1e-3) * 1e3, "mV", 1)

LOADED = {8: {108: 27.0, 120: 30.0, 132: 33.2}, 4: {108: 25.2, 120: 28.1, 132: 31.0}}      # V, about: the rail at full power, where the "sustained" runs start
FULL = 7.0      # V peak
def run_power(run, B, out):
    """A 1 kHz sine into 8 ohm resistive, straight into PA_IN (the output buffer unhooked), louder in steps up to 1 % distortion.
    first_20ms   out of idle: the reservoir is still full
    after_0.3s   the rail has sagged to what the transformer sustains, but C_bref still holds half of the idle rail, so the upper
                 half-wave clips first
    sustained    after some seconds, when the bias has followed the rail
    And the sustained figures again for 4 ohm, the original amplifier's loudspeaker."""
    P = B["smd"]; probe = ["v(spk_p)", "v(spk_n)", "v(pa_out)", "v(p33v5)", "v(pgnd)", "i(vf1)", "i(vpin4)", "i(vpin5)"]
    buf = {("IC2", "6"): "buf_idle", ("IC2", "7"): "buf_idle"}; F = {}
    def go(kind, m, v, stop, rail, spk=8.0):
        F.setdefault((kind, m), {})[v] = run.submit(f"power_{kind}_{m}_{v:.3f}", deck(P, f".tran 1m {stop} 0 20u", probe, mains=m, rail=rail, spk=spk, move=buf,
                                                                                    extra=(f"Vdrive pa_in 0 SIN(8.51 {v:.4f} 1k 2m)",)))
    for m in MAINS:                                                                  # V peak at PA_IN; FULL = all the buffer can give, with the MRB pressed
        k = (m / 120) ** 1.05; r8, r4 = LOADED[8][m], LOADED[4][m]
        for a in (0.57, 0.60, 0.63, 0.66, 0.69, 0.73): go("start", m, a * k, 0.022, run.rail[m])
        for a in (0.37, 0.42, 0.47, 0.52, 0.56, 0.59, 0.62, 0.65, 0.68): go("loaded", m, a * k, 0.1, r8)      # the lower ones for the heat in the LM1875
        for a in (0.34, 0.38, 0.43, 0.48): go("speaker", m, a * k, 0.1, r8, "real")      # a loudspeaker has less than 8 ohm here: more heat, more current
        for a in (0.33, 0.38, 0.43, 0.47, 0.50, 0.53, 0.56): go("loaded4", m, a * k, 0.1, r4, 4.0)
        for a in (0.28, 0.33, 0.38): go("speaker4", m, a * k, 0.1, r4, "real4")
        for kind, rail, spk in (("over", r8, 8.0), ("speaker_over", r8, "real"), ("over4", r4 - 1.2, 4.0), ("speaker4_over", r4 - 1.2, "real4")): go(kind, m, FULL, 0.1, rail, spk)
    # a very loud note of 0.3 s, then one 35 dB quieter, 4 ohm loudspeaker: as built, with the mute that lets go last (J113 of 3 V, transistor at 0 C), and without any
    for m in (108, 120):
        for n, k in (("built", {}), ("late", dict(j113="high", change={"R_unmute": 8.5e3})), ("none", dict(remove=("Q_mute",)))):
            F["burst", m, n] = run.submit(f"power_burst_{m}_{n}", deck(P, ".tran 1m 0.6 0 25u", ["v(spk_p)", "v(spk_n)"], mains=m, rail=LOADED[4][m] - 1.2, spk="real4", move=buf,
                                                                      extra=(f"Bdrive pa_in 0 V = 8.51 + (time < 0.3 ? {FULL:g} : 0.12)*sin({2 * math.pi * 1000:.6g}*time)*(time > 2m ? 1 : 0)",), **k))
    for a in (0.50, 0.53, 0.56, 0.59, 0.62): go("sagged", 120, a, 0.3, run.rail[120])
    yield
    def read(kind, m, a, b):
        """{input level: figures between a and b}"""
        r = {}; ohm = 4 if "4" in kind else 8
        for v, f in F[kind, m].items():
            d = f.result()[-1]; t = d["time"]; amp, dist = tone(t, d["v(spk_p)"] - d["v(spk_n)"], 1000, a, b); rail = cut(t, d["v(p33v5)"], a, b)[1]
            r[v] = dict(level=v, dist=dist, power=amp ** 2 / 2 / ohm, rail=rail.mean(), low=rail.min(), ripple=rail.std(), irms=rms(t, d["i(vf1)"], a, b), imean=mean(t, d["i(vf1)"], a, b),
                        peak=np.abs(cut(t, d["i(vpin4)"], a, b)[1]).max(), heat=mean(t, (d["v(p33v5)"] - d["v(pgnd)"]) * d["i(vpin5)"] - (d["v(pa_out)"] - d["v(pgnd)"]) * d["i(vpin4)"], a, b))
        return r
    def limit(r):
        """the figures at 1 % distortion, between two levels"""
        s = [r[v] for v in sorted(r)]; x = cross([q["level"] for q in s], [q["dist"] for q in s], 0.01)
        if math.isnan(x): raise Fail(f"power: distortion from {s[0]['dist']:.1%} to {s[-1]['dist']:.1%} between {s[0]['level']:.2f} and {s[-1]['level']:.2f} V at PA_IN, never 1 %: the gain or the supply is not what it was")
        return {k: np.interp(x, [q["level"] for q in s], [q[k] for q in s]) for k in s[0]}
    out.note("power: 1 kHz into 8 ohm, 1 % distortion, transformer AS-0524. In the first 20 ms out of idle; after 0.3 s, when the rail has sagged but")
    out.note(f"the bias of the LM1875 has not followed yet; sustained. Overdriven = {FULL:g} V peak at PA_IN, nearly a square wave. PA_IN, rail_*, F1_*: sustained.")
    out.note("LM1875_dissipation_worst = at the sine level at which the chip gets hottest, which is not full power. ..._loudspeaker = the same with the")
    out.note("model of a 10 inch loudspeaker in place of the resistor: 6.8 ohm at 1 kHz, so more heat and more current. power4.* = into 4 ohm, the")
    out.note("loudspeaker of the original amplifier. LM1875_peak_current: the chip limits at 4 A typical, 3 A at least (data sheet).")
    for m in MAINS:
        for four in ("", "4"):
            k = f"power{four}.{m}V."; r = read("loaded" + four, m, 0.05, 0.1); q = limit(r); o = read("over" + four, m, 0.05, 0.1)[FULL]
            if not four:
                out.put(k + "first_20ms", limit(read("start", m, 0.002, 0.022))["power"], "W", 1)
                if m == 120: out.put(k + "after_0.3s", limit(read("sagged", m, 0.25, 0.3))["power"], "W", 1)
            out.put(k + "sustained", q["power"], "W", 1); out.put(k + "overdriven", o["power"], "W", 1); out.put(k + "PA_IN", q["level"], "V pk")
            out.put(k + "rail_mean", q["rail"], "V", 1); out.put(k + "rail_lowest", q["low"], "V", 1); out.put(k + "rail_ripple", q["ripple"], "V rms")
            out.put(k + "F1_rms", q["irms"], "A"); out.put(k + "F1_mean", q["imean"], "A"); out.put(k + "F1_rms_overdriven", o["irms"], "A"); out.put(k + "F1_mean_overdriven", o["imean"], "A")
            w = max(r.values(), key=lambda x: x["heat"]); z = read(f"speaker{four}_over", m, 0.05, 0.1)[FULL]
            out.put(k + "LM1875_dissipation_sustained", q["heat"], "W", 1); out.put(k + "LM1875_dissipation_worst", w["heat"], "W", 1); out.put(k + "LM1875_dissipation_worst_at", w["power"], "W out", 1)
            out.put(k + "LM1875_dissipation_worst_loudspeaker", max(x["heat"] for x in read("speaker" + four, m, 0.05, 0.1).values()), "W", 1)
            out.put(k + "F1_rms_overdriven_loudspeaker", z["irms"], "A"); out.put(k + "LM1875_peak_current", max(o["peak"], z["peak"]), "A")
    out.note("loud_note: 0.3 s of the overdriven note into the 4 ohm loudspeaker; the same with the mute that lets go last (J113 of 3 V, Q_unmute at 0 C) and without a mute;")
    out.note("quiet_note_back_after: until a note 35 dB quieter, right behind it, has its level (errata #66).")
    for m in (108, 120):
        for n, w in (("built", ""), ("late", "_mute_late"), ("none", "_without_mute")):
            d = F["burst", m, n].result()[-1]; t = d["time"]; v = d["v(spk_p)"] - d["v(spk_n)"]; amp = lambda a, b: tone(t, v, 1000, a, b)[0]
            out.put(f"power4.{m}V.loud_note{w}", amp(0.2, 0.3) ** 2 / 8, "W", 1)
            if n != "none":
                end = amp(0.5, 0.6); late = [a for a in np.arange(0.302, 0.55, 0.002) if abs(amp(a, a + 0.005) / end - 1) > 0.2]; out.put(f"power4.{m}V.quiet_note_back_after{w}", 1e3 * ((late[-1] if late else 0.3) + 0.002 - 0.3), "ms", 0)

def thump(d, a, b, w):
    """The loudspeaker between the times a and b: its highest mean over w seconds, with the sign. 1 ms leaves out spikes of a few microseconds, which
    the simulation has where the LM1875 comes out of saturation and which move no cone; one period of a note leaves out the note."""
    b = min(b, d["time"][-1]); n = int((b - a) / 50e-6); g, v = cut(d["time"], d["v(spk_p)"] - d["v(spk_n)"], a, b, n + 1); k = max(1, round(w / 50e-6))
    c = np.concatenate([[0], np.cumsum(v)]); s = (c[k:] - c[:-k]) / k; return s[np.argmax(np.abs(s))]

NOTE = 220      # Hz
def run_switch(run, B, out):
    """The loudspeaker when the mains comes on, goes and comes back, with and without a loud note played through it. After a power cut
    the capacitors hold voltages that never occur together otherwise; what comes of it without the mute shows in the runs `without`:
    the LM1875 wakes while the preamplifier's voltages are still on their way, and C_out charges through the loudspeaker (errata #66).
    Real loudspeaker, VOLUME full, no pedal. The note stops when the mains comes back (it dies away like a string's)."""
    P = B["smd"]; F = {}; off = 0.25; sides = {r: tuple(node(P[r]["pins"][p]) for p in "12") for r in ("C_gain", "C_foot", "C_bref", "C_det", "C_out")}
    probe = sorted({f"v({n})" for q in sides.values() for n in q} | {"v(spk_p)", "v(spk_n)"} - {"v(0)"})
    def go(name, gap=0, loud=False, mains=120, extra=(), **k):
        on, stop = ((1e-3, off, off + gap), off + gap + 1.9) if gap else ((1e-3,), 2.6); back = off + gap
        if loud: extra = (*extra, f"Bnote jack 0 V = 0.12*sin({2 * math.pi * NOTE:.6g}*time)*(time < {back:g} ? 1 : exp(-(time - {back:g})/0.05))", "Rjack jack guitar_in 100")
        F[name] = gap, loud, run.submit("switch_" + name, deck(P, f".tran 1m {stop:g} 0 0.2m", probe, mains=mains, rail=run.rail[mains] if gap else None, on=on, extra=extra, **k))
    for gap in (0.05, 0.1, 0.3, 0.7, 1.2, 1.6, 2, 2.8, 3.4, 4.5, 6, 30): go(f"cut{gap}s.120V", gap)
    for gap in (0.05, 0.1, 0.15, 0.3, 0.6, 1.5, 3): go(f"note{gap}s.120V", gap, True)
    farad = lambda r, k: {r: number(r, P[r]["value"]) * k}
    low, high = {"R_unmute": 12.9e3}, {"R_unmute": 8.5e3}      # Q_unmute takes the current of R_mute from 0.39 V at its base on (60 C), or from 0.58 V (0 C), not from 0.50 V: the same in ohms
    corners = {"120V": {}, "108V": dict(mains=108), "132V": dict(mains=132), "120V.J113_0.5V": dict(j113="low"), "120V.J113_3V": dict(j113="high"),
               "120V.Q_unmute_60C": dict(change=low), "120V.Q_unmute_0C": dict(change=high),
               "120V.mute_early": dict(j113="low", change=low), "108V.mute_late": dict(mains=108, j113="high", change=high),      # the mute opens earliest, latest
               "120V.opamps_from_4V": dict(opamp="old4"), "120V.opamps_new_die": dict(opamp="new"), "120V.unmute_early": dict(r8=850), "120V.unmute_medium": dict(r8=1200),
               "120V.4ohm": dict(spk="real4"), "120V.MRB": dict(pedal="M"), "120V.C_foot_high": dict(change=farad("C_bref", .8) | farad("C_det", .8) | farad("C_foot", 1.2)),
               "120V.C_foot_low": dict(change=farad("C_bref", 1.2) | farad("C_det", 1.2) | farad("C_foot", .8))}
    # And what comes together at the worst: the mute opens at its earliest, the LM1875 wakes at its earliest, the op-amps one after the other
    early = dict(j113="low", r8=850); late = dict(j113="high", change=high, r8=1200)
    for m in (108, 132):
        for t, o in (("", "old"), (".opamps_unequal", "unequal1"), (".opamps_unequal2", "unequal2")): corners[f"{m}V.all_early{t}"] = dict(mains=m, change=low, opamp=o, **early)
        corners[f"{m}V.all_late"] = dict(mains=m, **late)
    for c, k in corners.items():
        go(f"cold.{c}", 0, **k); go(f"cut2.4s.{c}", 2.4, **k); go(f"note0.2s.{c}", 0.2, True, **k)
    foot = {("C_gain", next(q for q, n in P["C_gain"]["pins"].items() if n == "PA_FOOT")): "GND"}
    for n, k in {"mute": dict(remove=("Q_mute",)), "detector": dict(remove=("D_ref",)), "foot": dict(move=foot), "all_three": dict(remove=("Q_mute", "D_ref"), move=foot)}.items():
        go(f"without_{n}.cold", 0, **k); go(f"without_{n}.cut3s", 3, **k)
    for t, g in (("cold", 0), ("cut2.4s", 2.4)): go(f"without_delay.{t}", g, mains=132, change={"R_unmute": 330e3}, **early)      # a mute that lets go as soon as there is any bias
    for n, k in {"earliest": dict(mains=132, j113="low", change=low), "typical": {}, "latest": dict(mains=108, j113="high", change=high)}.items():
        F["plays_" + n] = 0, False, run.submit("switch_plays_" + n, deck(P, ".tran 1m 4 0 0.2m", ["v(spk_p)", "v(spk_n)"], on=(1e-3,), extra=(f"Bnote jack 0 V = 0.02*sin({2 * math.pi * NOTE:.6g}*time)", "Rjack jack guitar_in 100"), **k))
    F["open"] = 0, False, run.submit("switch_no_speaker", deck(P, ".tran 1m 12 0 1m", ["v(spk_p)"], on=(1e-3,), spk="none"))
    yield
    out.note("switch: the highest voltage at the loudspeaker (mean over 1 ms) when the mains comes on: cold, and after a cut of 0.05 to 30 s; with a loud note at the")
    out.note("input until then (note..., mean over one period of it); <...>.off = when it goes. Variants: the ends of what the data sheets allow. without_<part>: the")
    out.note("same amplifier without the mute, with a mute that lets go at once (without_delay), without the mains detector, with the foot of the feedback on ground, and without all three.")
    out.note("lowest_across: the electrolytic capacitors in all these runs with every part in place (+ against -; a volt or so of reverse is what they stand).")
    worst, who, low, usual = {}, {}, {}, {}
    for name, (gap, loud, f) in F.items():
        if name == "open" or name.startswith("plays_"): continue
        d = f.result()[-1]; w = 1 / NOTE if loud else 1e-3; p = thump(d, off + gap if gap else 1e-3, 99, w); out.put(f"switch.{name}.peak", p, "V")
        q = thump(d, off, off + gap, w) if gap else 0
        if gap and (name.count(".") - (int(gap) != gap)) == 1 and "120V" in name: out.put(f"switch.{name}.off", q, "V")
        g = "without" if "without" in name else "note" if loud else "cut" if gap else "cold"
        if g == "without": continue
        for k, x in ((g, p), ("off", q)):
            if abs(x) > worst.get(k, 0): worst[k], who[k] = abs(x), name
            if name.endswith(".120V"): usual[k] = max(abs(x), usual.get(k, 0))
        for r, (x, y) in sides.items(): low[r] = min(low.get(r, 99), (d[f"v({x})"] - (d[f"v({y})"] if y != "0" else 0)).min())
    out.note("typical: the largest of all these at 120 V mains, into 8 ohm, with parts from the middle of their data sheets; worst: the largest of all variants")
    for g, p in usual.items(): out.put(f"switch.typical.{g}", p, "V")
    out.note("the worst of them: " + ", ".join(f"{g} = {n}" for g, n in who.items()))
    for g, p in worst.items(): out.put(f"switch.worst.{g}", p, "V", 1)
    for r, x in low.items(): out.put(f"switch.lowest_across.{r}", x, "V")
    out.note("plays_after: the mute is open and a note comes through, this long after the mains was switched on; earliest and latest: the ends of the mute's data sheets at 132 and 108 V")
    for n in ("earliest", "typical", "latest"):
        d = F["plays_" + n][2].result()[-1]; h = np.ptp(cut(d["time"], d["v(spk_p)"] - d["v(spk_n)"], 0, 4, 40001)[1][:40000].reshape(-1, 50), axis=1)      # its height, every 5 ms
        out.put(f"switch.plays_after.{n}", (np.flatnonzero(h < np.median(h[-100:]) / 2)[-1] + 1) * 5e-3, "s", 1)
    d = F["open"][2].result()[-1]
    for s in (1, 5, 10): out.put(f"switch.no_loudspeaker.SPK_after_{s}s", np.interp(s, d["time"], d["v(spk_p)"]), "V", 1)

F2_CURVE = (0.2, 0.3, 0.5), (100, 9.5, 2.0)      # A, s: Bourns MF-R data sheet, typical time to trip of the MF-R010 at 23 C, read off the graph
def run_fault(run, B, out):
    """One part shorted or open, the amplifier left on: currents and dissipations once they have settled, before anything opens.
    The model has no temperature in it: no fuse opens, no part fails, the LM1875 does not shut down."""
    P = B["smd"]; probe = ["v(p33v5)", "v(pgnd)", "v(vreg_in)", "v(p17v)", "v(adj17)", "v(pa_out)", "v(zob)", "v(spk_p)", "v(spk_n)", "v(ac_pk)", "v(ac_ok)", "i(vf1)", "i(vf2)", "i(vpin4)", "i(vpin5)", "i(vspk)"]
    cases = {"VREG_IN_short": dict(extra=("Rshort vreg_in 0 0.05",)), "+17V_short": dict(extra=("Rshort p17v 0 0.05",)),
             "C_zobel_short": dict(extra=("Rshort zob pgnd 0.05",)), "C_out_short": dict(extra=("Rshort pa_out spk_p 0.05",)),
             "ADJ_open": dict(move={("U1", "1"): "adj_open"}), "R_spk_rtn_missing": dict(remove=("R_spk_rtn",)),
             "C_det_short": dict(extra=("Rshort ac_ok pgnd 0.05",)), "D_det_short": dict(extra=("Rshort ac1 ac_pk 0.05",))}
    rail = {(c, m): run.rail[m] for c in cases for m in MAINS}; F = {}
    def submit(step):
        for (c, m), r in rail.items(): F[c, m] = run.submit(f"fault_{c}_{m}_{step}", deck(P, ".tran 1m 0.6 0 0.2m", probe, mains=m, rail=r, pedal="T", **cases[c]))
    a, b = 0.35, 0.6
    for step in range(3):          # the bias of the LM1875 follows the rail within seconds: start the next run from the rail of the last
        submit(step); yield
        for q, f in F.items(): d = f.result()[-1]; rail[q] = mean(d["time"], d["v(p33v5)"] - d["v(pgnd)"], a, b)
    out.note("fault: currents and dissipations with one part shorted or open, no signal, before a fuse or the part itself opens")
    for (c, m), f in F.items():
        d = f.result()[-1]; t = d["time"]; k = f"fault.{c}.{m}V."; M = lambda y: mean(t, y, a, b); v = lambda n: d[f"v({node(n)})"]
        if "short" in c and "det" not in c: out.put(k + "+33V5", M(v("+33V5") - v("PGND")), "V", 1)
        if c in ("VREG_IN_short", "+17V_short"):
            i = M(d["i(vf2)"]); out.put(k + "F2", i, "A"); out.put(k + "R_27V", i * i * number("R_27V", P["R_27V"]["value"]), "W", 1)
            if c[0] == "+": out.put(k + "LM317", M((v("VREG_IN") - v("+17V")) * d["i(vf2)"]), "W")
            out.put(k + "F2_trips_after", math.exp(np.interp(math.log(max(i, 1e-3)), np.log(F2_CURVE[0]), np.log(F2_CURVE[1]))), "s", 0)
        elif c in ("C_zobel_short", "C_out_short"):
            out.put(k + "F1_rms", rms(t, d["i(vf1)"], a, b), "A"); out.put(k + "PA_OUT", M(v("PA_OUT") - v("PGND")), "V", 1)
            out.put(k + "LM1875", M((v("+33V5") - v("PGND")) * d["i(vpin5)"] - (v("PA_OUT") - v("PGND")) * d["i(vpin4)"]), "W", 1)
            if c == "C_zobel_short": out.put(k + "R_zobel", M((v("PA_OUT") - v("ZOB")) ** 2) / number("R_zobel", P["R_zobel"]["value"]), "W", 1)
            else: out.put(k + "loudspeaker", M(v("SPK_P") - v("SPK_N")), "V DC", 1); out.put(k + "loudspeaker_power", M((v("SPK_P") - v("SPK_N")) * d["i(vspk)"]), "W", 1)
        elif c in ("C_det_short", "D_det_short"):
            out.put(k + "R_det1", M((v("AC_PK") - v("AC_OK")) ** 2) / number("R_det1", P["R_det1"]["value"]), "W", 2); out.put(k + "PA_OUT", M(v("PA_OUT") - v("PGND")), "V", 1)
        elif c == "ADJ_open": out.put(k + "+17V", M(v("+17V")), "V", 1); out.put(k + "VREG_IN", M(v("VREG_IN")), "V", 1)
        else:
            for n in ("+33V5", "VREG_IN", "+17V", "PGND"): out.put(k + n, M(v(n)), "V", 1)

# LM1875 data sheet (TI SNAS524A), typical values: figures 5, 6, 7 and 12 (read off the graphs) and the table on page 3.
LM1875_SHEET = dict(idle={10: 51, 15: 57.5, 20: 63, 25: 69.5, 30: 77}, power={10: 4.2, 15: 9.9, 20: 17.0})
def run_model(run, B, out):
    """The transistor model of the LM1875 on the test circuit of its data sheet, split supply, gain 21: how far to trust it."""
    top = [f"* LM1875 model against its data sheet", f'.include "{HERE}/models/lm1875.sub"', ".options gmin=1e-12 itl1=500 reltol=1e-3"]
    X = ["X1 inp inn vm out vpx LM1875T", "Vi vp vpx 0"]; loop = ["Rf out inn 20k", "Rg inn 0 1k", "Rl out 0 8", "Rs out s 1", "Cs s 0 0.22u"]
    bench = lambda *l: "\n".join([*top, *X, *l, ".end"]) + "\n"; split = ["Vs s0 0 25", "Ep vp 0 s0 0 1", "Em vm 0 s0 0 -1"]
    F = {"idle": run.submit("model_idle", bench(*split, "Vin inp 0 0", *loop, ".save i(vi) v(out)", ".dc Vs 10 30 5")),
         "open": run.submit("model_open", bench(*split, "Vin inp 0 DC 0 AC 1", "Lf out inn 1e9", "Cf inn 0 1e9", *loop[2:], ".save v(out)", ".ac dec 40 1 10meg")),
         "limit": run.submit("model_limit", bench(*split, "Vin inp 0 PWL(0 0 5m 0 5.01m 1)", *loop[:2], "Vh hold 0 PWL(0 0 5m 0 5.2m 15)", "Rh out hold 0.02", ".save v(out) v(hold)", ".tran 2e-6 7e-3 0 5e-6")),
         "slew": run.submit("model_slew", bench(*split, "Vin inp 0 PULSE(-0.7 0.7 5u 10n 10n 10u 1)", *loop, ".save v(out)", ".tran 1e-8 2e-5 0 2e-8"))}
    for s, (a, b) in {"plus": (1, 0), "minus": (0, 1)}.items():
        F[s] = run.submit("model_psrr_" + s, bench(f"Vp vp 0 DC 25 AC {a}", f"Vm vm 0 DC -25 AC {b}", "Vin inp 0 0", *loop, ".save v(out)", ".ac dec 20 100 1k"))
    amp = lambda vs, x: x * (vs - 2.2) / 21
    for vs in LM1875_SHEET["power"]:
        for x in (0.85, 0.90, 0.95, 1.0, 1.05, 1.1, 1.15):
            F[vs, x] = run.submit(f"model_power_{vs}_{x}", bench(f"Vp vp 0 {vs}", f"Vm vm 0 {-vs}", f"Vin inp 0 SIN(0 {amp(vs, x):.6g} 1k)", *loop, ".save v(out)", ".tran 5e-6 4e-3 0 5e-6"))
    yield
    D = {n: f.result()[-1] for n, f in F.items()}
    out.note("model: the LM1875 model against the typical values of the data sheet (split supply of so many volts, 8 ohm)")
    vs = D["idle"][next(iter(D["idle"]))]
    for v, sheet in LM1875_SHEET["idle"].items():
        out.put(f"model.LM1875.idle_{v}V", np.interp(v, vs, D["idle"]["i(vi)"]) * 1e3, "mA", 1); out.put(f"model.LM1875.idle_{v}V.sheet", float(sheet), "mA", 1)
    f, g = D["open"]["frequency"].real, D["open"]["v(out)"]; m = np.abs(g); at = lambda hz: np.interp(math.log(hz), np.log(f), np.log(m))
    out.put("model.LM1875.open_loop_gain", 20 * math.log10(m[0]), "dB", 1); out.put("model.LM1875.open_loop_gain.sheet", 90.0, "dB", 1)
    out.put("model.LM1875.gain_bandwidth_20kHz", 20e3 * math.exp(at(20e3)) / 1e6, "MHz", 1); out.put("model.LM1875.gain_bandwidth_20kHz.sheet", 5.5, "MHz", 1)
    out.put("model.LM1875.unity_gain", math.exp(cross(np.log(f), np.log(m), 0)) / 1e6, "MHz", 1); out.put("model.LM1875.unity_gain.sheet", 3.9, "MHz", 1)
    ph = 180 + np.degrees(np.unwrap(np.angle(g))); ph -= 360 * round((ph[0] - 180) / 360)
    out.put("model.LM1875.phase_left_1MHz", np.interp(1e6, f, ph), "deg", 0); out.put("model.LM1875.phase_left_1MHz.sheet", 60.0, "deg", 0)
    for s, sheet in (("plus", 94.0), ("minus", 97.0)):
        out.put(f"model.LM1875.supply_rejection_{s}_120Hz", -20 * math.log10(np.interp(120, D[s]["frequency"].real, np.abs(D[s]["v(out)"])) / 21), "dB", 0)
        out.put(f"model.LM1875.supply_rejection_{s}_120Hz.sheet", sheet, "dB", 0)
    t, y = D["slew"]["time"], D["slew"]["v(out)"]; a, b = 0.2 * (y.max() - y.min()) + y.min(), 0.8 * (y.max() - y.min()) + y.min(); u = t < 15e-6
    out.put("model.LM1875.slew_rate", (b - a) / (cross(t[u], y[u], b) - cross(t[u], y[u], a)) / 1e6, "V/us", 1); out.put("model.LM1875.slew_rate.sheet", 8.0, "V/us", 1)
    d = D["limit"]; out.put("model.LM1875.current_limit", mean(d["time"], (d["v(out)"] - d["v(hold)"]) / 0.02, 6.3e-3, 7e-3), "A", 1); out.put("model.LM1875.current_limit.sheet", 4.0, "A", 1)
    for v, sheet in LM1875_SHEET["power"].items():
        r = [tone(D[v, x]["time"], D[v, x]["v(out)"], 1000, 2e-3, 4e-3) for (w, x) in (k for k in D if isinstance(k, tuple)) if w == v]
        out.put(f"model.LM1875.power_{v}V", np.interp(cross(range(len(r)), [q[1] for q in r], 0.01), range(len(r)), [q[0] ** 2 / 16 for q in r]), "W", 1); out.put(f"model.LM1875.power_{v}V.sheet", sheet, "W", 1)

RUNS = {"dc": run_dc, "signal": run_signal, "range": run_range, "mrb": run_mrb, "power": run_power, "switch": run_switch, "fault": run_fault, "model": run_model}

def compare(lines, path):
    """what a --quick or --only run found different from the results file"""
    val = lambda ls: dict(l.split(" = ", 1) for l in ls if " = " in l and l[0] != "#")
    if not os.path.exists(path): print(f"\n{path} does not exist yet: run without options to write it"); return
    new, old = val(lines), val(open(path).read().splitlines())
    diff = [f"  {k}: {old.get(k, 'not in the file')} -> {v}" for k, v in new.items() if old.get(k) != v]
    print(f"\nagainst {os.path.relpath(path)}: {len(new) - len(diff)} values the same, {len(diff)} not" + (":" if diff else ""))
    print("\n".join(diff[:60]) + (f"\n  ... and {len(diff) - 60} more" if len(diff) > 60 else ""), end="\n" if diff else "")
    if diff: print("If the change is meant, run spice/full_amp.py without options to renew the file.")

def numbers_id(lines):
    """Fingerprint of the values: a number changed in the file by hand, or half a file, does not fit it."""
    return hashlib.sha256("\n".join(l for l in lines if " = " in l and l[0] != "#" and not l.startswith(("netlist.", "tool = ", "numbers = "))).encode()).hexdigest()[:16]

def main():
    ap = argparse.ArgumentParser(description="The whole amplifier simulated from the KiCad schematic; see the head of this file.")
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--only", metavar="RUNS"); ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--netlist", action="append", default=[], metavar="B=FILE"); ap.add_argument("--out", metavar="FILE"); ap.add_argument("--keep", metavar="DIR")
    o = ap.parse_args(); want = o.only.split(",") if o.only else QUICK if o.quick else ALL
    if bad := [w for w in want if w not in RUNS]: ap.error(f"no run called {', '.join(bad)}; there are {', '.join(RUNS)}")
    given = dict(x.split("=", 1) for x in o.netlist if "=" in x)
    if len(given) != len(o.netlist) or set(given) - set(SCH): ap.error("--netlist wants smd=FILE or tht=FILE")
    path = o.out or (None if o.quick or o.only else RESULTS)
    if path and not os.access(os.path.dirname(os.path.abspath(path)), os.W_OK): ap.error(f"cannot write {path}")
    t0 = time.time(); tool = tool_id()      # now, not at the end: a file changed during the run must not get its name on these results
    B = {b: parse(open(given[b]).read() if b in given else export(b)) for b in SCH}
    if o.keep: os.makedirs(o.keep, exist_ok=True)
    run = Runner(max(1, o.jobs), os.path.abspath(o.keep) if o.keep else None)
    try:
        # dc first and alone: the other runs start from the rail voltage it finds
        res = {"dc": Out()}
        for _ in run_dc(run, B, res["dc"]): pass
        res |= {n: Out() for n in RUNS if n in want and n != "dc"}; todo = [RUNS[n](run, B, res[n]) for n in res if n != "dc"]
        while todo: todo = [g for g in todo if next(g, StopIteration) is not StopIteration]     # every run queues its decks before the first is read
    finally: run.close()
    head = ["# The whole amplifier simulated from the schematic. Written by spice/full_amp.py, which explains the runs; do not edit.",
            f"# Calculated with ngspice {run.version}, not measured. netlist.*, tool, numbers = fingerprints of the schematics, of full_amp.py with its models, and of the values below."]
    head += [f"netlist.{b} = {circuit_id({(r, p): n for r, c in B[b].items() for p, n in c['pins'].items()}, {r: c['value'] for r, c in B[b].items()})}" for b in SCH] + [f"tool = {tool}"]
    values = [l for n in RUNS if n in want for l in res[n].lines]; lines = head + ([f"numbers = {numbers_id(values)}"] if path else []) + values
    if o.quick or o.only: print("\n".join(lines))
    if path:
        with open(path + ".part", "w") as f: f.write("\n".join(lines) + "\n")
        os.replace(path + ".part", path); print(f"wrote {path}: {sum(' = ' in l and l[0] != '#' for l in lines)} values")
    else: compare(lines, RESULTS)
    print(f"{time.time() - t0:.0f} s, {run.count} ngspice runs, {o.jobs} at a time")

if __name__ == "__main__":
    try: main()
    except (Fail, OSError) as e: sys.exit(f"full_amp.py: {e}")
    except KeyError as e: sys.exit(f"full_amp.py: no {e}: a part or a net that this tool looks up by its name is missing in the schematic")
