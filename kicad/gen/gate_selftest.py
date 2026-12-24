#!/usr/bin/env python3
"""Does the gate find what it is there to find? Plants known faults and shows which rows of verify.py go red.

    python3 kicad/gen/gate_selftest.py              # both boards, all faults: about fifteen minutes, up to 8 GB of memory
    python3 kicad/gen/gate_selftest.py smd --quick  # without the complete runs of the layout, order and SPICE rows
    python3 kicad/gen/gate_selftest.py smd --random # every single slip the generator could make in a pin, net, part or value

"90 of 90 checks passed" was worth little while 40 % of single wiring faults went through (errata #58): a
check counts once it has been seen to fail. Every fault below names the groups of rows that MUST notice it, and at the
end every single row must have been red at least once: a new row needs a fault that turns it red. Exit code 1 when a fault
gets through, when a row was never red, or when one is red before anything was planted (a fault cannot be seen in a row
that is red anyway). The repository is only read: faults are planted in memory or in a copy.
"""
import argparse, collections, concurrent.futures, contextlib, copy, io, itertools, json, math, os, random, re, shutil, subprocess, sys, tempfile, zipfile
import gen_pcb, golden, spice_checks, spice_checks_power, verify
from gate import PROF, ROOT, Context, Report, quantity, result

