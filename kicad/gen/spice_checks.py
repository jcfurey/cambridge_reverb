"""The gate's checks of the simulations. Called by verify.py:  run(rep, ctx)  (see gate.py).

A simulation proves something about the board only while it simulates the board. So, in this order:
  values     a part of a deck that is called like a part of the schematic has that part's value (errata #59);
  wiring     and its neighbours: every node of a deck is one net of the schematic, one net is one node, and no part is
             missing that sits between two nets of the deck;
  quotes     a number that a document links to a file in spice/results/ stands in that file;
  run        spice/run_all.sh finds no error in any deck (ngspice's own exit code does not tell), and the files in
             spice/results/ are what it gives today;
  limits     the numbers the documents rest on are inside their limits. A missing number is a failure, and so is a deck
             that no limit looks at.
The power side and the whole amplifier have their limits in spice_checks_power.py.

Names in the decks: an R, C or L is called like the part, everything else like the part with ngspice's letter in front (JQ1,
QQ_trem, DLED_rate, XL1; XIC2A is the first half of IC2). RPOT_BASS_32 is the track of POT_BASS between its pins 3 and 2, its
value is the deck's parameter POT_BASS. An element with any other name is a helper (a source, a load, a stray capacitance)
and is not compared. A node called like a net is that net; P17, VPRE and P33 are +17V, +17V_PRE and +33V5, 0 is every ground.
"""
import glob, os, re, tempfile
from gate import ROOT, sh, result, num
import spice_checks_power

SPICE = os.path.join(ROOT, "spice")
GROUND = {"GND", "PGND", "SPK_N"}
ALIAS = {"P17": "+17V", "VPRE": "+17V_PRE", "P33": "+33V5"}

# (deck or *, kind, part ...): reason. An exception that nothing needs any more is an error: it would hide the next mistake.
# A last entry smd or tht limits it to that board.
EXCEPT = {
    ("ac_mrb", "value", "C_mrb_600", "tht"): "the deck starts from the SMD board's 3 x 22 nF; the one 68 nF of the THT board is a case of its own",
    ("tran_tremolo_thump", "value", "C_mrb_600", "tht"): "3 x 22 nF of the SMD board; 2 nF more make no thump",
    ("noise_frontend", "value", "C_mrb_600", "tht"): "3 x 22 nF of the SMD board; 2 nF more make no noise",
    ("ac_reverb_recovery", "value", "POT_REV"): "the old amplifier's pot, value not known: 100k assumed, 10k and 250k are cases of the deck",
    ("ac_summer_stability", "value", "POT_REV"): "the same",
    ("tran_tremolo_depth", "same net", "TREM_OUT", "TREM_S"): "1 V DC stands for the audio, so C_dc_blk is a wire (72 ohm at 1 kHz)",
    ("*", "left out", "D_in"): "ESD diode: only its 20 pF matter; C_esd, where the input impedance is looked at",
    ("*", "left out", "D_fst"): "ESD diode on the pedal's line: does nothing at these voltages",
    ("ac_mrb", "left out", "VTL1"): "tremolo off: the dark cell is R_cell",
    ("tran_tremolo_thump", "left out", "IC_PA"): "the power amplifier is an ideal one, E_pa",
}
# Not part of a circuit: connectors, sockets, test points, links, the loudspeaker, and switches (their state is a case of the deck).
NOT_A_PART = re.compile(r"(J|TP|FS|LS|H|MH|JP|FID|SW)(\d|_)")

# A model's pin name -> what else that pin can be called in the schematic; # is the number of the amplifier in its package.
PINS = {"INP": ["IN#+"], "INN": ["IN#-"], "OUT": ["OUT#", "OUT_HOT"], "VCC": ["V+"], "VP": ["V+"], "VEE": ["V-"], "VM": ["V-"], "IN": ["IN_HOT"], "G": ["IN_GND"], "OG": ["OUT_GND"],
        "A": ["LED_A", "1"], "K": ["LED_K"], "B": ["2"], "R1": ["LDR_1"], "R2": ["LDR_2"]}
