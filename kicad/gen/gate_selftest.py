#!/usr/bin/env python3
"""Does the gate find what it is there to find? Plants known faults and shows which rows of verify.py go red.

    python3 kicad/gen/gate_selftest.py              # both boards, all faults: about ten minutes
    python3 kicad/gen/gate_selftest.py smd --quick  # without the complete runs of the layout, order and SPICE rows
    python3 kicad/gen/gate_selftest.py smd --random # every single slip the generator could make in a pin, net, part or value

"90 of 90 checks passed" was worth little while 40 % of single wiring faults went through (errata #58): a
check counts once it has been seen to fail. Every fault below names the groups of rows that MUST notice it.
Exit code 1 when one of them does not, or when one of these rows is red before anything was planted (a fault
cannot be seen in a row that is red anyway). The repository is only read: faults are planted in memory or in a copy.
"""
import argparse, collections, contextlib, copy, io, itertools, json, math, os, random, re, shutil, subprocess, sys, tempfile
import gen_pcb, golden, verify
from gate import PROF, ROOT, Context, Report, quantity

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
    def __init__(self, base, tree): self.tree, self.ctx = tree, base.copy(tree); self.base = self.ctx.pcb[:-10]; self.dir = os.path.dirname(self.base)
    def text(self, name, old, new, count=1):
        """Replace in one file: a sheet's name, or .kicad_pro / .kicad_dru for the board's own."""
        f = self.base + name if name[0] == "." else os.path.join(self.dir, name); t = open(f, encoding="utf-8").read(); u = re.sub(old, new, t, count=count)
        if u == t: raise LookupError(f"'{old}' is not in {os.path.basename(f)}")
        open(f, "w", encoding="utf-8").write(u)
    def project(self, change):
        d = json.load(open(self.base + ".kicad_pro")); change(d); json.dump(d, open(self.base + ".kicad_pro", "w"), indent=2)
    def board(self, change):
        k, b = self.ctx.pcbnew, self.ctx.board; change(k, b); k.SaveBoard(self.base + ".kicad_pcb", b, True); self.ctx._board = None

def tracks(b, net, layer=None): return sorted((t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and (layer is None or t.GetLayer() == layer)), key=lambda t: -t.GetLength())
def add_track(k, b, net, layer, width, *pts):
    for p, q in zip(pts, pts[1:]):
        t = k.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(k.FromMM(width)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)

def one_pin_net(f):
    """A misspelt net in the generator's own list of parts, without a file being touched."""
    import gen_kicad; build = gen_kicad.build
    def spoiled(): gen_kicad.build = build; out = build(); next(c for c in gen_kicad.COMPONENTS if c["ref"] == "R_fb")["nets"]["1"] = "PA_1NV"; return out
    gen_kicad.build = spoiled
def longest_away(k, b):
    t = tracks(b, "PA_OUT")[0]; b.Delete(t)
def short(k, b):
    t = tracks(b, "+17V", k.F_Cu)[0]; m, d = t.GetCenter(), k.FromMM(0.6); add_track(k, b, "VBIAS_T", k.F_Cu, 0.5, k.VECTOR2I(m.x - d, m.y - d), k.VECTOR2I(m.x + d, m.y + d))
def narrow(k, b):
    for t in tracks(b, "SPK_P"): t.SetWidth(k.FromMM(0.3))
def under_screw(k, b):
    h = next(f for f in b.GetFootprints() if f.GetReference() == "H1").GetPosition(); add_track(k, b, "GND", k.F_Cu, 0.5, k.VECTOR2I(h.x + k.FromMM(2.4), h.y), k.VECTOR2I(h.x + k.FromMM(6), h.y))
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
    ("bias divider returned to power ground", "golden, by hand", lambda d: d.net("R_bias2", "2", "PGND")),
    ("R_27V left out", "golden, by hand", lambda d: d.drop("R_27V")),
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
    ("reservoir capacitor rated 25 V", "golden, values", lambda d: d.value("C_main", "6800uF/25V")),
    ("electrolytic without a rated voltage", "golden, values", lambda d: d.value("C_rec_byp", "10uF")),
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
    ("the generator's list of parts: a net with a single pin", "ERC", one_pin_net),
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
    ("bridge holes on the board not those of its library", "DRC", lambda f: f.board(small_holes)),
    ("loudspeaker tracks 0.3 mm wide", "DRC", lambda f: f.board(narrow)),
    ("a reference printed over a pad", "DRC", lambda f: f.board(label_on_pad)),
]