# ================================================================= tools to spoil a design
class Design:
    """Schematic (as a netlist) and board in memory. net(), value(), drop(), unfit() change BOTH, as a slip in the
    generator does: the two still agree with each other. fp() and pad() reach the board alone."""
    def __init__(self, base):
        self.ctx = Context(base.profile, spice=False); self.ctx._net = copy.deepcopy(base.net)
        self.b, self.k = self.ctx.board, self.ctx.pcbnew
    def fp(self, ref): return next(f for f in self.b.GetFootprints() if f.GetReference() == ref)
    def pads(self, ref): return {p.GetNumber(): p for p in self.fp(ref).Pads()}
    def at(self, x, y): return self.k.VECTOR2I(self.k.FromMM(x), self.k.FromMM(y))
    def net(self, ref, pin, name, board=True, schematic=True):
        if schematic: self.ctx.net.pins[ref, pin] = self.ctx.net.full[ref, pin] = name
        if board:
            n = self.b.FindNet(name)
            for p in self.fp(ref).Pads():
                if p.GetNumber() == pin: p.SetNet(n)
    def swap(self, ref, a, b): x, y = self.ctx.net.pins[ref, a], self.ctx.net.pins[ref, b]; self.net(ref, a, y); self.net(ref, b, x)
    def value(self, ref, text):
        if self.ctx.net.vals[ref] == text: raise LookupError(f"{ref} is {text} already: this fault plants nothing")
        self.ctx.net.vals[ref] = text; self.fp(ref).SetValue(text)
    def drop(self, ref):
        n = self.ctx.net
        for d in (n.fps, n.vals, n.lib, n.path): del d[ref]
        for d in (n.pins, n.full, n.pinname, n.pintype):
            for k in [k for k in d if k[0] == ref]: del d[k]
        self.b.Delete(self.fp(ref))
    def unfit(self, ref): self.ctx.net.dnp.add(ref); self.fp(ref).SetDNP(True)
    def library(self, ref, name):
        lib = self.fp(ref).GetFPIDAsString().split(":")[0]; self.fp(ref).SetFPID(self.k.LIB_ID(lib, name)); self.ctx.net.fps[ref] = f"{lib}:{name}"
    def exchange(self, ref, *pairs):
        """The pads change places, the numbers and nets go with them: a footprint drawn in mirror image."""
        p = self.pads(ref)
        for a, b in pairs: x, y = p[a].GetPosition(), p[b].GetPosition(); p[a].SetPosition(y); p[b].SetPosition(x)
    def names(self, ref, a, b): n = self.ctx.net.pinname; n[ref, a], n[ref, b] = n[ref, b], n[ref, a]
    def turn_drawing(self, ref):
        """The drawing round the part turned by half a turn, the pads left: bar, notch or plus sign at the wrong end."""
        p = [q.GetPosition() for q in self.fp(ref).Pads()]; mid = self.k.VECTOR2I(sum(q.x for q in p) // len(p), sum(q.y for q in p) // len(p))
        for g in self.fp(ref).GraphicalItems():
            if g.GetLayer() == self.k.F_SilkS: g.Rotate(mid, self.k.EDA_ANGLE(180, self.k.DEGREES_T))
    def words(self, ref, a, b):
        """Two words beside the pads of a part change places."""
        t = {s: g for s, g in golden.words(self.k, self.fp(ref)) if s in (a, b)}; t[a].SetText(b); t[b].SetText(a)
    def open(self, ref, *layers):
        for p in self.fp(ref).Pads():
            ls = p.GetLayerSet()
            for l in layers: ls.RemoveLayer(l)
            p.SetLayerSet(ls)

class Files:
    """A copy of the files of one board, to be spoiled as text (or, for the board, with pcbnew)."""
    def __init__(self, base, tree): self.tree, self.ctx = tree, base.copy(tree); self.base = self.ctx.pcb[:-10]; self.dir = os.path.dirname(self.base); self.undo = lambda: None
    def text(self, name, old, new, count=1):
        """Replace in one file: a sheet's name, or .kicad_pro / .kicad_dru for the board's own."""
        f = self.base + name if name[0] == "." else os.path.join(self.dir, name); t = open(f, encoding="utf-8").read(); u = re.sub(old, new, t, count=count)
        if u == t: raise LookupError(f"'{old}' is not in {os.path.basename(f)}")
        open(f, "w", encoding="utf-8").write(u)
    def project(self, change):
        d = json.load(open(self.base + ".kicad_pro")); change(d); json.dump(d, open(self.base + ".kicad_pro", "w"), indent=2)
    def board(self, change):
        k, b = self.ctx.pcbnew, self.ctx.board; change(k, b); k.SaveBoard(self.base + ".kicad_pcb", b, True); self.ctx._board = None

def part(b, ref): return next(f for f in b.GetFootprints() if f.GetReference() == ref)
def pad(b, name): ref, num = name.split("."); return next(p for p in part(b, ref).Pads() if p.GetNumber() == num)
def tracks(b, net, layer=None): return sorted((t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and (layer is None or t.GetLayer() == layer)), key=lambda t: -t.GetLength())
def add_track(k, b, net, layer, width, *pts):
    for p, q in zip(pts, pts[1:]):
        t = k.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(k.FromMM(width)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)

def in_generator(change):
    """gen_kicad.py was changed after the last build: change({reference: part}, sheets), without a file being touched."""
    def plant(f):
        import gen_kicad as g; build = g.build
        def spoiled(): out = build(); change({c["ref"]: c for c in g.COMPONENTS}, g.SHEETS_BUILT); return out
        g.build = spoiled; f.undo = lambda: setattr(g, "build", build)
    return plant
def in_settings(name, change):
    """The same for a table of gen_kicad.py that is not part of the circuit."""
    def plant(f):
        import gen_kicad as g; was = getattr(g, name); new = change(copy.deepcopy(was))
        if new == was: raise LookupError(f"nothing to change in {name}")
        setattr(g, name, new); f.undo = lambda: setattr(g, name, was)
    return plant
def remark_over_part(_, sheets): q = sheets[0].parts[0]; sheets[0].note("a remark right across the first symbol of this sheet", q["x"] / 2.54 - 3, q["y"] / 2.54, 30)
def longest_away(k, b):
    t = tracks(b, "PA_OUT")[0]; b.Delete(t)
def short(k, b):
    t = tracks(b, "+17V", k.F_Cu)[0]; m, d = t.GetCenter(), k.FromMM(0.6); add_track(k, b, "VBIAS_T", k.F_Cu, 0.5, k.VECTOR2I(m.x - d, m.y - d), k.VECTOR2I(m.x + d, m.y + d))
def narrow(k, b):
    for t in tracks(b, "SPK_P"): t.SetWidth(k.FromMM(0.3))
def under_screw(k, b):
    h = next(f for f in b.GetFootprints() if f.GetReference() == "H1").GetPosition(); add_track(k, b, "GND", k.F_Cu, 0.5, k.VECTOR2I(h.x + k.FromMM(2.4), h.y), k.VECTOR2I(h.x + k.FromMM(6), h.y))
def clip_middle(k, b):
    p, q = (p.GetPosition() for f in b.GetFootprints() if f.GetReference() == "F1" for p in f.Pads() if p.GetNumber() == "1"); return k.VECTOR2I((p.x + q.x) // 2, (p.y + q.y) // 2)
def under_clip(k, b):
    v = k.PCB_VIA(b); m = clip_middle(k, b); v.SetPosition(k.VECTOR2I(m.x, m.y + k.FromMM(2.4))); v.SetDrill(k.FromMM(0.4)); v.SetWidth(k.FromMM(0.8)); v.SetNet(b.FindNet("GND")); b.Add(v)
def small_holes(k, b):
    for f in b.GetFootprints():
        for p in f.Pads() if f.GetReference() == "BR1" else (): p.SetDrillSize(k.VECTOR2I(k.FromMM(0.9), k.FromMM(0.9)))
def label_on_pad(k, b):
    f = next(f for f in b.GetFootprints() if f.GetReference() == "R_fb"); f.Reference().SetPosition(next(iter(f.Pads())).GetPosition())

# ================================================================= the faults
# (what is wrong, groups of rows that must notice it, how to plant it [, only on this board])
WIRING = [                                                              # schematic and board are both wrong, in the same way
    ("LM1875: + and - input exchanged (latches up)", "golden, by hand", lambda d: d.swap("IC_PA", "1", "2")),
    ("LM1875: output and supply pin exchanged", "golden, by hand", lambda d: d.swap("IC_PA", "4", "5")),
    ("tank driver: the op-amp's inputs exchanged", "golden, by hand", lambda d: d.swap("IC1", "2", "3")),
    ("tremolo: op-amp output on the +17 V rail", "golden, by hand", lambda d: d.net("IC2", "1", "+17V")),
    ("Q1: drain and gate exchanged", "golden, by hand", lambda d: d.swap("Q1", "1", "3")),
    ("bridge: + and ~ exchanged", "golden, by hand", lambda d: d.swap("BR1", "1", "2")),
    ("reservoir capacitor the wrong way round", "golden, by hand, values", lambda d: d.swap("C_main", "1", "2")),
    ("clamp diode D1 the wrong way round", "golden, by hand, values", lambda d: d.swap("D1", "1", "2")),
    ("clamp diode D2 straight across the supply", "golden, by hand, values", lambda d: (d.swap("D2", "1", "2"), d.net("D2", "2", "+33V5"))),
    ("bias divider returned to power ground", "golden, by hand", lambda d: d.net("R_unmute", "2", "PGND")),
    ("R_27V left out", "golden, by hand", lambda d: d.drop("R_27V")),
    ("the mute: gate and channel exchanged", "golden, by hand", lambda d: d.swap("Q_mute", "1", "3")),
    ("the transistor that ends the mute: base and emitter exchanged", "golden, by hand", lambda d: d.swap("Q_unmute", "1", "2")),
    ("the mute's gate hangs on the bias reference (25 V bang after 3 s)", "golden, by hand", lambda d: d.net("R_mute", "2", "PA_BREF")),
    ("the mains detector's diode pulls the bias up instead of down", "golden, by hand, values", lambda d: d.swap("D_ref", "1", "2")),
    ("the foot of the feedback on ground (10 V bang)", "golden, by hand, values", lambda d: d.net("C_gain", "2", "GND")),
    ("the MRB switch: gate and channel exchanged", "golden, by hand", lambda d: d.swap("Q_mrb", "1", "3")),
    ("the diode of the MRB switch turned round (the button does nothing)", "golden, by hand, values", lambda d: d.swap("D_mrb", "1", "2")),
    ("the coil of the MRB straight to ground, not through its capacitor (amplifies DC)", "golden, by hand", lambda d: d.net("L1", "2", "GND")),
    ("loudspeaker terminals exchanged", "golden, by hand", lambda d: d.swap("LS1", "1", "2")),
]
VALUES = [
    ("LM317 divider: R_reg2 ten times too big (about 30 V on 25 V parts)", "golden, values", lambda d: d.value("R_reg2", "15k")),
    ("power amplifier gain 2.3 (oscillates)", "golden, values", lambda d: d.value("R_fb", "22k")),
    ("first follower sees nearly the whole signal", "golden, values", lambda d: d.value("R_inb", "1M")),
    ("a mid-rail off the middle", "golden, values", lambda d: d.value("R_vbr1", "10k")),
    ("tone make-up gain 1.4", "golden, values", lambda d: d.value("R_mk1", "1.2k")),
    ("tremolo oscillator that never starts", "golden, values", lambda d: d.value("R_lfo_fb1", "4.7k")),
    ("MRB resonance an octave off", "golden, values", lambda d: d.value("L1", "250mH")),
    ("MRB boost ten times too strong", "golden, values", lambda d: d.value("R_mrb_f", "47k")),
    ("reservoir capacitor rated 25 V", "golden, values", lambda d: d.value("C_main", "6800uF/25V")),
    ("electrolytic without a rated voltage", "golden, values", lambda d: d.value("C_rec_byp", "10uF")),
    ("the foot of the feedback ten times too slow", "golden, values", lambda d: d.value("C_foot", "100uF/50V")),
    ("R_unmute 4.7k: the mute never lets go", "golden, values", lambda d: d.value("R_unmute", "4.7k")),
    ("R_unmute 47k: the mute lets go before the op-amps have settled", "golden, values", lambda d: d.value("R_unmute", "47k")),
    ("a needed part marked 'not fitted'", "golden", lambda d: d.unfit("R_fb")),
]
BOARD = [                                                               # the board differs from the schematic
    ("one pad on another net", "golden, by hand, parity", lambda d: d.net("R_fb", "2", "PA_BIAS", schematic=False)),
    ("a part missing", "golden, by hand, parity", lambda d: d.b.Delete(d.fp("C_byp1"))),
    ("a part too many", "golden, by hand, parity", lambda d: twin(d, "R_extra")),
    ("two footprints with one reference", "golden, parity", lambda d: twin(d, "R_fb")),
    ("another footprint", "golden, parity, packages", lambda d: d.fp("D1").SetFPID(d.k.LIB_ID("Diode_SMD", "D_SMB"))),
    ("another value", "golden, parity", lambda d: d.fp("R_gain").SetValue("100R")),
    ("'not fitted' on the board only", "golden, parity", lambda d: d.fp("R_fb").SetDNP(True)),
    ("the link to the symbol lost", "parity", lambda d: d.fp("R_fb").SetPath(d.k.KIID_PATH())),
]
def twin(d, ref):
    f = d.k.FOOTPRINT(d.fp("R_fb")); f.SetReference(ref); f.SetPosition(d.at(20, 20)); d.b.Add(f)
def npn_turned(d):
    d.exchange("Q_trem", ("1", "2") if d.ctx.profile == "smd" else ("1", "3")); f = d.fp("Q_trem"); f.Rotate(f.GetPosition(), d.k.EDA_ANGLE(180, d.k.DEGREES_T))
def drill(d, ref, mm):
    for p in d.fp(ref).Pads(): p.SetDrillSize(d.at(mm, mm))
def move(d, item, dx): p = item.GetPosition(); item.SetPosition(d.k.VECTOR2I(p.x + d.k.FromMM(dx), p.y))
PACKAGES = [
    ("LM1875 footprint in mirror image", "golden, packages", lambda d: d.exchange("IC_PA", ("1", "5"), ("2", "4"))),
    ("LM1875 leads not in two rows", "golden, packages", lambda d: [p.SetPosition(d.k.VECTOR2I(p.GetPosition().x, d.pads("IC_PA")["1"].GetPosition().y)) for p in d.fp("IC_PA").Pads()] if d.fp("IC_PA").GetOrientationDegrees() % 180 == 0
                                       else [p.SetPosition(d.k.VECTOR2I(d.pads("IC_PA")["1"].GetPosition().x, p.GetPosition().y)) for p in d.fp("IC_PA").Pads()]),
    ("bridge in mirror image: + and - exchanged", "golden, packages", lambda d: d.exchange("BR1", ("1", "4"), ("2", "3"))),
    ("LM317 in mirror image", "golden, packages", lambda d: d.exchange("U1", ("1", "3"))),
    ("IC1 (DIP-8) in mirror image", "golden, packages", lambda d: d.exchange("IC1", ("1", "8"), ("2", "7"), ("3", "6"), ("4", "5"))),
    ("Q1 (JFET) in mirror image", "golden, packages", lambda d: d.exchange("Q1", ("1", "2") if d.ctx.profile == "smd" else ("1", "3"))),
    ("Q_trem (NPN) in mirror image, turned by 180 degrees", "golden, packages", npn_turned),
    ("vactrol in mirror image", "golden, packages", lambda d: d.exchange("VTL1", ("1", "2"), ("3", "4"))),
    ("cathode bar of D1 at the anode", "golden, packages", lambda d: d.turn_drawing("D1")),
    ("cathode bar of D_mrb at the anode", "golden, packages", lambda d: d.turn_drawing("D_mrb")),
    ("plus sign of C_main at the minus pad", "golden, packages", lambda d: d.turn_drawing("C_main")),
    ("notch of IC3 at the other end", "golden, packages", lambda d: d.turn_drawing("IC3")),
    ("flat side of an LED at the anode", "golden, packages", lambda d: d.turn_drawing("LED_lim")),
    ("tab of the LM1875 on the wrong side", "golden, packages", lambda d: d.turn_drawing("IC_PA")),
    ("LM1875 holes 1.1 mm for 1.2 mm leads", "golden, packages", lambda d: drill(d, "IC_PA", 1.1)),
    ("bridge holes 0.6 mm", "golden, packages", lambda d: drill(d, "BR1", 0.6)),
    ("polarised part on a footprint without a drawing", "golden, packages", lambda d: d.library("D2", "D_MELF")),
    ("a part on the bottom side", "golden, packages", lambda d: d.fp("R_fb").Flip(d.fp("R_fb").GetPosition(), False)),
    ("wiring pads under solder mask", "golden, packages", lambda d: d.open("T1", d.k.F_Mask, d.k.B_Mask)),
    ("an SMD part without solder paste", "golden, packages", lambda d: d.open("R_fb", d.k.F_Paste), "smd"),
    ("a mounting hole missing", "golden, packages", lambda d: d.b.Delete(d.fp("H1"))),
    ("a mounting hole 1.5 mm off", "golden, packages", lambda d: move(d, d.fp("H1"), 1.5)),
    ("mounting holes 2.7 mm", "golden, packages", lambda d: drill(d, "H2", 2.7)),
    ("board 20 mm longer", "golden, packages", lambda d: longer(d)),
    ("LM317: its symbol calls pin 1 input and pin 3 ADJ", "packages", lambda d: d.names("U1", "1", "3")),
    ("solder mask 0.3 mm over every pad, set for the whole board", "packages", lambda d: setattr(d.b.GetDesignSettings(), "m_SolderMaskExpansion", d.k.FromMM(-0.3))),
    ("solder mask 0.4 mm over the pads of one part, set for its footprint", "packages", lambda d: d.fp("IC_PA").SetLocalSolderMaskMargin(d.k.FromMM(-0.4))),
    ("a fifth less solder paste, set for the whole board", "packages", lambda d: setattr(d.b.GetDesignSettings(), "m_SolderPasteMarginRatio", -0.1), "smd"),
    ("ground pads joined to the plane without thermal reliefs", "golden", lambda d: [z.SetPadConnection(d.k.ZONE_CONNECTION_FULL) for z in d.b.Zones() if not z.GetIsRuleArea()]),
    ("a ground plane missing", "golden", lambda d: d.b.Delete(next(z for z in d.b.Zones() if not z.GetIsRuleArea()))),
    ("board 1.0 mm thick", "golden", lambda d: d.b.GetDesignSettings().SetBoardThickness(d.k.FromMM(1.0))),
]
def longer(d):
    x1 = max(q.x for e in d.b.GetDrawings() if e.GetLayer() == d.k.Edge_Cuts for q in (e.GetStart(), e.GetEnd()))
    for e in d.b.GetDrawings():
        if e.GetLayer() == d.k.Edge_Cuts:
            for get, put in ((e.GetStart, e.SetStart), (e.GetEnd, e.SetEnd)):
                if get().x == x1: put(d.k.VECTOR2I(x1 + d.k.FromMM(20), get().y))
def labels(d, a, b):
    """Two parts' references change places: the wrong capacitor goes into the hole."""
    a, b = d.fp(a).Reference(), d.fp(b).Reference(); p, q = a.GetPosition(), b.GetPosition(); a.SetPosition(q); b.SetPosition(p)
def gone(d, ref, word):
    for t, g in golden.words(d.k, d.fp(ref)):
        if word in t: g.SetVisible(False)
WORDS = [
    ("T1: words CT and AC exchanged (64 V on 50 V parts)", "golden, by hand", lambda d: d.words("T1", "CT", "AC")),
    ("LS1: + and - exchanged", "golden, by hand", lambda d: d.words("LS1", "+", "-")),
    ("J_IN1: tip and sleeve exchanged", "golden, by hand", lambda d: d.words("J_IN1", "T", "S")),
    ("REV1: IN and OUT exchanged", "golden, by hand", lambda d: d.words("REV1", "IN", "OUT")),
    ("POT_VOL: the ends exchanged (works backwards)", "golden, by hand", lambda d: d.words("POT_VOL", "CW", "CCW")),
    ("FS1: REV and TRM exchanged", "golden, by hand", lambda d: d.words("FS1", "REV", "TRM")),
    ("a test point with another rail's name", "golden, by hand", lambda d: d.value("TP_17V", "VREG")),
    ("fuse rating not printed", "golden, silkscreen", lambda d: gone(d, "F1", "T1.6A")),
    ("no warning at the link for transformers without centre tap", "golden, silkscreen", lambda d: gone(d, "JP_BR", "CENTRE")),
    ("a reference not printed", "silkscreen", lambda d: d.fp("R_fb").Reference().SetVisible(False)),
    ("a reference too small to print", "silkscreen", lambda d: d.fp("R_fb").Reference().SetTextSize(d.at(0.8, 0.8))),
] + ([("references of C_main and C_out exchanged", "silkscreen", lambda d: labels(d, "C_main", "C_out"))] if hasattr(gen_pcb, "label_problems") else [])
WIRE = r"\(wire \(pts .*\n"
SHEETS = [                                                              # faults in the drawing itself: KiCad's ERC, and the netlist against everything else
    ("a signal's label local on one sheet: one name, two nets", "ERC", lambda f: f.text("power_amp.kicad_sch", r'\(global_label "PA_IN" \(shape [a-z_]+\)', '(label "PA_IN"')),
    ("a supply symbol misspelt on one sheet: its op-amp has no supply", "ERC, golden, by hand, parity", lambda f: f.text("tremolo.kicad_sch", r'\(name "\+17V"', '(name "+17"')),      # (KiCad goes by the symbol's pin; its visible value is only a text)
    ("a label misspelt", "golden, by hand, parity", lambda f: f.text("power_amp.kicad_sch", r'label "PA_INV"', 'label "PA_1NV"')),
    ("a wire missing", "ERC, golden, by hand, parity", lambda f: f.text("power_amp.kicad_sch", WIRE, "\n")),
    ("two symbols with one reference", "ERC, golden, by hand, parity", lambda f: (f.text("power_amp.kicad_sch", r'\(property "Reference" "R_gain"', '(property "Reference" "R_fb"'), f.text("power_amp.kicad_sch", r'\(reference "R_gain"\)', '(reference "R_fb")'))),
    ("an op-amp's output tied to the supply", "ERC, golden, by hand, parity", lambda f: f.text("tremolo.kicad_sch", r'label "LFO_OUT"', 'label "+17V"', 0)),
    ("Class-A sheet: a wire missing", "ERC", lambda f: f.text(os.path.join(f.tree, "kicad", "power_amp_classa.kicad_sch"), WIRE, "\n")),
    ("the generator's list of parts: a net with a single pin", "ERC, parity", in_generator(lambda C, _: C["R_fb"]["nets"].update({"1": "PA_1NV"}))),
    ("another value in the generator, the board not built again", "parity", in_generator(lambda C, _: C["R_gain"].update(value="4.7k"))),
    ("the generator writes a remark over a part", "ERC", in_generator(remark_over_part)),
    ("a net put into another class in the generator, the board not built again", "parity", in_settings("NET_CLASSES", lambda c: {**c, "HighCurrent": c["HighCurrent"].replace(" PA_OUT", "")})),
    ("a clearance changed in the generator, the board not built again", "parity", in_settings("SMD_RULES", lambda r: {**r, "hc_to_signal": 1.5}), "smd"),
    ("another sentence in the generator, the sheets not written again", "parity", in_generator(lambda _, sheets: sheets[0].notes[-1].update(text="something else"))),
    ("a voltage beside a test point changed on the sheet alone", "parity", lambda f: f.text("preamp.kicad_sch", r"12\.0 V", "1.2 V")),
]
def severity(*tests): return lambda f: f.project(lambda d: d["board"]["design_settings"]["rule_severities"].update({t: "ignore" for t in tests}))
PROJECT = [
    ("DRC: shorts and open links switched off", "golden, DRC", severity("shorting_items", "clearance", "unconnected_items")),
    ("DRC: a finding excluded", "golden, DRC", lambda f: f.project(lambda d: d["board"]["design_settings"].update(drc_exclusions=["clearance|1000|1000|a|b"]))),
    ("ERC: a finding excluded", "golden, DRC", lambda f: f.project(lambda d: d["erc"].update(erc_exclusions=["pin_to_pin|1000|1000|a|b"]))),
    ("net classes no longer assigned", "golden, DRC", lambda f: f.project(lambda d: d["net_settings"].update(netclass_patterns=[], netclass_assignments=None))),
    ("holes allowed 0.2 mm apart", "golden, JLCPCB limits", lambda f: f.project(lambda d: d["board"]["design_settings"]["rules"].update(min_hole_to_hole=0.2))),
    ("the net class for high currents half as wide", "golden", lambda f: f.project(lambda d: [c.update(track_width=c["track_width"] / 2) for c in d["net_settings"]["classes"] if c["name"] == "HighCurrent"])),
]
RULES = [
    ("custom rules: last bracket missing (KiCad then drops them all)", "golden, DRC", lambda f: f.text(".kicad_dru", r"\)\s*\Z", "\n")),
    ("custom rules: an unknown word (the same)", "golden, DRC", lambda f: f.text(".kicad_dru", r"\(condition ", "(conditon ")),
    ("custom rules: a property misspelt (that rule is dead)", "golden, DRC", lambda f: f.text(".kicad_dru", r"A\.NetClass", "A.NetClas")),
    ("custom rules: a limit halved", "golden", lambda f: f.text(".kicad_dru", r"min 0\.4mm", "min 0.2mm") if f.dir.endswith("smd") else f.text(".kicad_dru", r"min ([\d.]+)mm", "min 0.1mm")),
    ("custom rules: silkscreen rule removed", "golden, JLCPCB limits", lambda f: f.text(".kicad_dru", r"(?s)\(rule silk_to_pad.*?\n(?=\(rule|\Z)", "")),
]
COPPER = [
    ("a track of the output missing", "DRC", lambda f: f.board(longest_away)),
    ("a short between two nets", "DRC", lambda f: f.board(short)),
    ("ground copper under a mounting screw", "DRC", lambda f: f.board(under_screw)),
    ("a ground via under a fuse clip", "DRC", lambda f: f.board(under_clip)),
    ("bridge holes on the board not those of its library", "DRC", lambda f: f.board(small_holes)),
    ("loudspeaker tracks 0.3 mm wide", "DRC", lambda f: f.board(narrow)),
    ("a reference printed over a pad", "DRC", lambda f: f.board(label_on_pad)),
    ("another value on the board, by KiCad's own comparison", "parity", lambda f: f.board(lambda k, b: part(b, "R_fb").SetValue("100k"))),
]

# ---- faults that only the layout, order and SPICE rows see. A run of those rows takes up to a minute, so several faults that do not touch
# each other go into one copy of the repository: the modules that are run there, then (what, group, words in the row that must fail (or
# several: one row each), how [, board])
Edit = collections.namedtuple("Edit", "path change")                      # change(text of the file) -> new text
Zip = collections.namedtuple("Zip", "change")                             # change([[name, bytes], ...]) of the Gerber zip
Tree = collections.namedtuple("Tree", "change")                           # change(folder of the copy)
def corner(k, b):
    """mm from the upper left corner of the board"""
    x, y = min(q.x for e in b.GetDrawings() if e.GetLayer() == k.Edge_Cuts for q in (e.GetStart(), e.GetEnd())), min(q.y for e in b.GetDrawings() if e.GetLayer() == k.Edge_Cuts for q in (e.GetStart(), e.GetEnd()))
    return lambda dx, dy: k.VECTOR2I(x + k.FromMM(dx), y + k.FromMM(dy))
def aside(k, p, dx, dy): return k.VECTOR2I(p.x + k.FromMM(dx), p.y + k.FromMM(dy))
def ring(k, b):
    t = tracks(b, "PGND")[0]; s, e = t.GetStart(), t.GetEnd(); l = math.hypot(e.x - s.x, e.y - s.y); n = k.VECTOR2I(int(-(e.y - s.y) / l * k.FromMM(4)), int((e.x - s.x) / l * k.FromMM(4)))
    add_track(k, b, "PGND", t.GetLayer(), 1.0, s, s + n, e + n, e)
def centre_tap(k, b):
    """The run that carries the charging pulses back to the transformer (2.5 mm, the widest on the board)."""
    for t in tracks(b, "PGND"):
        if t.GetWidth() > k.FromMM(2.0): t.SetWidth(k.FromMM(0.3))
def clip_land(k, b):
    """The rule areas under the fuse clips are gone, and a ground track runs there: KiCad's DRC has no objection."""
    for z in [z for z in b.Zones() if z.GetIsRuleArea() and "_F1_" in z.GetZoneName()]: b.Delete(z)
    m, d = clip_middle(k, b), k.FromMM(2.4); add_track(k, b, "GND", k.F_Cu, 0.5, k.VECTOR2I(m.x - d, m.y + d), k.VECTOR2I(m.x + d, m.y + d))
def off_centre(k, b):
    p = next(p for f in b.GetFootprints() if f.GetReference() == "R_g1" for p in f.Pads()).GetPosition(); aside = k.VECTOR2I(p.x + k.FromMM(0.2), p.y)
    for t in tracks(b, "Q1G"):
        if t.GetStart() == p: t.SetStart(aside); return
        if t.GetEnd() == p: t.SetEnd(aside); return
    raise LookupError("no track ends on R_g1")
def on_plane(k, b): tracks(b, "TONE_OUT")[0].SetLayer(k.In1_Cu)
def blind(k, b):
    """Any via but those of the grounds: which nets have one depends on the routing."""
    v = next(t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() not in ("GND", "PGND")); v.SetViaType(k.VIATYPE_BLIND_BURIED); v.SetLayerPair(k.F_Cu, k.In2_Cu)
def across_feedback(k, b):
    for f in b.GetFootprints():
        if f.GetReference() == "C_byp5":
            for p, n in zip(f.Pads(), ("PA_INV", "PA_OUT")): p.SetNet(b.FindNet(n))
def beside_return(k, b):
    """A track of the tank's drive (3 V rms) 0.2 mm beside each longer track of its return (a few millivolts)."""
    for t in tracks(b, "TANK_OUT") + tracks(b, "RF2") + tracks(b, "QRG"):
        s, e = t.GetStart(), t.GetEnd(); l = math.hypot(e.x - s.x, e.y - s.y)
        if l > k.FromMM(2): d = t.GetWidth() / 2 + k.FromMM(0.35); n = k.VECTOR2I(int(-(e.y - s.y) / l * d), int((e.x - s.x) / l * d)); add_track(k, b, "TKDRV", t.GetLayer(), 0.3, s + n, e + n)
def onto(*ends): return lambda k, b: [pad(b, p).SetNet(b.FindNet(n)) for p, n in ends]
def without(ref): return lambda k, b: b.Delete(part(b, ref))
def valued(ref, text): return lambda k, b: part(b, ref).SetValue(text)
def thin(net, mm): return lambda k, b: [t.SetWidth(k.FromMM(mm)) for t in tracks(b, net)]
def plane_on_pgnd(k, b): [z.SetNet(b.FindNet("PGND")) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(k.In1_Cu)]
def stranger(k, b): f = k.Cast_to_FOOTPRINT(part(b, "R_e").Duplicate()); f.SetReference("X_new"); f.SetValue("thing"); b.Add(f)
def copper_inside(k, b): pad(b, "C_main.1").SetRemoveUnconnected(False)
def through_the_star(k, b):
    """The charging pulses no longer have copper of their own: they pass the loudspeaker's return on their way to the reservoir."""
    for t in [t for t in tracks(b, "PGND") if t.GetWidth() > k.FromMM(1.9)]: b.Delete(t)
    add_track(k, b, "PGND", k.F_Cu, 2.0, *(pad(b, p).GetPosition() for p in ("T1.2", "R_spk_rtn.2", "C_main.2")))
def round_about(k, b):
    for t in tracks(b, "ZOB"): b.Delete(t)
    p, q = (pad(b, n).GetPosition() for n in ("R_zobel.2", "C_zobel.1")); add_track(k, b, "ZOB", k.F_Cu, 0.5, p, aside(k, p, 0, 16), aside(k, q, 0, 16), q)
def at_the_edge(k, b): o = corner(k, b); add_track(k, b, "GND", k.F_Cu, 0.4, o(0.4, 30), o(0.4, 50))
def over_the_pour(k, b): o = corner(k, b); add_track(k, b, "+17V", k.F_Cu, 0.5, o(20, 60), o(40, 60))
def beside(one, other, y):
    """30 mm of two nets side by side, 0.6 mm from centre to centre."""
    def plant(k, b): o = corner(k, b); add_track(k, b, one, k.F_Cu, 0.3, o(10, y), o(40, y)); add_track(k, b, other, k.F_Cu, 0.3, o(10, y + 0.6), o(40, y + 0.6))
    return plant
def pulses_on_signal_ground(k, b):
    """The transformer's centre tap is on the signal ground, the reservoir's minus is not: the way back leads through the planes and R_gnd."""
    at = pad(b, "T1.2").GetPosition(); pad(b, "T1.2").SetNet(b.FindNet("GND"))
    for t in [t for t in tracks(b, "PGND") if at in (t.GetStart(), t.GetEnd())]: b.Delete(t)
def ground_vias(b, where): return [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and where(t.GetPosition())]
def few_vias(k, b):
    o = corner(k, b); p, q = o(35, 25), o(130, 80)
    for v in ground_vias(b, lambda v: p.x < v.x < q.x and p.y < v.y < q.y): b.Delete(v)
def surface_pad(k, b): p = pad(b, "C_byp4.2"); p.SetAttribute(k.PAD_ATTRIB_SMD); p.SetDrillSize(k.VECTOR2I(0, 0)); p.SetLayerSet(k.PAD.SMDMask())
def open_fence(k, b):
    o = corner(k, b); p, q = o(40, 95), o(95, 200)
    for v in ground_vias(b, lambda v: p.x < v.x < q.x and p.y < v.y): b.Delete(v)
def slot(layer, x0, y0, x1, y1):
    """An opening in the finished copper of a plane."""
    def plant(k, b):
        o, l = corner(k, b), getattr(k, layer); z = next(z for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l)); cut = k.SHAPE_POLY_SET(); cut.NewOutline()
        for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): cut.Append(o(*q))
        rest = k.SHAPE_POLY_SET(z.GetFilledPolysList(l)); rest.BooleanSubtract(cut, k.SHAPE_POLY_SET.PM_FAST); rest.Fracture(k.SHAPE_POLY_SET.PM_FAST); z.SetFilledPolysList(l, rest)
    return plant