# A model -> what the value of the part must contain. A name that is missing here fits no part, so a new model has to be entered.
MODEL = {"2N5457": "5457", "Q2N3904": "2N3904", "DLED": "red", "DLEDR": "red", "D4007": "1N4007", "D4148": "1N4148", "J113": "J113", "VTL5C1": "VTL5C1", "TANK4FB": "4FB", "PTC": "MF-R010",
         "OPAMP_RAIL": "TL07", "TL072SS": "TL07", "OPAMP_N": "TL07|LM1875", "OPAMP1P": "TL07|LM1875", "OPAMP3P": "LM1875",
         "LM1875T": "LM1875", "LM1875B": "LM1875", "LM1875_PSR": "LM1875", "LM317X": "LM317"}

def number(text):
    """A SPICE number in basic units ("2.2meg" -> 2200000.0); NaN if it is none."""
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmunpf]?)[a-z]*", text.lower())
    return float(m.group(1)) * {"": 1, "t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}[m.group(2)] if m else float("nan")

def quantity(text):
    """The value of a schematic part in basic units ("100nF/100V", "2K2", "10R/0.5W", "250k lin"); NaN if it has none ("reuse")."""
    m = re.match(r"(\d+(?:\.\d+)?) ?([pnumkKMR]?)(\d*)(?:F|H)?(?![A-Za-z0-9])", text)
    return float(m.group(1) + ("." + m.group(3) if m.group(3) else "")) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6}[m.group(2)] if m else float("nan")

def read_deck(path):
    """The circuit of a deck without its control block: [(element, [words after it])], {parameter: value}, {subcircuit: its pins}"""
    lines, subs, skip = [], {}, ""
    for l in open(path).read().split("\n")[1:]:                                        # the first line is the title
        l = re.split(r"\s;|\$ ", l)[0].strip(); low = l.lower()
        if low.startswith(".subckt"): w = re.split(r"\s+params:|\s+\S+=", l, flags=re.I)[0].split(); subs[w[1].upper()] = [p.upper() for p in w[2:]]
        if low.startswith((".subckt", ".control")): skip = ".ends" if low.startswith(".s") else ".endc"
        if skip: skip = "" if low.startswith(skip) else skip
        elif l.startswith("+") and lines: lines[-1] += " " + l[1:]
        elif l and l[0] != "*": lines.append(l)
    words = [re.findall(r"[^\s{}=]+\s*=\s*(?:\{[^}]*\}|\S+)|\{[^}]*\}|[^\s={}]+", l) for l in lines]
    return ([(w[0].upper(), w[1:]) for w in words if w[0][0] != "."],
            {k.upper(): v for l in lines if l.lower().startswith(".param") for k, v in re.findall(r"(\w+)\s*=\s*(\{[^}]*\}|\S+)", l)}, subs)

class Schematic:
    """What the comparison needs of the schematic; all grounds are the net "0"."""
    def __init__(self, ctx):
        self.vals = ctx.vals; self.ref = {r.upper(): r for r in ctx.vals}; self.pin = {}     # {ref: {pin number or pin name: net}}
        for (r, p), n in ctx.pins.items():
            for key in (p, ctx.pinname[(r, p)]):
                if key: self.pin.setdefault(r, {})[key] = "0" if n in GROUND else n
        self.net = {n.upper(): n for d in self.pin.values() for n in d.values()}
    def part(self, name, words, subs):
        """The part an element of a deck stands for: (part, half of it or "", [(node, net)], value or None, model or None); None for a helper."""
        m = re.fullmatch(r"R(POT_\w+)_(32|21)|X(IC\d+)([A-D])", name)
        ref = self.ref.get(m.group(1) or m.group(3) if m else name if name[0] in "RCL" else name[1:]); pin = self.pin.get(ref)
        if not pin: return None
        if name[0] in "RCL":
            names = [c if c != "2" else "W" for c in m.group(2)] if m else ["1", "2"]; value = "{" + m.group(1) + "}" if m else words[2]
            return ref, m.group(2) if m else "", list(zip(words, [pin[p] for p in names])), value, None
        args = [w for w in words if "=" not in w and w.upper() != "PARAMS:"]; model = args[-1].upper(); half = m.group(4) if m else ""
        names = {"J": ["D", "G", "S"], "Q": ["C", "B", "E"], "D": ["A", "K"], "X": subs.get(model, [])}.get(name[0], [])
        k = str("ABCD".index(half) + 1) if half else ""; ends = []
        for node, p in zip(args, names):
            p = next((q.replace("#", k) for q in [p] + PINS.get(p, []) if q.replace("#", k) in pin), None)
            if p: ends.append((node, pin[p]))
        return (ref, half, ends, next((w.split("=")[1].strip() for w in words if ref[0] == "L" and w.lower().startswith("l=")), None), model) if len(ends) > 1 else None