# ---- faults that only the layout, order and SPICE rows see. A run of those rows takes about a minute, so several faults that
# do not touch each other go into one copy of the repository: (what, group, words in the row that must fail, how [, board])
Edit = collections.namedtuple("Edit", "path change")                      # change(text of the file) -> new text
def ring(k, b):
    t = tracks(b, "PGND")[0]; s, e = t.GetStart(), t.GetEnd(); l = math.hypot(e.x - s.x, e.y - s.y); n = k.VECTOR2I(int(-(e.y - s.y) / l * k.FromMM(4)), int((e.x - s.x) / l * k.FromMM(4)))
    add_track(k, b, "PGND", t.GetLayer(), 1.0, s, s + n, e + n, e)
def centre_tap(k, b):
    """The run that carries the charging pulses back to the transformer (2.5 mm, the widest on the board)."""
    for t in tracks(b, "PGND"):
        if t.GetWidth() > k.FromMM(2.0): t.SetWidth(k.FromMM(0.3))
def off_centre(k, b):
    p = next(p for f in b.GetFootprints() if f.GetReference() == "R_g1" for p in f.Pads()).GetPosition(); aside = k.VECTOR2I(p.x + k.FromMM(0.2), p.y)
    for t in tracks(b, "Q1G"):
        if t.GetStart() == p: t.SetStart(aside); return
        if t.GetEnd() == p: t.SetEnd(aside); return
    raise LookupError("no track ends on R_g1")
def on_plane(k, b): tracks(b, "TONE_OUT")[0].SetLayer(k.In1_Cu)
def blind(k, b):
    v = next(t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "+17V"); v.SetViaType(k.VIATYPE_BLIND_BURIED); v.SetLayerPair(k.F_Cu, k.In2_Cu)
def across_feedback(k, b):
    for f in b.GetFootprints():
        if f.GetReference() == "C_byp5":
            for p, n in zip(f.Pads(), ("PA_INV", "PA_OUT")): p.SetNet(b.FindNet(n))
def beside_return(k, b):
    """A track of the tank's drive (3 V rms) 0.2 mm beside each longer track of its return (a few millivolts)."""
    for t in tracks(b, "TANK_OUT") + tracks(b, "RF2") + tracks(b, "QRG"):
        s, e = t.GetStart(), t.GetEnd(); l = math.hypot(e.x - s.x, e.y - s.y)
        if l > k.FromMM(2): d = t.GetWidth() / 2 + k.FromMM(0.35); n = k.VECTOR2I(int(-(e.y - s.y) / l * d), int((e.x - s.x) / l * d)); add_track(k, b, "TKDRV", t.GetLayer(), 0.3, s + n, e + n)
def onto_other_line(t):
    """R_fb (220k) moves to the end of the next resistor line's list of references."""
    t = re.sub(r"(,|\")R_fb(?=[,\"])", lambda m: '"' if m[1] == '"' else "", t, count=1).replace('",,', '",'); return re.sub(r'"(R_[^"]*)"(?=[^\n]*0805)', r'"\1,R_fb"', t, count=1)
def half_turn(t): return re.sub(r"(?m)^(D1,(?:[^,\n]*,)+?)(\d+(?:\.\d+)?)$", lambda m: f"{m[1]}{(float(m[2]) + 180) % 360:g}", t)
def r_j3(t): i = t.index('(property "Reference" "R_j3"'); j = t.index('(property "Value" "', i) + 19; return t[:j] + "33k" + t[t.index('"', j):]
TREES = [
    [("a second PGND track closes a ring", "ground loops", "closed", ring), ("a capacitor across the LM1875's feedback resistor", "grounding", "feedback", across_feedback),
     ("a track end 0.2 mm off its pad's centre", "offsets", "track end", off_centre), ("a signal track on the ground plane", "RF rules", "", on_plane),
     ("BOM: R_fb on another resistor's line", "order package", "BOM", Edit("production/smd/bom-jlcpcb.csv", onto_other_line), "smd"),
     ("Gerber files of another state of the board", "order package", "(?i)gerber|zip|drill", None), ("R_j3 changed in the schematic, the simulation keeps the old value", "SPICE", "R_j3", Edit("{dir}/tone_stack.kicad_sch", r_j3))],
    [("the centre tap's return 0.3 mm wide", "ground loops", "", centre_tap), ("a blind via", "RF rules", "blind", blind), ("tank drive close beside the tank's return", "crosstalk", "", beside_return),
     ("placement file: D1 turned by 180 degrees", "order package", "(?i)cpl|placement|rotation", Edit("production/smd/cambridge_reverb_smd-cpl.csv", half_turn), "smd"),
     ("shopping list: the reservoir capacitor as a 25 V part", "parts lists", "C_main", Edit("bom/bom{tail}.csv", lambda t: t.replace("50PK4700MEFC18X40", "25PK4700MEFC18X40")))],
]