def fat(net, *pts): return lambda k, b: add_track(k, b, net, k.F_Cu, 3.0, *(corner(k, b)(*q) for q in pts))
def pads_aside(k, b): [p.SetPosition(aside(k, p.GetPosition(), 0.3, 0)) for p in part(b, "R_drvbias").Pads()]
def onto_other_line(t):
    """R_fb (220k) moves to the end of the next resistor line's list of references."""
    t = re.sub(r"(,|\")R_fb(?=[,\"])", lambda m: '"' if m[1] == '"' else "", t, count=1).replace('",,', '",'); return re.sub(r'"(R_[^"]*)"(?=[^\n]*0805)', r'"\1,R_fb"', t, count=1)
def half_turn(t): return re.sub(r"(?m)^(D1,(?:[^,\n]*,)+?)(\d+(?:\.\d+)?)$", lambda m: f"{m[1]}{(float(m[2]) + 180) % 360:g}", t)
def r_j3(t): i = t.index('(property "Reference" "R_j3"'); j = t.index('(property "Value" "', i) + 19; return t[:j] + "33k" + t[t.index('"', j):]
def off_the_list(t): return re.sub(r",R_fb\b|\bR_fb,", "", t, count=1)
def exchanged(a, b): return lambda t: t.replace(a, "\0").replace(b, a).replace("\0", b)
def file_of(z, end): return next(f for f in z if f[0].endswith("-" + end))
def mask_closed(z): f = file_of(z, "F_Mask.gts"); f[1] = re.sub(rb"(?m)^X-?\d+Y-?\d+D03\*\n", b"", f[1], count=3)
def smaller_drill(z): f = file_of(z, "PTH.drl"); f[1] = re.sub(rb"(?m)^T1C[\d.]+$", b"T1C0.300", f[1])
def layers_exchanged(z): f, g = file_of(z, "In1_Cu.g2"), file_of(z, "In2_Cu.g3"); f[1], g[1] = g[1], f[1]
def stripe(z): f = file_of(z, "F_Cu.gtl"); a = re.search(rb"%ADD(\d+)C,", f[1])[1]; f[1] = f[1].replace(b"M02*", b"D" + a + b"*\nX5000000Y-50000000D02*\nX150000000Y-50000000D01*\nM02*")
def names_missing(z): f = file_of(z, "F_Silkscreen.gto"); f[1] = b"\n".join(f[1].split(b"\n")[:400]) + b"\nM02*\n"
def layer_twice(z): f = file_of(z, "In1_Cu.g2"); z.append(["again-In1_Cu.g2", f[1]])
def another_number(tree):
    """The first number in the documents that links to a simulation result, one digit in front."""
    for d, _, fs in sorted(os.walk(tree)):
        for f in sorted(fs):
            if f.endswith(".md"):
                p = os.path.join(d, f); t = open(p, encoding="utf-8").read()
                for m in spice_checks.QUOTE.finditer(t):
                    if "/results/" in m[2]: i = re.search(r"\d", m[1]).start() + m.start(1); open(p, "w", encoding="utf-8").write(t[:i] + "7" + t[i:]); return
    raise LookupError("no document links to a simulation result")