def match(parts, sch, same, bad):
    """{node: net} of one deck. A node called like a net is that net. The others follow from the parts on them; an R, C or L may
    lie either way round, so this goes on until nothing changes. A part that fits nowhere is a fault."""
    can = {"0": {"0"}}; left = []
    for name, half, ends, value, _ in parts:
        ends = [(node, same.get(net, net)) for node, net in ends]
        for node, _ in ends:
            net = ALIAS.get(node.upper(), sch.net.get(node.upper())); can.setdefault(node, {same.get(net, net)} if net else set(sch.net.values()))
        nodes, nets = [n for n, _ in ends], [s for _, s in ends]
        left.append((f"{name} {half}".strip(), nodes, [nets, nets[::-1]] if value and not half else [nets]))
    moved = True
    while moved:
        moved = False
        for t in list(left):
            name, nodes, ways = t; fits = [w for w in ways if all(s in can[n] for n, s in zip(nodes, w))]
            if not fits:
                is_ = lambda n: n if len(can[n]) > 1 or n in can[n] else f"{n} (= {min(can[n])})"
                bad.append(f"{name} is at {' / '.join(map(is_, nodes))}, in the schematic at {' / '.join(ways[0])}"); left.remove(t); moved = True; continue
            for i, n in enumerate(nodes):
                now = can[n] & {f[i] for f in fits}
                if now != can[n]: can[n] = now; moved = True
    return {n: min(c) for n, c in can.items() if len(c) == 1}

def check_decks(rep, ctx):
    """Values and wiring of all decks against the schematic."""
    sch = Schematic(ctx); used, seen = set(), set(); wrong, wires = [], []; nodes = 0; decks = sorted(glob.glob(os.path.join(SPICE, "*.cir")))
    shared = {}
    for f in glob.glob(os.path.join(SPICE, "models", "*")): shared.update(read_deck(f)[2])
    def excused(deck, *what):
        hit = [k for k in ((deck,) + what, ("*",) + what, (deck,) + what + (ctx.profile,)) if k in EXCEPT]; used.update(hit); return bool(hit)
    for path in decks:
        deck = os.path.basename(path)[:-4]; elements, param, own = read_deck(path); parts = []; bad = []; held = {"0"}
        for name, words in elements:
            if name[0] in "VE" and words[1] == "0": held.add(words[0])                     # a source holds this node
            p = sch.part(name, words, {**shared, **own})
            if not p: continue
            parts.append(p); ref, half, ends, value, model = p
            if value:
                if value[0] == "{": value = param.get(value[1:-1].strip().upper(), value)
                seen.add(ref); is_, want = number(value), quantity(sch.vals[ref])
                if not abs(is_ - want) <= 0.011 * want and not excused(deck, "value", ref): wrong.append(f"{deck}: {ref} = {value}, schematic {sch.vals[ref]}")
            elif not re.search(MODEL.get(model, "(?!)"), sch.vals[ref]): wrong.append(f"{deck}: {ref} is a {model}, schematic {sch.vals[ref]}")
        same = {}
        for k in EXCEPT:
            if k[:2] == (deck, "same net"):
                same[k[3]] = k[2]
                if {k[2], k[3]} <= {net for p in parts for _, net in p[2]}: used.add(k)
        net = match(parts, sch, same, bad); nodes += len(net); at = {}
        for n, s in net.items(): at.setdefault(s, []).append(n)
        bad += [f"net {s} is split into the nodes {' and '.join(sorted(v))}" for s, v in sorted(at.items()) if len(v) > 1]
        here = {(ref, half) for ref, half, _, _, _ in parts}; free = {s for s, v in at.items() if not held & set(v)}
        for ref, pin in sch.pin.items():
            if NOT_A_PART.match(ref) or "(opt)" in sch.vals[ref]: continue
            halves = {"": pin.values()}
            if "IN1+" in pin:                                                          # an op-amp is missing only where its output is a node of the deck
                halves = {h: [pin[f"IN{k}+"], pin[f"IN{k}-"], pin[f"OUT{k}"]] for k, h in enumerate("ABCD", 1) if pin.get(f"OUT{k}") in free}
            elif ref.startswith("POT_"): halves = {"32": [pin["3"], pin["W"]], "21": [pin["W"], pin["1"]]}
            for h, nets in halves.items():
                on = {same.get(s, s) for s in nets} & set(at)
                if (ref, h) not in here and len(on) > 1 and on & free and not excused(deck, "left out", ref):
                    bad.append(f"{ref}{h and ' ' + h} ({sch.vals[ref]}, between {' and '.join(sorted(on))}) is left out")
        wires += [f"{deck}: {b}" for b in bad]
    wires += [f"the exception {' '.join(k)} is not needed" for k in EXCEPT if k not in used and (k[-1] == ctx.profile or k[-1] not in ("smd", "tht")) and (k[1] == "same net" or k[2].upper() in sch.ref)]
    every = [r for r in sch.ref.values() if re.match(r"[RC](\d|_)|L\d|POT_", r)]; rest = sorted(set(every) - seen)
    rep.add("SPICE", not wrong and len(seen) >= 120, f"{len(seen)} of {len(every)} resistors, capacitors, coils and pots are in a deck (at least 120), each with its value within 1 %; in none: {' '.join(rest) or '-'}"
            if not wrong else f"{len(set(wrong))} values in the decks are not the schematic's: " + "; ".join(list(dict.fromkeys(wrong))[:6]))
    rep.add("SPICE", not wires and nodes >= 340, f"{len(decks)} decks are wired like the schematic: {nodes} nodes compared (at least 340), {len(EXCEPT)} exceptions with a reason"
            if not wires else f"{len(wires)} differences between decks and schematic: " + "; ".join(wires[:6]))