# ================================================================= running them
FAST = [c for c in verify.CHECKS if c[1].__name__ in ("check_golden", "check_by_hand", "check_parity", "check_packages", "check_openings", "check_values", "check_electrolytics", "check_silk", "check_jlc")]
def pick(*names): return [c for c in verify.CHECKS if c[1].__name__ in names]
def rows(ctx, checks):
    """The rows of these checks, without printing them."""
    rep = Report()
    with contextlib.redirect_stdout(io.StringIO()):
        for group, check in checks: rep.guard(group, check, rep, ctx)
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
    def check(f, checks, but=()): r = red(rows(f.ctx, checks), but); shutil.rmtree(f.tree); return r
    try:
        for title, faults, checks in (("the drawing", SHEETS, pick("check_erc", "check_drawings", "check_golden", "check_by_hand", "check_parity")), ("the project file", PROJECT, pick("check_drc", "check_golden", "check_jlc")),
                                      ("the file of custom rules", RULES, pick("check_rules", "check_golden", "check_jlc")), ("copper", COPPER, pick("check_drc", "check_left_out"))):
            score.head(title); clean = score.unspoiled(check(fresh(), checks))
            for what, must, plant in faults:
                f = fresh(); why = tried(plant, f); score.note(what, must.split(", "), [] if why else [g for g, _ in check(f, checks, clean)], why)
    finally: verify.ROOT = keep

RUN = """import json, sys; sys.path.insert(0, "kicad/gen"); import gate, verify
rep = gate.Report(); rep.ctx = gate.Context(sys.argv[1], spice=False)
for group, module in verify.MODULES: verify.guarded(rep, module, group)
json.dump(rep.rows, open("rows.json", "w"))"""
def whole(profile, tree):
    r = subprocess.run([sys.executable, "-B", "-c", RUN, profile], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); f = os.path.join(tree, "rows.json")
    if not os.path.exists(f): raise RuntimeError(r.stdout[-600:])
    return json.load(open(f))
def in_trees(score, base, tmp):
    def copy_tree(name):
        t = os.path.join(tmp, name); shutil.rmtree(t, ignore_errors=True)
        return shutil.copytree(ROOT, t, ignore=shutil.ignore_patterns(".git", "datasheets", "photos", "__pycache__", "*.part", "*.jar"))
    score.head("layout, order package and simulation rows (complete runs in a copy of the repository)")
    clean = score.unspoiled(red(whole(base.profile, copy_tree("clean")))); p = PROF[base.profile]
    for faults in TREES:
        faults = [f for f in faults if len(f) == 4 or f[4] == base.profile]; tree = copy_tree("spoiled"); pcb = os.path.join(tree, p["dir"], p["pcb"]); k = base.pcbnew; b = k.LoadBoard(pcb); why = {}
        def edit(e):
            f = os.path.join(tree, e.path.format(dir=p["dir"], tail="-smd" if base.profile == "smd" else "")); t = open(f, encoding="utf-8").read(); u = e.change(t)
            if u == t: raise LookupError(f"nothing to change in {e.path}")
            open(f, "w", encoding="utf-8").write(u)
        for what, _, _, how, *_ in faults: why[what] = tried(edit, how) if isinstance(how, Edit) else tried(how, k, b) if how else ""
        k.SaveBoard(pcb, b, True); bad = red(whole(base.profile, tree), clean)
        for what, group, words, *_ in faults: score.note(what, [group], [] if why[what] else [g for g, t in bad if g == group and re.search(words, t)], why[what])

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
        in_memory(score, base, clean); in_files(score, base, tmp); report_rules(score, base)
        if not a.quick: in_trees(score, base, tmp)
    print(f"\n{a.profile}: {score.n - score.bad} of {score.n} planted faults caught by every group of rows that must see them"
          + (f"; rows that are red without any fault, and so show nothing: {len(score.red)}" if score.red else ""))
    sys.exit(1 if score.bad or score.red else 0)

if __name__ == "__main__":
    main()