LAYOUT, ORDER, DECKS = "layout", "order package", "SPICE"
HAND = "kicad/gen/hand_parts.py"; BOM, CPL = "production/smd/bom-jlcpcb.csv", "production/smd/cambridge_reverb_smd-cpl.csv"
TREES = [
    ((LAYOUT, ORDER, DECKS), [
        ("a second PGND track closes a ring", "ground loops", "closed", ring), ("a capacitor across the LM1875's feedback resistor", "grounding", "feedback path", across_feedback),
        ("a track end 0.2 mm off its pad's centre", "offsets", "track end", off_centre), ("a signal track on the ground plane", "RF rules", "tracks on the planes", on_plane),
        ("BOM: R_fb on another resistor's line", "order package", "wrong part in the BOM", Edit(BOM, onto_other_line), "smd"),
        ("Gerber files of another state of the board", "order package", ("the zip is NOT", "older than the board"), None), ("R_j3 changed in the schematic, the simulation keeps the old value", "SPICE", "R_j3", Edit("{dir}/tone_stack.kicad_sch", r_j3)),
        ("a deck in which the grid leak R_g1 hangs on the drain", "SPICE", "differences between decks and schematic", Edit("spice/dc_preamp_jfet.cir", lambda t: t.replace("\nR_g1 Q1G 0", "\nR_g1 Q1D 0"))),
        ("a number in a document that the simulation does not give", "SPICE", "do not stand there", Tree(another_number))]),
    ((LAYOUT, ORDER), [
        ("the centre tap's return 0.3 mm wide", "ground loops", ("reservoir charging", "narrowest copper"), centre_tap), ("ground copper under a fuse clip, its rule areas gone", "ground loops", "fuse clips", clip_land), ("a blind via", "RF rules", "blind", blind),
        ("tank drive close beside the tank's return", "crosstalk", "passes the springs", beside_return), ("placement file: D1 turned by 180 degrees", "order package", "turned wrong", Edit(CPL, half_turn), "smd"),
        ("shopping list: the reservoir capacitor as a 25 V part", "parts lists", "C_main", Edit("bom/bom{tail}.csv", lambda t: t.replace("50PK4700MEFC18X40", "25PK4700MEFC18X40"))),
        ("BOM: a line says 100k, its part and number are 10k", "order package", "the line says", Edit(BOM, lambda t: t.replace("\n10k ", "\n100k ", 1)), "smd"), ("the zip holds a layer twice", "order package", "twice in the zip", Zip(layer_twice)),
        ("no part on file for the op-amp IC3", "real parts", "nothing for", Edit(HAND, lambda t: t.replace('P("IC3", "Quad', 'P("IC9", "Quad'))),
        ("no ground vias in the middle of the board", "RF rules", "stitching", few_vias), ("... nor at the ground pads there", "RF rules", "without a ground via", None, "smd"), ("... nor at a ground pad without a hole", "RF rules", "without a ground via", surface_pad, "tht")]),
    ((LAYOUT,), [
        ("a capacitor between signal ground and power ground", "grounding", "are three nets", onto(("C_mrb_450.1", "GND"), ("C_mrb_450.2", "PGND"))), ("the clamp diode returned to signal ground", "grounding", "not on power ground: .*D2", onto(("D2.2", "GND"))),
        ("the inner plane on power ground", "grounding", "zones on: ", plane_on_pgnd), ("the tank's input shield straight on ground", "grounding", "reverb tank", onto(("REV1.2", "GND"))), ("... it closes a loop through both cables", "ground loops", "cable shields", None),
        ("a part the circuit model does not know", "grounding", "does not know: ", stranger), ("the LM1875's input biased from +33V5 itself", "grounding", "all supply hum", onto(("R_bias3.1", "+33V5"))), ("... the mistakes no longer stand out from the rest", "ground loops", "wiring mistakes", None),
        ("a pad with unused copper on the inner layers", "RF rules", "unused copper", copper_inside), ("no gate leak at Q1", "offsets", "no DC path", without("R_g1")), ("C_mixfb left out", "RF rules", "reverb mixer", without("C_mixfb"))]),
    ((LAYOUT,), [
        ("the loudspeaker's return 0.1 mm wide", "grounding", "fed back", thin("SPK_N", 0.1)), ("... and its resistance", "ground loops", "loudspeaker current, round", None), ("copper beside a mounting hole", "ground loops", "mounting holes", under_screw),
        ("the charging pulses pass the loudspeaker's return", "ground loops", "star at the reservoir: .*mohm of it also under", through_the_star), ("16 mm of detour to the Zobel capacitor", "ground loops", "along the copper from pad to pad", round_about),
        ("input jack 2 missing", "ground loops", "jack sleeves", without("J_IN2")), ("+17 V tracks 0.07 mm wide", "offsets", "voltage lost", thin("+17V", 0.07)), ("a track 0.2 mm from the edge", "RF rules", "board edge", at_the_edge),
        ("a track laid across the finished pour", "RF rules", "top pour", over_the_pour), ("the LM1875's output beside the guitar input", "crosstalk", ("as assembled", "with C_s1 / C_s2", "output and the loudspeaker beside"), beside("PA_OUT", "GUITAR_IN", 40))]),
    ((LAYOUT,), [
        ("the charging pulses run over the signal ground", "grounding", "hum from currents in the ground copper", pulses_on_signal_ground), ("the fence of vias open along one side", "RF rules", "perimeter fence", open_fence), ("an opening of 20 mm in the inner plane", "RF rules", "In1.Cu plane", slot("In1_Cu", 60, 30, 80, 32)), ("the plane at the bottom cut in two", "RF rules", "B.Cu plane", slot("B_Cu", -5, 45, 300, 46)),
        ("the guitar input 3 mm wide over 160 mm", "RF rules", "capacitance of all traces", fat("GUITAR_IN", (10, 20), (90, 20), (90, 26), (10, 26))), ("the LM1875's pin 2 on 40 mm of 3 mm track", "RF rules", "LM1875 pin 2", fat("PA_INV", (100, 30), (100, 70))),
        ("a secondary wire beside the guitar input", "crosstalk", "transformer secondary", beside("AC1", "GUITAR_IN", 40)), ("the tremolo oscillator beside the gate of Q1", "crosstalk", "tremolo oscillator", beside("LFO_OUT", "Q1G", 50)),
        ("the LM1875's output beside its pin 2", "crosstalk", "beside its pin 2", beside("PA_OUT", "PA_INV", 60)), ("the pads of an SMD part 0.3 mm beside its origin", "offsets", "origin of all", pads_aside, "smd")]),
    ((ORDER,), [
        ("a part that has to stay empty is fitted", "parts lists", "stay empty", lambda k, b: part(b, "C_s1").SetDNP(False)), ("the Digi-Key numbers of IC1 and IC3 exchanged", "parts lists", "order numbers", Edit(HAND, exchanged("296-14997-5-ND", "296-12948-5-ND"))),
        ("a part of the Class-A study on the shopping list", "parts lists", "Class-A study", Edit("bom/bom{tail}.csv", lambda t: t + "U_ccs,LM317,TO-220,buy,LM317T\n")),
        ("a bridge with 5.08 mm lead pitch", "real parts", "do not reach", Edit(HAND, lambda t: t.replace("pins=line(4, 3.81)", "pins=line(4, 5.08)"))),
        ("an LM317 with leads 1.4 mm wide", "real parts", "does not go through", Edit(HAND, lambda t: t.replace("pins=line(3, 2.55), lead=(0.75,", "pins=line(3, 2.55), lead=(1.4,"))), ("a reservoir capacitor 30 mm in diameter", "real parts", "too close", Edit(HAND, lambda t: t.replace("**can(18.5, 42.0,", "**can(30, 42.0,"))),
        ("BOM: R_fb forgotten", "order package", "BOM and board", Edit(BOM, off_the_list), "smd"), ("placement file: R_fb forgotten", "order package", "placement file: only there", Edit(CPL, lambda t: re.sub(r"(?m)^R_fb,.*\n", "", t)), "smd"),
        ("placement file: C101 1 mm beside its place", "order package", "off centre", Edit(CPL, lambda t: re.sub(r"(?m)^(C101,)([\d.]+)", lambda m: f"{m[1]}{float(m[2]) + 1:.4f}", t)), "smd"), ("one of the three fiducials missing", "order package", "fiducials", without("FID3"), "smd"),
        ("1k and 10k: LCSC numbers exchanged, table and BOM alike", "order package", "in JLCPCB's catalogue", Edit(BOM, exchanged("C17513", "C17414")), "smd"), ("... (the table)", "order package", "wrong part in the BOM", Edit("kicad/gen/jlc_parts.py", exchanged("C17513", "C17414")), "smd"),
        ("Gerber: three pads under solder mask", "order package", "not in F_Mask", Zip(mask_closed)), ("Gerber: via holes 0.3 mm", "order package", "drill files and outline", Zip(smaller_drill)), ("Gerber: the two inner layers exchanged", "order package", "are not in its file", Zip(layers_exchanged)),
        ("Gerber: a stripe of copper across the board", "order package", "are one piece of copper", Zip(stripe)),
        ("README: the order options of a thinner board with other inner layers and a stack-up of nearly the same name", "order package", "order options .*PCB Thickness.*Layer Stackup.*Layer Sequence",
         Edit("production/{profile}/README.md", lambda t: t.replace("| 1.6 mm |", "| 0.8 mm |").replace("**JLC04161H-7628**", "**JLC04161H-7628A**").replace("L2 = `In1_Cu`, L3 = `In2_Cu`", "L2 = `In2_Cu`, L3 = `In1_Cu`"))),
        ("a parts list for JLCPCB in the folder of the board they do not assemble", "order package", r"does not belong there: \['bom-jlcpcb.csv'\] \(move that out", Tree(lambda tree: shutil.copy(os.path.join(tree, "bom", "bom.csv"), os.path.join(tree, "production", "tht", "bom-jlcpcb.csv"))), "tht"),
        ("Gerber: no part names", "order package", "no name on the silkscreen", Zip(names_missing))]),
]