NUMBER = re.compile(r"[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?", re.I)
def near(a, b):
    """Two printed numbers: equal within 1 % or one unit of the last digit. "12" stands for 12.0, the decks print no final zeros."""
    digits = max(1, *(len(x.partition(".")[2]) for x in (a, b)))
    return abs(float(a) - float(b)) <= max(0.01 * abs(float(b)), 1.01 * 10.0 ** -digits)

def difference(old, new):
    """The first line that differs between two results files, or "". The words must be the same, the numbers near: the same ngspice
    gives the same file to the last digit, another version does not."""
    a, b = old.split("\n"), new.split("\n")
    for x, y in zip(a, b):
        if NUMBER.sub("#", x) != NUMBER.sub("#", y) or not all(map(near, NUMBER.findall(x), NUMBER.findall(y))): return f'"{x[:90]}", now "{y[:90]}"'
    return "" if len(a) == len(b) else f"{len(a)} lines, now {len(b)}"

QUOTE = re.compile(r'\[([^\[\]\n]*\d[^\[\]\n]*)\]\(([^)\s]+\.txt)(?: "([^"\n]*)")?\)')
def check_quotes(rep):
    """Numbers in the documents that are links to a results file, like this:
           [14.9 dB](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=")
    The number, as rounded in the document, has to stand in the file: directly behind the text in quotes if there is one (a reader sees it when
    he points at the link; "..." is anything in the same line), else anywhere. So no document keeps a number the simulation no longer gives."""
    n, bad = 0, []
    for md in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        for text, link, lead in QUOTE.findall(open(md).read()):
            path = os.path.normpath(os.path.join(os.path.dirname(md), link)); f = os.path.basename(path)
            if os.path.dirname(path) != os.path.join(SPICE, "results"): continue
            there = re.findall(".*?".join(re.escape(x.strip()) for x in lead.split("...")) + r" *(" + NUMBER.pattern + ")", result(f), re.I)
            for q in re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?", text.replace("\u2212", "-")):
                n += 1
                if not any(abs(float(x) - float(q)) <= 0.5001 * 10.0 ** -len(q.partition(".")[2]) for x in there): bad.append(f"{os.path.relpath(md, ROOT)}: {q}, {f} has {' '.join(there[:3]) or 'nothing'}{' after ' + repr(lead) if lead else ''}")
    rep.add("SPICE", not bad and n >= 100, f"{n} numbers in the documents are linked to spice/results/ (at least 100) and stand there" if not bad
            else f"{len(bad)} of {n} numbers linked to spice/results/ do not stand there: " + "; ".join(bad[:4]))