# ================================================================= running them
FAST = [c for c in verify.CHECKS if c[1].__name__ in ("check_golden", "check_by_hand", "check_parity", "check_packages", "check_openings", "check_values", "check_electrolytics", "check_silk", "check_jlc")]
def pick(*names): return [c for c in verify.CHECKS if c[1].__name__ in names]
class Seen:
    """Which rows have been red. A row is known by its check (two modules have a check_jlc) and its place among the rows of that check; the first run of a check is one
    without a fault. A run with another number of rows (a check that gave up early) proves nothing about single rows, nor does a check that stopped."""
    def __init__(self): self.rows, self.red = {}, set()
    def take(self, check, new):
        first = self.rows.setdefault(check, [f"{g}: {t}" for g, _, t in new])
        if len(new) == len(first): self.red.update((check, i) for i, (_, ok, t) in enumerate(new) if not ok and not t.startswith("the check "))
    def never(self): return [f"{check}, row {i + 1}: {t[:150]}" for check, r in self.rows.items() for i, t in enumerate(r) if (check, i) not in self.red]
SEEN = Seen()
def rows(ctx, checks):
    """The rows of these checks, without printing them."""
    rep = Report()
    with contextlib.redirect_stdout(io.StringIO()):
        for group, check in checks: n = len(rep.rows); rep.guard(group, check, rep, ctx); SEEN.take(f"{group}: {check.__name__}", rep.rows[n:])
    return rep.rows
def red(rs, but=()): return [(g, t) for g, ok, t in rs if not ok and (g, t) not in but]

class Score:
    def __init__(self): self.n, self.bad, self.red = 0, 0, set()
    def head(self, text): print(f"\n{text}", flush=True)
    def unspoiled(self, clean):
        """The rows that are red before a fault is planted."""
        for g, t in clean:
            if (g, t) not in self.red: print(f"  RED WITHOUT ANY FAULT  {g}: {t[:200]}", flush=True)
        self.red.update(clean); return clean
    def note(self, what, must, failed, detail=""):
        """One fault: `must` = groups that have to see it, `failed` = groups that did."""
        blind = [m for m in must if m not in failed]; self.n += 1; self.bad += bool(blind)
        print(f"  {'caught ' if not blind else 'ESCAPED'}  {what:66.66s} {', '.join(dict.fromkeys(failed)) or 'nothing failed'}" + (f"   NOT SEEN BY: {', '.join(blind)}  {detail}" if blind else ""), flush=True)

def tried(plant, *to):
    """Plant a fault; "" or why that was not possible (a part or a text that is no longer there): then the fault counts as escaped."""
    try: plant(*to); return ""
    except Exception as e: return f"COULD NOT BE PLANTED: {type(e).__name__}: {e}"

def in_memory(score, base, clean):
    for title, faults in (("wiring: schematic and board wrong in the same way", WIRING), ("values and ratings", VALUES), ("the board differs from the schematic", BOARD),
                          ("packages, holes and marks", PACKAGES), ("words on the board", WORDS)):
        score.head(title)
        for what, must, plant, *only in faults:
            if only and only[0] != base.profile: continue
            d = Design(base); why = tried(plant, d)
            score.note(what, must.split(", "), [] if why else [g for g, _ in red(rows(d.ctx, FAST + (pick("check_labels") if faults is WORDS else [])), clean)], why)

def in_files(score, base, tmp):
    keep, serial = verify.ROOT, itertools.count()
    def fresh(): f = Files(base, os.path.join(tmp, f"files{next(serial)}")); verify.ROOT = f.tree; return f
    def check(f, checks, but=()): r = red(rows(f.ctx, checks), but); f.undo(); shutil.rmtree(f.tree); return r
    try:
        for title, faults, checks in (("the drawing", SHEETS, pick("check_erc", "check_drawings", "check_golden", "check_by_hand", "check_parity", "check_source")), ("the project file", PROJECT, pick("check_drc", "check_golden", "check_jlc")),
                                      ("the file of custom rules", RULES, pick("check_rules", "check_golden", "check_jlc")), ("copper", COPPER, pick("check_drc", "check_left_out"))):
            score.head(title); clean = score.unspoiled(check(fresh(), checks))
            for what, must, plant, *only in faults:
                if only and only[0] != base.profile: continue
                f = fresh(); why = tried(plant, f); score.note(what, must.split(", "), [] if why else [g for g, _ in check(f, checks, clean)], why)
    finally: verify.ROOT = keep