def check_run(rep):
    """run_all.sh into a temporary folder: without an error, and with the results the repository holds. Returns the names of the results."""
    with tempfile.TemporaryDirectory() as d:
        r = sh(["bash", os.path.join(SPICE, "run_all.sh"), "--decks"], env=dict(os.environ, SPICE_RESULTS=d)); said = r.stdout.strip().split("\n")
        first = next((i for i, l in enumerate(said) if l.startswith("FAILED: ")), -1)     # from here on it says which decks and why
        rep.add("SPICE", r.returncode == 0, "spice/run_all.sh: " + (re.sub(r" in \d+ s.*", "", said[-1]) + ", no error message from any of them" if r.returncode == 0 else "; ".join(said[first:][:6])))
        new = {f: open(os.path.join(d, f)).read() for f in os.listdir(d)}
    kept = os.path.join(SPICE, "results"); old = {f: result(f) for f in (os.listdir(kept) if os.path.isdir(kept) else []) if f != "full_amp.txt"}
    diff = {f: "missing in spice/results" if f not in old else "no deck writes it" if f not in new else difference(old[f], new[f]) for f in sorted({**old, **new})}
    diff = [f"{f}: {d}" for f, d in diff.items() if d]
    rep.add("SPICE", not diff and bool(new), "nothing to compare spice/results/ with" if not new else f"spice/results/ holds what this run gives ({len(new)} files)" if not diff
            else "spice/results/ is not what this run gives (bash spice/run_all.sh): " + "; ".join(diff[:4]))
    return set(new)

def limits(rep, result):
    """The numbers of the signal side. Limits are close to the simulated values where the row is a statement about the circuit, and at
    the data sheet's or the design's own bound where there is one."""
    def row(what, unit, *triples):                                                     # (value, lowest, highest) ...
        span = [f"{lo:g} to {hi:g}" for _, lo, hi in triples]; span = span[:1] if len(set(span)) == 1 else span
        rep.add("SPICE", all(lo <= x <= hi for x, lo, hi in triples), f"{what}: {' / '.join(f'{x:g}' for x, _, _ in triples)} {unit} (limits {' / '.join(span)})")
    each = lambda values, lo, hi: [(x, lo, hi) for x in values]
    # ---- preamp
    t = result("dc_preamp_jfet.txt")
    row("preamp at rest, drains of Q1 / Q2", "V", *each([num(t, rf"^DC .*{q} drain=([\d.]+)") for q in ("Q1", "Q2")], 11, 13))
    row("preamp gain as built, without bypass capacitors", "dB", (num(t, r"^gain bypass_caps=none .*preamp=([-\d.]+) dB"), 20, 21.5))
    row("input impedance at 100 Hz", "kohm", (num(t, r"^gain bypass_caps=none .*at 100 Hz=([\d.]+) k"), 1050, 1150))
    t = result("sweep_preamp_bias.txt"); at = lambda jfet, rs, what: num(t, rf"^jfet={jfet} R_s={rs} .*{what}")
    drain, thd = r"\| drain=([\d.]+)", r"THD= [\d.]+ ([\d.]+)"
    row("weak / typical / strong JFET with R_s 2.2k: drain", "V", (at("weak", 2200, drain), 14, 15.5), (at("typical", 2200, drain), 11, 13), (at("strong", 2200, drain), 9.5, 11.5))
    row("... distortion at 0.2 V peak", "%", (at("weak", 2200, thd), 0, 5), (at("typical", 2200, thd), 0, 1.5), (at("strong", 2200, thd), 0, 1.5))
    row("... typical JFET with R_s 1k, to which trimming the drain to 8 to 9 V leads (why R_s stays 2.2k)", "%", (at("typical", 1000, thd), 5, 10))
    row("J113 in place of the MMBF5457: drain", "V", (at("j113_mid", 2200, drain), 10.5, 12.5))
    t = result("tran_preamp_headroom.txt"); at = lambda build, v, what: num(t, rf"^build={build} in={v} V .*{what}")
    thd, low = r"THD=([\d.]+)", r"down to ([\d.]+)"
    row("preamp as built, distortion at 0.1 / 0.2 / 0.3 V peak", "%", (at("as_built", 0.1, thd), 0, 0.8), (at("as_built", 0.2, thd), 0, 1.5), (at("as_built", 0.3, thd), 0, 2.5))
    row("... at 0.1 V with both bypass capacitors (why they are optional)", "%", (at("both_caps", 0.1, thd), 25, 45))
    row("lowest input voltage of IC3 at 0.5 V peak, as built (guaranteed range from 4 V)", "V", (at("as_built", 0.5, low), 4, 8.5))
    row("... with both bypass capacitors (typical range from 3 V, below that the output jumps to the other rail)", "V", (at("both_caps", 0.5, low), 3, 8.5))
    # ---- tone
    t = result("ac_tonestack.txt")
    row("tone stack at rest: BUF / MK_OUT / GYA / OBUF", "V", *each([num(t, rf"^DC .*\b{n}=([\d.]+)") for n in ("BUF", "MK_OUT", "GYA", "OBUF")], 8.4, 8.6))
    row("... at noon, 100 Hz / 1 kHz / 10 kHz", "dB", *each([num(t, rf"^noon mid_cut=open .*?\b{f}=([-\d.]+)") for f in ("100 Hz", "1 kHz", "10 kHz")], -0.8, -0.3))
    row("... mid cut", "dB", (num(t, r"^noon mid_cut=closed .*to 5 kHz=([-\d.]+)"), -10.5, -9)); row("... mid cut deepest at", "Hz", (num(t, r"^noon mid_cut=closed .*dB at (\d+) Hz"), 740, 840))
    t = result("sweep_tonestack.txt"); at = lambda pot, f: num(t, rf"^{pot} \|.*? {f}=([-\d.]+)")
    row("bass pot down / up, at 60 Hz", "dB", (at("bass=0", "60 Hz"), -13, -10), (at("bass=1", "60 Hz"), 4, 6)); row("treble pot down / up, at 10 kHz", "dB", (at("treble=0", "10 kHz"), -18, -15), (at("treble=1", "10 kHz"), 4.5, 6.5))
    row("volume pot at half rotation", "dB", (num(t, r"^volume pot=250k rotation=0\.5 \| level=([-\d.]+)"), -20, -16))
    # ---- MRB
    t = result("ac_mrb.txt"); at = lambda case, what: num(t, rf"^{case} \| .*?{what}([-\d.]+)"); both = ("smd", "tht")
    row("MRB button pressed against open, SMD / THT board: louder by", "dB", *each([at(b, "best=") for b in both], 12.5, 14.5)); row("... at", "Hz", *each([at(b, "dB at ") for b in both], 580, 640))
    row("... at 100 Hz / 200 Hz / 1 kHz / 5 kHz", "dB", *[(at("smd", f + "="), lo, hi) for f, lo, hi in (("100 Hz", 0, 0.5), ("200 Hz", 0.5, 2), ("1 kHz", 4, 6), ("5 kHz", 0, 1))])
    row("... at the frequency where it does least (a boost: nothing gets quieter)", "dB", *each([at(b, "never below ") for b in both], -0.1, 0.5))
    row("... a chord", "dB, dB(A)", *each([at("smd", "pressed: 1/n="), at("smd", r"pressed: 1/n=[\d.]+ dB, ")], 3.5, 8.5))
    row("... with a J113 of 0.5 V / of 3 V / with 10 kohm in the pedal's contact", "dB", *each([at(c, "best=") for c in ("j113_0.5v", "j113_3v", "contact_10k")], 12, 14.5))
    row("MRB with the pedal open, 100 Hz / 620 Hz / 5 kHz", "dB", *each([at("smd", f"pedal open: .*?{f}=") for f in ("100 Hz", "620 Hz", "5 kHz")], -1.2, 0))
    row("... phase margin of the stage, pressed / open", "deg", *each([num(t, rf"^stability, pedal {p} .*margin of IC2-B=(-?\d+)") for p in ("pressed", "open")], 50, 90))
    t = result("ac_mrb_original.txt"); at = lambda case, what: num(t, rf"^{case} \| .*?{what}([-\d.]+)")
    row("the original amplifier's MRB, controls at half (what ours is built after)", "dB, Hz", (at("controls_half", "best="), 13.4, 15.4), (at("controls_half", "dB at "), 570, 625))
    # ---- reverb
    t = result("ac_reverb_driver.txt"); at = lambda r: num(t, rf"^response R_drv3={r} .*330 Hz=([-\d.]+)")
    row("tank drive at 330 Hz against 1 kHz", "dB", (at("1k"), 2.5, 4.5)); row("... with the 10 ohm of before (why R_drv3 is 1k)", "dB", (at("10"), 14, 17))
    row("... most coil current, driver clipping, 330 Hz / 1 kHz (rated 6 mA)", "mA peak", *[(num(t, rf"^drive R_drv3=1k {f} Hz, 1\.6 V .*coil=([\d.]+) mA pk"), lo, hi) for f, lo, hi in ((330, 5.5, 7.5), (1000, 4, 6))])
    t = result("ac_reverb_recovery.txt"); at = lambda what: [num(t, rf"^{c} \|.*?{what}") for c in ("weak", "typical", "strong")]
    row("reverb recovery with a weak / typical / strong JFET: drain", "V", *zip(at(r" drain=([\d.]+)"), (14, 11, 9.5), (15.5, 13, 11.5)))
    row("... from the springs to the summer's output", "dB", *zip(at(r"to BLEND=([-\d.]+) dB"), (32, 34, 35), (35, 36, 38))); row("... distortion at 20 mV peak", "%", *each(at(r"THD=([\d.]+)"), 0, 2))
    row("... pot of 100k at half rotation / of 1M at 0.9 (30k behind the wiper: a large pot does everything at its end)", "dB", *[(num(t, rf"^reverb pot={p} rotation={r} \| level=([-\d.]+)"), lo, hi) for p, r, lo, hi in (("100k", 0.5, -20, -15), ("1meg", 0.9, -17, -12))])
    t = result("ac_summer_stability.txt"); at = lambda c, pot, stray, what: num(t, rf"^C_mixfb={c} reverb_pot={pot} stray={stray} .*{what}=([-\d.]+)"); pots = ("middle", "down", "unplugged")
    row("reverb summer, stray 5 / 15 / 25 pF, reverb pot half way / down / unplugged: peaking", "dB", *each([at("33p", p, c, "peaking") for p in pots for c in ("5p", "15p", "25p")], 0, 0.2))
    row("... without C_mixfb, 15 pF, half way / unplugged (why it is there)", "dB", (at("1f", "middle", "15p", "peaking"), 2.5, 4), (at("1f", "unplugged", "15p", "peaking"), 9, 12))
    row("... what C_mixfb costs at 7.5 / 20 kHz", "dB", (at("33p", "middle", "15p", "7.5 kHz"), -0.45, -0.25), (at("33p", "middle", "15p", "20 kHz"), -2.3, -1.8))
    t = result("tran_reverb_mixer.txt"); at = lambda v, what: num(t, rf"^dry={v} V pk .*{what}")
    row("reverb summer at rest", "V", (num(t, r"^DC \| BLEND=([\d.]+)"), 8.4, 8.6)); row("... gain dry / wet", "dB", (num(t, r"^gain \| dry .*?=([-\d.]+) dB"), 4.9, 5.3), (num(t, r"^gain .*wet .*?=([-\d.]+) dB"), 15.2, 15.9))
    row("... clips at both rails alike: lowest / highest output", "V", (at(4, r"BLEND ([\d.]+)"), 1.3, 1.7), (at(4, r"\.\. ([\d.]+)"), 15.3, 15.7))
    # ---- tremolo
    t = result("tran_tremolo_lfo.txt"); speeds = ("1", "0.85", "0"); at = lambda bad, s: num(t, rf"^nudge worst_case={bad} speed={s} .*then ([\d.]+) V pk")
    row("tremolo LFO, what 1 mV of noise grows to, fast / medium / slow", "V peak", *each([at(0, s) for s in speeds], 2.2, 2.7))
    row("... with 20 % between the capacitors, 10 % between the gangs and tan delta 0.03", "V peak", *each([at(1, s) for s in speeds], 1.9, 2.7))
    row("... the same with the 4.7k of before (why R_lfo_fb2 is 3.9k)", "V peak", (num(t, r"^with_4k7 .* ([\d.]+) V pk after 11 s"), 0, 0.1))
    t = result("sweep_lfo_speed.txt"); at = lambda r, what: num(t, rf"^250k_lin rotation={r} \| {what} \| runs$"); turn = ("0", "0.25", "0.5", "0.625", "0.75", "0.85", "0.9", "0.95", "1")
    row("... rate with the SPEED pot down / up", "Hz", (at(0, r"rate=([\d.]+) Hz .*"), 0.5, 0.65), (at(1, r"rate=([\d.]+) Hz .*"), 9.5, 10.8))
    row("... at the test point LFO against ground, down / up", "V pp", (at(0, r".*LFO=([\d.]+) V pp.*"), 5.2, 6.4), (at(1, r".*LFO=([\d.]+) V pp.*"), 4.4, 5.4))
    row("... amplitude over the pot's travel", "V peak", *each([at(r, r".*then ([\d.]+) V pk") for r in turn], 2.2, 2.7))
    t = result("sweep_lfo_speed_recovered.txt"); dead = re.findall(r"^recovered pot=(?:35k|50k|100k|250k|500k) .*NO-OSCILLATION$", t, re.M)
    row("... the recovered network (why it was changed) does not run at", "of 5 settings", (len(dead), 5, 5))
    t = result("tran_tremolo_depth.txt"); slow = ("0", "0.85", "1"); at = lambda s, d, what: num(t, rf"^settled speed={s} depth_pot={d} \|.*?{what}")
    row("DEPTH pot at zero, slow / medium / fast: what is left of the effect", "dB", (at(0, 0, r"DEPTH=([-\d.]+)"), 0, 1), *each([at(s, 0, r"DEPTH=([-\d.]+)") for s in slow[1:]], 0, 0.3))
    row("... steady loss of level", "dB", *each([at(s, 0, r"/ ([-\d.]+) dB") for s in slow], -3.5, -1.5))
    row("DEPTH pot full, slow / medium / fast", "dB", *zip([at(s, 1, r"DEPTH=([-\d.]+)") for s in slow], (16, 14, 12), (20, 18, 16)))
    at = lambda line: num(t, rf"^{line} .*DEPTH=([-\d.]+)")
    row("... medium speed: cell used to light / Xvive cell", "dB", (at("cell curve=2 speed=0.85"), 9, 13), (at("cell curve=4 speed=0.85"), 13, 17))
    row("... cell of twice the resistance with R_e 470 / 330 / 220", "dB", (at("spread R_e=470 rel=2"), 9, 13), (at("spread R_e=330 rel=2"), 13, 17), (at("spread R_e=220 rel=2"), 17, 21))
    row("... highest LED current with R_e 470 / 220 (rated 40 mA)", "mA", *[(num(t, rf"^spread R_e={r} rel=1 .*peak=([\d.]+)"), lo, hi) for r, lo, hi in ((470, 4.5, 6), (220, 9, 12))])
    row("tremolo off at the pedal: what is left of the effect", "dB", (at("pedal closed"), 0, 0.1))
    t = result("tran_tremolo_thump.txt"); at = lambda d, what: num(t, rf"^running depth_pot={d} \|.*{what}=([\d.]+)")
    row("tremolo without a signal, DEPTH full / half / zero: LFO at the loudspeaker", "mV pp", *zip([at(d, "LFO at the speaker") for d in ("1", "0.5", "0")], (0, 0, 0), (8, 1, 0.1)))
    row("... pedal closes / opens / opens after minutes", "mV pp", (at(1, "pedal closes"), 0, 2), (at(1, "pedal opens"), 0, 25), (num(t, r"^engage R_tb=220k .*thump=([\d.]+)"), 0, 25))
    row("... the last one without R_tb (why it is there)", "mV pp", (num(t, r"^engage R_tb=1e12 .*thump=([\d.]+)"), 1000, 4000))

def run(rep, ctx):
    check_decks(rep, ctx); check_quotes(rep)
    if not ctx.spice: return
    decks = check_run(rep); read = set()
    def reading(name): read.add(name); return result(name)
    limits(rep, reading)
    spice_checks_power.result = reading; spice_checks_power.run(rep, ctx)
    rep.add("SPICE", decks <= read, f"every deck has a limit ({len(decks)} decks)" if decks <= read else "no limit looks at " + ", ".join(sorted(decks - read)))