RUN = """import json, sys; sys.path.insert(0, "kicad/gen"); import gate, verify
class Report(gate.Report):
    said = []
    def guard(self, group, check, *a, **kw):
        n = len(self.rows); super().guard(group, check, *a, **kw); self.said.append((group, getattr(check, "__name__", ""), self.rows[n:]))
rep = Report(); rep.ctx = gate.Context(sys.argv[1], spice=False)
for group, module in verify.MODULES:
    if group in sys.argv[2:]: verify.guarded(rep, module, group)
json.dump([rep.rows, [(f"{g}: {c}", r) for g, c, r in rep.said if c.startswith("check_")]], open("rows.json", "w"))"""
def whole(profile, tree, modules):
    r = subprocess.run([sys.executable, "-B", "-c", RUN, profile, *modules], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); f = os.path.join(tree, "rows.json")
    if not os.path.exists(f): raise RuntimeError(r.stdout[-600:])
    got = json.load(open(f)); shutil.rmtree(tree); return got
def spoil_zip(tree, change):
    d = os.path.join(tree, "production"); f, = [os.path.join(r, n) for r, _, fs in os.walk(d) for n in fs if n.endswith(".zip")]
    z = [[n, zipfile.ZipFile(f).read(n)] for n in zipfile.ZipFile(f).namelist()]; was = copy.deepcopy(z); change(z)
    if z == was: raise LookupError("nothing to change in the zip")
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as new: [new.writestr(n, data) for n, data in z]
def in_trees(score, base, tmp):
    p, tail = PROF[base.profile], "-smd" if base.profile == "smd" else ""
    def copy_tree(name):
        other = "tht" if base.profile == "smd" else "smd"
        return shutil.copytree(ROOT, os.path.join(tmp, name), ignore=lambda d, fs: {f for f in fs if f in (".git", "datasheets", "photos", "routing", "__pycache__") or f.endswith((".part", ".jar")) or d.endswith("production") and f == other})
    def plant(tree, how, b):
        if isinstance(how, Edit):
            f = os.path.join(tree, how.path.format(dir=p["dir"], tail=tail, profile=base.profile)); t = open(f, encoding="utf-8", newline="").read(); u = how.change(t)
            if u == t: raise LookupError(f"nothing to change in {how.path}")
            open(f, "w", encoding="utf-8", newline="").write(u)
        elif isinstance(how, Zip): spoil_zip(tree, how.change)
        elif isinstance(how, Tree): how.change(tree)
        elif how: how(base.pcbnew, b)
    score.head("layout, order package and simulation rows (complete runs in copies of the repository, three at a time)")
    with concurrent.futures.ThreadPoolExecutor(min(3, os.cpu_count() or 1)) as pool:
        clean = pool.submit(whole, base.profile, copy_tree("clean"), (LAYOUT, ORDER, DECKS)); jobs = []
        for n, (modules, faults) in enumerate(TREES):
            faults = [f for f in faults if len(f) == 4 or f[4] == base.profile]; tree = copy_tree(f"spoiled{n}"); pcb = os.path.join(tree, p["dir"], p["pcb"]); b = base.pcbnew.LoadBoard(pcb); why = {}
            for what, _, _, how, *_ in faults: why[what] = tried(plant, tree, how, b)
            if any(callable(f[3]) and not isinstance(f[3], tuple) for f in faults) or modules[0] == LAYOUT: base.pcbnew.SaveBoard(pcb, b, True)
            jobs.append((faults, why, pool.submit(whole, base.profile, tree, modules)))
        rs, said = clean.result(); [SEEN.take(*x) for x in said]; clean = score.unspoiled(red(rs))
        for faults, why, job in jobs:
            rs, said = job.result(); [SEEN.take(*x) for x in said]; bad = red(rs, clean)
            for what, group, words, *_ in faults:
                lost = [w for w in ((words,) if isinstance(words, str) else words) if not any(g == group and re.search(w, t) for g, t in bad)]
                score.note(what, [group], [] if why[what] or lost else [group], why[what] or f"no failed row with {lost}")

def numbers(score, base):
    """The rows that hold the simulated numbers against their limits: a million or more in place of every result, and every row has to be red.
    Never the same twice running: a row that divides or subtracts two results would find them right."""
    score.head("simulation results")
    def huge(t):
        n = itertools.count(); absurd = lambda m: str(10 ** (6 + next(n) % 7))
        return re.sub(r"(?m)^(?!.*\.sheet = ).*$", lambda l: re.sub(r"(?<=[=:/ ])[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?(?= |$)", absurd, l[0]), t).replace("NO-OSCILLATION", "runs")
    def run(name, read):
        rep = Report(); work = dict(limits=lambda: spice_checks.limits(rep, read), decks=lambda: spice_checks_power.decks(rep, read), whole_amplifier=lambda: spice_checks_power.whole_amplifier(rep, base, read("full_amp.txt")))
        with contextlib.redirect_stdout(io.StringIO()): work[name]()
        SEEN.take(name, rep.rows); return rep.rows
    for name in ("limits", "decks", "whole_amplifier"):
        clean = score.unspoiled(red(run(name, result))); green = [t for _, ok, t in run(name, lambda f: huge(result(f))) if ok]
        score.note(f"{name}: every number a million or more", ["SPICE"], ["SPICE"] if not green else [], "; ".join(green)[:300])
    other = lambda key, by: lambda f: re.sub(rf"(?m)^({re.escape(key)} = )(\S+)", lambda m: f"{m[1]}{float(m[2]) + by:.2f}", result(f))
    score.note("one number of full_amp.txt changed by hand", ["WHOLE AMP"], [g for g, t in red(run("whole_amplifier", other("dc.120V.PREAMP_OUT", 0.01)), clean) if "changed by hand" in t])
    volts = pick("check_voltages"); clean = score.unspoiled(red(rows(base, volts))); verify.result = other("dc.120V.+17V", 1)
    try: score.note("the +17 V rail simulated 1 V higher than the table for the ratings has it", ["values"], [g for g, _ in red(rows(base, volts), clean)])
    finally: verify.result = result
    import gen_kicad as g; points = pick("check_test_points"); clean = score.unspoiled(red(rows(base, points))); keep = g.TEST_POINTS
    for what, old, new in (("beside a test point the sheet prints a tenth of its voltage", "12.0 V (", "1.2 V ("), ("... or a range that 132 V mains leaves", "33 V (30 - 37)", "33 V (30 - 34)"),
                           ("... or a range in a form that cannot be compared", "33 V (30 - 37)", "33 V (30 to 34)")):
        g.TEST_POINTS = [(*t[:-1], t[-1].replace(old, new)) for t in keep]
        try: score.note(what, ["values"], [g for g, _ in red(rows(base, points), clean)] if g.TEST_POINTS != keep else [])
        finally: g.TEST_POINTS = keep

def deck_runs(score, base):
    """The run of all decks, with a stand-in for run_all.sh (selftest.py tries the real one): it hands back the results as they are, then one deck fails."""
    sc = spice_checks; names = sorted(f for f in os.listdir(os.path.join(sc.SPICE, "results")) if f != "full_amp.txt"); keep = {k: getattr(sc, k) for k in ("sh", "check_run", "check_decks", "check_quotes")}
    def run_all(code, said, change=lambda n, t: t):
        def sh(_, env):
            for n in names: open(os.path.join(env["SPICE_RESULTS"], n), "w").write(change(n, result(n)))
            return subprocess.CompletedProcess(_, code, said)
        return sh
    def judge(name, check):
        rep = Report()
        with contextlib.redirect_stdout(io.StringIO()): check(rep)
        SEEN.take(name, rep.rows if name != "run" else rep.rows[-1:]); return red(rep.rows)      # (its other rows were tried above)
    try:
        sc.sh = run_all(0, "24 decks run in 1 s"); clean = score.unspoiled(judge("check_run", sc.check_run))
        sc.sh = run_all(1, "FAILED: ac_mrb\n!! Error\n24 decks run in 1 s; FAILED: ac_mrb", lambda n, t: t.replace("1", "3") if n == "ac_mrb.txt" else t); bad = [x for x in judge("check_run", sc.check_run) if x not in clean]
        score.note("a deck fails, and its result is not the one in spice/results/", ["SPICE"], ["SPICE"] if len(bad) == 2 else [], f"{len(bad)} of 2 rows")
        ctx = copy.copy(base); ctx.spice = True; sc.check_decks = sc.check_quotes = lambda *_: None; sc.check_run = lambda _: set(names); clean = score.unspoiled(judge("run", lambda rep: sc.run(rep, ctx)))
        sc.check_run = lambda _: {*names, "new_deck.txt"}; score.note("a new deck whose result no limit looks at", ["SPICE"], [g for g, t in judge("run", lambda rep: sc.run(rep, ctx)) if "new_deck.txt" in t])
    finally:
        for k, v in keep.items(): setattr(sc, k, v)
        spice_checks_power.result = result

def report_rules(score, base):
    """The report itself: a crash, a killed run and a check that did not run must each be visible in the file."""
    score.head("the report")
    def crash(rep, ctx): raise KeyError("planted")
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        f = os.path.join(d, "r.txt"); open(f, "w").write("90 of 90 checks passed\n"); rep = Report(f, ["head"]); started = open(f).read()
        rep.guard("first", crash, rep, base); rep.guard("second", lambda r, c: r.add("second", True, "ran"), rep, base); rep.finish(); text = open(f).read()
        full = Report(); full.rows = [(g, True, "") for g, n in (json.load(open(verify.ROWS)) if os.path.exists(verify.ROWS) else {}).get(base.profile, {}).get("no-spice", {}).items() for _ in range(n)][:-1]
        lost = verify.check_rows(full, base, False)
    score.note("the run is killed half way", ["INCOMPLETE"], ["INCOMPLETE"] if "INCOMPLETE" in started and "passed" not in started else [])
    score.note("a check crashes: a failed row, and the next check still runs", ["row"], ["row"] if "[FAIL] first" in text and "KeyError" in text and "[ok] second" in text and "1 FAILED" in text else [])
    with tempfile.TemporaryDirectory() as d:             # a gate that cannot even be loaded, with "all passed" of the last board on the disk
        shutil.copytree(os.path.join(ROOT, "kicad", "gen"), os.path.join(d, "kicad", "gen"), ignore=shutil.ignore_patterns("__pycache__")); f = os.path.join(d, "kicad", "reports", f"verify-{base.profile}.txt"); os.mkdir(os.path.dirname(f)); open(f, "w").write("90 of 90 checks passed\n")
        open(os.path.join(d, "kicad", "gen", "layout_checks.py"), "a").write("\ndef broken(:\n"); r = subprocess.run([sys.executable, "-B", os.path.join(d, "kicad", "gen", "verify.py"), base.profile], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); text = open(f).read()
        score.note("a script of the gate does not load", ["INCOMPLETE"], ["INCOMPLETE"] if r.returncode and "INCOMPLETE" in text and "passed" not in text else [], text[:200])
        keep, verify.REPORTS = verify.REPORTS, d
        try:
            for f, old, new in ((f"{base.profile}-erc.rpt", "\n ** ERC messages", "\n[pin_not_connected]: Pin not connected\n ** ERC messages"), (f"{base.profile}-drc.json", '"violations": []', '"violations": ["another board"]')):
                t = open(os.path.join(keep, f), encoding="utf-8").read(); u = t.replace(old, new, 1); open(os.path.join(d, f), "w", encoding="utf-8").write(u)
                if t == u: raise LookupError(f"{f} does not contain {old!r}")
            seen = [g for g, t in red(rows(base, pick("check_erc", "check_drc"))) if "says something else" in t]
        finally: verify.REPORTS = keep
    score.note("kicad/reports holds the ERC and DRC reports of another board", ["ERC", "DRC"], seen)
    score.note("a row is missing", ["complete"], ["complete"] if full.rows and lost else [], "" if full.rows else f"golden/rows.json has no numbers for this board: verify.py {base.profile} --no-spice --accept-rows")

# ================================================================= every single slip
def slips(net):
    """What one wrong character in the generator can do: two terminals of a part exchanged, a terminal on another net of the same
    sheet, a part left out, a value a decade off. The same choice on every run."""
    rnd = random.Random(1); ends = collections.defaultdict(dict); near = collections.defaultdict(set)
    for (r, p), n in net.pins.items(): ends[r][p] = n
    ends = {r: ends[r] for r in net.fps if not r.startswith("TP_")}; page = lambda r: net.path[r].rsplit("/", 1)[0]
    for r in ends: near[page(r)].update(ends[r].values())
    same = {"VTL5C1": {"3", "4"}, "XFMR": {"1", "3"}, "BRIDGE": {"2", "3"}}          # terminals that may be exchanged
    for r, e in ends.items():
        if net.lib[r] not in ("R", "C", "L", "FUSE", "LINK", "SW_SPST", "ESD"):
            for a, b in itertools.combinations(sorted(e), 2):
                if e[a] != e[b] and same.get(net.lib[r]) != {a, b}: yield "exchanged", r, {a: e[b], b: e[a]}, f"{r}: {a} and {b} exchanged"
    for r, e in ends.items():
        for p in sorted(e): n = rnd.choice(sorted(near[page(r)] - set(e.values()))); yield "wrong net", r, {p: n}, f"{r}.{p} on {n} instead of {e[p]}"
    for r in ends:
        if r not in net.dnp: yield "left out", r, None, f"{r} left out"
    for r in ends:
        v = net.vals[r]; m = re.match(r"(\d+(?:\.\d+)?)", v)
        if net.lib[r] in ("R", "C", "CP") and r not in net.dnp and quantity(v): x = float(m[1]); w = f"{x / 10 if x >= 100 else x * 10:g}" + v[m.end():]; yield "wrong value", r, w, f"{r} {v} -> {w}"

def every_slip(base):
    """All of them against the rows that read the wiring: with, and then without, the accepted reference."""
    want, hand = golden.load(base.profile), golden.hand_table(base.profile); ctx = Context(base.profile, spice=False); keep = verify.board_nets; verify.board_nets = lambda c: c.net.pins
    count, new, rest = collections.Counter(), collections.Counter(), collections.defaultdict(list); checks = pick("check_values", "check_electrolytics"); ctx._net = base.net; clean = red(rows(ctx, checks))
    try:
        for kind, r, change, what in slips(base.net):
            n = copy.copy(base.net); ctx._net = n
            for d in ("pins", "fps", "vals", "lib"): setattr(n, d, dict(getattr(n, d)))
            if isinstance(change, dict): n.pins.update({(r, p): x for p, x in change.items()})
            elif change is None: del n.fps[r], n.vals[r], n.lib[r]; n.pins = {k: x for k, x in n.pins.items() if k[0] != r}
            else: n.vals[r] = change
            first = golden.differences(want, golden.schematic_state(ctx)); others = golden.hand_problems(hand, n.pins, n.fps) or red(rows(ctx, checks), clean)
            count[kind] += 1; new[kind] += not (first or others)
            if first and not others: rest[kind].append(what)
    finally: verify.board_nets = keep
    total = sum(count.values()); print(f"\nevery single slip [{base.profile}]: {total} (" + ", ".join(f"{n} {k}" for k, n in count.items()) + ")")
    print(f"  escape the rows golden, by hand and values:  {sum(new.values())}")
    left = sum(map(len, rest.values())); print(f"  noticed by the accepted reference golden/{base.profile}.json alone:  {left} = {100 * left / total:.1f} %  (" + ", ".join(f"{len(rest[k])} of {n} {k}" for k, n in count.items()) + ")")
    print("    " + "; ".join(sum(rest.values(), [])[:12]) + (" ..." if left > 12 else "") + "\n    (most values stand a second time in the simulation decks: spice_checks.py compares them too, not tried here)"); return sum(new.values())

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0]); ap.add_argument("profile", nargs="?", choices=("smd", "tht"), help="one board only")
    ap.add_argument("--quick", action="store_true", help="without the complete runs"); ap.add_argument("--random", action="store_true", help="every single slip of the generator, nothing else")
    a = ap.parse_args()
    if not a.profile:                       # a process for each board: pcbnew does not give back the memory of a board it has loaded (about 1.5 GB here)
        sys.exit(1 if any([subprocess.run([sys.executable, "-B", os.path.abspath(__file__), p, *sys.argv[1:]]).returncode for p in ("smd", "tht")]) else 0)   # (a killed one has a negative code)
    base = Context(a.profile, spice=False)
    if a.random: sys.exit(1 if every_slip(base) else 0)
    print(f"\n=== {a.profile} ===", flush=True); score = Score(); clean = score.unspoiled(red(rows(base, FAST + pick("check_labels"))))
    with tempfile.TemporaryDirectory(prefix="gate-") as tmp:
        in_memory(score, base, clean); in_files(score, base, tmp); numbers(score, base); deck_runs(score, base); report_rules(score, base)
        if not a.quick: in_trees(score, base, tmp)
    never = [] if a.quick else SEEN.never()
    print(f"\n{a.profile}: {score.n - score.bad} of {score.n} planted faults caught by every group of rows that must see them"
          + (f"; rows that are red without any fault, and so show nothing: {len(score.red)}" if score.red else ""))
    if not a.quick: print(f"rows of the gate that a fault has turned red at least once: {sum(map(len, SEEN.rows.values())) - len(never)} of {sum(map(len, SEEN.rows.values()))}" + "".join(f"\n  NEVER RED  {r}" for r in never))
    sys.exit(1 if score.bad or score.red or never else 0)

if __name__ == "__main__":
    main()
