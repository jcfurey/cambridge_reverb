#!/usr/bin/env python3
"""Quick tests of the layout tools and of the build chain -- of the places where a mistake would not
show by itself: a link through foreign copper, a ring that stays, a chain that reports success.

    python3 kicad/gen/selftest.py                # all of them, about 3 minutes
    python3 kicad/gen/selftest.py rings necks    # only these;  --list shows the names

One line per test; exit code 1 when one fails. Run it after a change to one of the tools, before the
ten minutes to an hour that build.sh takes. No autorouter, no window, and nothing in the tree is touched:
the tools work on small boards made here (four layers, the rules of the SMD board next to them) and on a
freshly generated board in the temporary folder, the shell scripts on a tree of stand-ins.
Not tested here: the circuit and the finished boards (verify.py), and the checks of verify.py
themselves (gate_selftest.py).
"""
import sys, os, re, json, math, time, shutil, argparse, subprocess, tempfile, contextlib, faulthandler, functools, io, textwrap
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); KICAD = os.path.dirname(HERE); sys.path.insert(0, HERE)
import pcbnew
import route_board, finish_routes as fr, stitch, tidy_tracks as tidy
from track_graph import closest

F, IN1, IN2, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
MM, mm = pcbnew.FromMM, pcbnew.ToMM
TMP = ""                                # (made and removed in main())
TESTS = []                              # (name, function), in the order they are defined
def test(f): TESTS.append((f.__name__, f)); return f

# The texts of a DRC report are in the language of the desktop KiCad runs on, so no tool may read them
# (errata #61): here every one of them is a question mark.
def blind(pcb, real=route_board.run_drc):
    d = real(pcb)
    for v in d["violations"] + d["unconnected_items"]:
        for i in [v] + v["items"]: i["description"] = "?"
    return d
fr.run_drc = tidy.run_drc = blind

class Mini:
    """A small four-layer board: ground planes on In1 and B.Cu, the project and the rules of the SMD board beside it.
    Parts are called ref, their pads (net, x, y); all in mm, y downwards."""
    def __init__(self, name, w=50, h=40, thin=0.25):
        self.pcb = os.path.join(TMP, name, "smd", "mini.kicad_pcb"); os.makedirs(os.path.dirname(self.pcb))      # ("smd" in the path: route_board.profile_of())
        b = pcbnew.CreateEmptyBoard(); b.GetDesignSettings().SetCopperLayerCount(4); pcbnew.SaveBoard(self.pcb, b, True)
        for e in (".kicad_pro", ".kicad_dru"): shutil.copy(os.path.join(KICAD, "smd", "cambridge_reverb_smd" + e), os.path.splitext(self.pcb)[0] + e)
        self.b = pcbnew.LoadBoard(self.pcb); self.nets = {}      # (loaded with the project beside it: a new board would write its own net classes over it)
        r = pcbnew.PCB_SHAPE(self.b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetStart(self.at(0, 0)); r.SetEnd(self.at(w, h)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(MM(0.15)); self.b.Add(r)
        for layer, name in ((IN1, "plane_GND_In1"), (B, "plane_GND_B")):
            z = self.area(name, (1, 1, w - 1, h - 1)); z.SetLayer(layer); z.SetNet(self.net("GND")); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(thin))
    @staticmethod
    def at(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
    def net(self, name):
        if name not in self.nets: self.nets[name] = pcbnew.NETINFO_ITEM(self.b, name); self.b.Add(self.nets[name])
        return self.nets[name]
    def area(self, name, box):
        z = pcbnew.ZONE(self.b); z.SetZoneName(name); o = z.Outline(); o.NewOutline(); x0, y0, x1, y1 = box
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(MM(x), MM(y))
        self.b.Add(z); return z
    def no_vias(self, *box):
        z = self.area("no_vias", box); z.SetIsRuleArea(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowFootprints(False); ls = pcbnew.LSET(); ls.addLayer(F); z.SetLayerSet(ls)
    def part(self, ref, *pads, size=1.0, drill=0, inner=False):
        """SMD on the component side, or through-hole with `drill`; `inner`: its pads have copper on the inner layers too."""
        fp = pcbnew.FOOTPRINT(self.b); fp.SetReference(ref); fp.SetPosition(self.at(*pads[0][1:])); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        for k, (net, x, y) in enumerate(pads):
            p = pcbnew.PAD(fp); p.SetNumber(str(k + 1)); p.SetSize(self.at(size, size)); p.SetPosition(self.at(x, y)); p.SetNet(self.net(net))
            if drill: p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetDrillSize(self.at(drill, drill)); p.SetLayerSet(p.PTHMask()); p.SetRemoveUnconnected(not inner); p.SetKeepTopBottom(True)
            else: p.SetShape(pcbnew.PAD_SHAPE_RECT); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetLayerSet(p.SMDMask())
            fp.Add(p)
        self.b.Add(fp)
    def track(self, net, layer, *pts, w=0.5):
        for a, e in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(self.at(*a)); t.SetEnd(self.at(*e)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(self.net(net)); self.b.Add(t)
    def via(self, net, x, y):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(self.at(x, y)); v.SetWidth(MM(0.8)); v.SetDrill(MM(0.4)); v.SetNet(self.net(net)); self.b.Add(v)
    def save(self):
        """Write the file, the zones filled; returns its path."""
        pcbnew.SaveBoard(self.pcb, self.b); b = pcbnew.LoadBoard(self.pcb); route_board.refill(b); pcbnew.SaveBoard(self.pcb, b)
        return self.pcb

def drc(pcb):
    """(open links, errors and loose ends, narrow connections)"""
    d = blind(pcb); V = d["violations"]
    return len(d["unconnected_items"]), sorted(v["type"] for v in V if v["severity"] == "error" or v["type"].endswith("_dangling")), sum(v["type"] == "connection_width" for v in V)
def copper(pcb, net):
    """[(what, layer, x, y, x, y), ...] of the tracks and vias of a net"""
    return sorted((t.GetClass(), t.GetLayerName() if t.GetClass() == "PCB_TRACK" else "", *(round(mm(v), 3) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))) for t in pcbnew.LoadBoard(pcb).GetTracks() if t.GetNetname() == net)
def pad(board, name):
    ref, num = name.split("."); return next(p for fp in board.GetFootprints() if fp.GetReference() == ref for p in fp.Pads() if p.GetNumber() == num)
def joined(board, a, *others):
    """Which of the pads `others` pad `a` is connected with by tracks and vias."""
    board.BuildConnectivity(); there = {i.m_Uuid.AsString() for i in fr.cluster(board, pad(board, a))}
    return [o for o in others if pad(board, o).m_Uuid.AsString() in there]

# ---- closing the open links -----------------------------------------------------------
@test
def way():
    """an open link goes through the board where foreign copper is in the way"""
    m = Mini("way"); m.part("X1", ("QE", 10, 10)); m.part("X2", ("QE", 40, 10)); m.part("X3", ("QC", 25, 1.6), ("QC", 25, 38.4)); m.track("QC", F, (25, 1.6), (25, 38.4)); pcb = m.save()
    assert drc(pcb)[0] == 1; wall = copper(pcb, "QC"); left = fr.finish(pcb); new = copper(pcb, "QE")
    assert left == (0, 0) and drc(pcb) == (0, [], 0) and copper(pcb, "QC") == wall, f"left {left}, DRC {drc(pcb)}"
    vias = sum(t[0] == "PCB_VIA" for t in new); assert vias == 2, new
    return f"{len(new) - vias} pieces of track and {vias} vias, DRC clean, the wall untouched"

@test
def trap():
    """no legal way: the link stays open. (Its other half passes below the wall on In2: that is no hole in the wall on F.Cu)"""
    m = Mini("trap"); m.no_vias(1, 1, 27, 39); m.part("X1", ("QE", 10, 10)); m.part("X2", ("QE", 40, 20), drill=1.0, size=2.0); m.part("X3", ("QC", 25, 1.6), ("QC", 25, 38.4))
    m.track("QE", F, (10, 10), (12, 10)); m.track("QE", IN2, (10, 20), (40, 20)); m.track("QC", F, (25, 1.6), (25, 38.4)); pcb = m.save()
    before, was = drc(pcb), copper(pcb, "QE"); left = fr.finish(pcb)
    assert left == (1, 0) and drc(pcb) == before and copper(pcb, "QE") == was, f"left {left}, DRC {drc(pcb)}, {len(copper(pcb, 'QE')) - len(was)} pieces added"
    return "left open, nothing added"

@test
def rip():
    """a link that has only one way gets it, though a shorter one was laid there first; that one is laid again elsewhere"""
    def board(name):
        m = Mini(name); m.no_vias(1, 1, 49, 39)      # a wall with one gap on F.Cu, wide enough for one track, and one at the far end of In2
        m.part("X3", ("QC", 25, 3), ("QC", 25, 30), ("QC", 25, 37), drill=0.8, size=1.6, inner=True); m.part("X4", ("QC", 25, 13.5), ("QC", 25, 15.8))
        m.track("QC", F, (25, 3), (25, 13.5)); m.track("QC", F, (25, 15.8), (25, 37)); m.track("QC", IN2, (25, 3), (25, 30))
        m.part("X1", ("QE", 20, 14.6), ("QE", 30, 14.6), drill=0.8, size=1.6, inner=True)          # the short one: through-hole, it can take either layer
        m.part("X2", ("QB", 10, 14.6), ("QB", 40, 14.6)); return m.save()                                # the long one: SMD
    pcb = board("rip"); left = fr.finish(pcb); assert left == (0, 0) and drc(pcb) == (0, [], 0), f"left {left}, DRC {drc(pcb)}"
    qe, qb = copper(pcb, "QE"), copper(pcb, "QB"); assert {t[1] for t in qe} == {"In2.Cu"} and {t[1] for t in qb} == {"F.Cu"}, (qe, qb)
    pcb = board("norip"); left = fr.finish(pcb, rips=0); assert left == (1, 0) and copper(pcb, "QE"), f"without moving anything: left {left}"
    return "both closed, DRC clean (without moving the first one: 1 left)"

@test
def edge():
    """no link closer than 2 mm to the edge of the board, on either signal layer"""
    out = []
    for layer, other in ((F, IN2), (IN2, F)):
        for room in (3.5, 2.4):                  # mm from the end of the wall to the edge; a track of 0.5 mm needs 2.9
            m = Mini(f"edge{layer}_{room}"); m.no_vias(1, 1, 49, 39); m.part("X1", ("QE", 10, 30), ("QE", 40, 30), drill=0.8, size=1.6, inner=True)
            m.track("QC", layer, (25, 1), (25, 40 - room - 0.25)); m.track("QC", other, (25, 1), (25, 39)); pcb = m.save()
            b = pcbnew.LoadBoard(pcb); fr.configure(b); link, = [u for u in fr.open_links(b) if u["net"] == "QE"]; line, new, _ = fr.route_link(b, pcb, fr.Rules(pcb), link)
            low = max((mm(q.y) + mm(t.GetWidth()) / 2 for t in new for q in (t.GetStart(), t.GetEnd())), default=None)
            if room == 3.5: assert line and 40 - low >= 1.999, f"{b.GetLayerName(layer)}: {line}, {low}"; out.append(f"{40 - low:.2f} mm on {b.GetLayerName(layer)}")
            else: assert line is None, f"{b.GetLayerName(layer)}: laid {40 - low:.2f} mm from the edge"
    return ", ".join(out) + "; none where there is less room"

@test
def room():
    """a link with amperes keeps its distance to signal copper, and may be necked down only where nothing but signal current can flow"""
    m = Mini("room"); m.part("BR1", ("VRAW", 10, 20), drill=1.5, size=3.0); m.part("C_main", ("VRAW", 40, 20), drill=1.5, size=3.0); m.part("X3", ("QE", 25, 5)); m.track("QE", F, (25, 5), (25, 18.7)); m.track("QE", IN2, (25, 5), (25, 18.7)); m.via("QE", 25, 6)
    pcb = m.save(); left = fr.finish(pcb); assert left == (0, 0), f"left {left}"      # (straight on it would be 0.3 mm from the signal: enough for the net classes, not for the rule hc_to_signal)
    near = min(closest((x, y), (x2, y2), (25, 5), (25, 18.7))[0] for what, _, x, y, x2, y2 in copper(pcb, "VRAW") if what == "PCB_TRACK") - 0.75 - 0.25; out = []
    for end in ("C_main", "TP_VRAW"):              # a gate 1.55 mm wide: with 0.4 mm on both sides room for 0.5 mm, not for 0.8 or 1.5
        m = Mini("gate_" + end); m.no_vias(1, 1, 49, 39); m.part("BR1", ("VRAW", 10, 20), drill=1.5, size=3.0); m.part(end, ("VRAW", 40, 20)); m.part("X3", ("QE", 25, 3), ("QE", 25, 37), drill=0.8, size=1.6, inner=True)
        for layer in (F, IN2): m.track("QE", layer, (25, 3), (25, 20 - 0.775 - 0.25)); m.track("QE", layer, (25, 20 + 0.775 + 0.25), (25, 37))
        m.track("QE", F, (25, 3), (46, 3), (46, 37), (25, 37)); pcb = m.save(); was = copper(pcb, "VRAW"); left = fr.finish(pcb); w = min((mm(t.GetWidth()) for t in pcbnew.LoadBoard(pcb).GetTracks() if t.GetNetname() == "VRAW"), default=0)
        if end == "C_main": assert left == (1, 0) and copper(pcb, "VRAW") == was, f"{end}: left {left}, {w} mm wide"
        else: assert left == (0, 0) and w == 0.5, f"{end}: left {left}, {w} mm wide"
    return f"{near:.2f} mm from the signal; through a gap for 0.5 mm: a test point gets its link, the reservoir capacitor does not"

# ---- the star of the power ground, and everything after the router in one go ---------------
def star_board(name):
    m = Mini(name, 60, 40)
    m.part("T1", ("AC1", 8, 8), ("PGND", 8, 15), ("AC2", 8, 22), drill=1.2, size=2.5); m.part("C103", ("AC1", 16, 8), ("PGND", 16, 12)); m.part("C104", ("AC2", 16, 22), ("PGND", 16, 18))
    m.part("C_main", ("VRAW", 36, 8), ("PGND", 36, 16), drill=1.5, size=3.0); m.part("JP_BR", ("BR_NEG", 45, 34), ("PGND", 49, 34), drill=1.2, size=2.5)      # (right beside the output's ground)
    m.part("J_SPK", ("PGND", 53, 34), ("PGND", 53, 8), drill=1.2, size=2.5); m.part("R1", ("GND", 30, 30), ("QE", 33, 30)); m.part("R2", ("QE", 33, 25), ("GND", 30, 25))
    for box in ((12, 20.5, 25.5, 26.5), (12, 28.5, 25.5, 34.5), (12, 26.5, 17.75, 28.5), (19.75, 26.5, 25.5, 28.5)): m.no_vias(*box)      # (room for one via in the middle, out of reach of the stitching grid)
    return m
@test
def star():
    """split_ct / join_ct: the charging pulses keep a way of their own to the reservoir, and the board its netlist; finish, stitch and tidy repeat byte for byte"""
    pcb = star_board("star1").save(); b = pcbnew.LoadBoard(pcb); pcbnew.KIID.SeedGenerator(5); got = stitch.split_ct(b, pcb); pcbnew.SaveBoard(pcb, b)
    assert got and got[0] == 4 and got[2] == 2.5, f"split_ct: {got}"
    assert sorted(f"{fp.GetReference()}.{p.GetNumber()}" for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == "PGND_CT") == ["C103.2", "C104.2", "JP_BR.2", "T1.2"]
    twin = os.path.join(TMP, "star2", "smd"); shutil.copytree(os.path.dirname(pcb), twin); boards = [pcb, os.path.join(twin, "mini.kicad_pcb")]
    for tool in ("finish_routes", "stitch", "tidy_tracks"):          # each as build.sh calls it, twice at the same time
        P = [subprocess.Popen([sys.executable, "-B", os.path.join(HERE, tool + ".py"), "--in", f], env=dict(os.environ, PYTHONHASHSEED=str(k)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for k, f in enumerate(boards)]
        out = [p.communicate()[0] for p in P]; assert [p.returncode for p in P] == [0, 0], f"{tool}: exit {[p.returncode for p in P]}: {out[0][-400:]}"
        assert open(boards[0], "rb").read() == open(boards[1], "rb").read(), f"{tool}: two runs, two results"
    b = pcbnew.LoadBoard(pcb); assert drc(pcb) == (0, [], 0) and b.FindNet("PGND_CT") is None, f"DRC {drc(pcb)}"
    unused = [f"{fp.GetReference()}.{p.GetNumber()}" for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and not p.GetRemoveUnconnected()]; assert not unused, f"unused copper on the inner layers: {unused}"
    ct, rest = ("C103.2", "C104.2", "JP_BR.2"), ("C_main.2", "J_SPK.1", "J_SPK.2"); assert len(joined(b, "T1.2", *ct, *rest)) == 6
    run = [t for t in b.GetTracks() if t.GetNetname() == "PGND" and t.IsLocked()]; wide = [mm(t.GetWidth()) for t in run]; hub = pad(b, "C_main.2").GetPosition()
    last, = [t for t in run if hub in (t.GetStart(), t.GetEnd())]; b.Delete(last)      # without the last stretch the two sides must have nothing in common
    got_ = joined(b, "T1.2", *ct, *rest), joined(b, "C_main.2", "T1.2", *ct, *rest[1:]); assert got_ == (list(ct), list(rest[1:])), f"copper shared between the two sides of the power ground: {got_}"
    b = pcbnew.LoadBoard(pcb); G = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    solid = [(mm(q.x), mm(q.y)) for t in b.GetTracks() if t.GetNetname() != "GND" for q in (t.GetStart(), t.GetEnd(), (t.GetStart() + t.GetEnd()) / 2)] + [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for fp in b.GetFootprints() for p in fp.Pads()]
    far = max(min(math.dist((x, y), v) for v in G) for x in range(28, 57) for y in range(4, 37) if min(math.dist((x, y), s) for s in solid) > 4); assert far <= 6.1 and any(math.dist((18.75, 27.5), v) < 1 for v in G), f"free copper {far:.1f} mm from the next ground via, or a gap in the grid not filled"
    return f"run {got[1]:g} mm, {min(wide):g} mm wide, the only copper the two sides share; {len(G)} ground vias, none further than {far:.1f} mm; two runs identical"

# ---- traces that disturb each other -----------------------------------------------------
@test
def apart():
    """two nets that disturb each other are pulled apart, from track to track and from track to pad; where there is no other way nothing changes"""
    ask = f"""import sys; sys.path.insert(0, {HERE!r}); import math, pull_apart as p, pcbnew
def audit(pcb):      # stand-in for the circuit: the pair counts by its capacitance alone, the goal is MOST pF
    c = sum(p.xt.coupling(pcbnew.LoadBoard(pcb)).get(("QA", "QB"), {{}}).values()); dB = dict(dB=p.GOAL + 20 * math.log10(max(c, 1e-6) / MOST)); return dict(rows=[dict(a="QA", b="QB", pF=c, std=dB, hot=dB)])
p.xt.audit = audit; MOST = float(sys.argv.pop(1)); p.main()"""
    def pF(pcb): import crosstalk_audit; return sum(crosstalk_audit.coupling(pcbnew.LoadBoard(pcb)).get(("QA", "QB"), {}).values())
    def run(name, build, share, want):
        m = Mini(name); build(m); pcb = m.save(); assert drc(pcb) == (0, [], 0), f"{name}: DRC {drc(pcb)} to begin with"
        was, old = pF(pcb), open(pcb, "rb").read(); r = subprocess.run([sys.executable, "-B", "-c", ask, str(was * share), "--in", pcb], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); now = pF(pcb)
        assert r.returncode == want and drc(pcb) == (0, [], 0), f"{name}: exit {r.returncode}, {was:.4f} -> {now:.4f} pF, DRC {drc(pcb)}: {r.stdout[-300:]}"
        if want: assert open(pcb, "rb").read() == old and "left: QA - QB" in r.stdout, f"{name}: the board has changed"
        else: assert now <= was * share, f"{name}: {was:.4f} -> {now:.4f} pF"
        return f"{was:.4f} -> {now:.4f} pF"
    def beside(m): m.part("X1", ("QA", 5, 20), ("QA", 45, 20)); m.part("X2", ("QB", 5, 25), ("QB", 45, 25)); m.track("QA", F, (5, 20), (45, 20)); m.track("QB", F, (5, 25), (9.2, 20.8), (40.8, 20.8), (45, 25))
    def round_a_pad(m): m.part("X1", ("QA", 5, 20), ("QA", 45, 20)); m.part("X2", ("QB", 25, 17.5), drill=1.0, size=2.0); m.track("QA", F, (5, 20), (45, 20))      # (no track of QB at all)
    def corridor(m):
        m.no_vias(1, 1, 49, 39); m.part("X1", ("QA", 5, 20), ("QA", 45, 20)); m.part("X2", ("QB", 5, 21.2), ("QB", 45, 21.2)); m.track("QA", F, (5, 20), (45, 20)); m.track("QB", F, (5, 21.2), (8, 20.8), (42, 20.8), (45, 21.2))
        m.part("X3", ("QC", 3, 18.7), ("QC", 47, 22.5)); m.track("QC", F, (3, 18.7), (47, 18.7), (47, 22.5), (3, 22.5), (3, 18.7))
    return f"side by side {run('apart1', beside, 0.3, 0)}, round a pad {run('apart2', round_a_pad, 0.6, 0)}; in a corridor: reported, the file untouched ({run('apart3', corridor, 0.3, 3).split()[0]} pF)"

# ---- clearing up -------------------------------------------------------------------
@test
def centre():
    """track ends beside the centre of their pad, via or track get there; an unused via escape goes"""
    m = Mini("centre"); m.part("P1", ("QE", 10, 10), ("QE", 30, 10), size=1.6); m.track("QE", F, (10.4, 10.3), (29.7, 9.8))
    m.part("P2", ("QC", 10, 20)); m.part("P3", ("QC", 30, 20), drill=0.8, size=1.6, inner=True); m.via("QC", 20, 20); m.track("QC", F, (10, 20), (20, 20.15)); m.track("QC", IN2, (20, 20), (30, 20))
    m.part("P4", ("QB", 10, 30), ("QB", 30, 30), ("QB", 20, 36)); m.track("QB", F, (10, 30), (30, 30)); m.track("QB", F, (20, 36), (20, 30.2))
    m.part("P5", ("QF", 40, 10), ("QF", 40, 16)); m.track("QF", F, (40, 10), (40, 16)); m.track("QF", F, (40, 10), (44, 10)); m.via("QF", 44, 10)
    m.part("P6", ("QG", 4, 36), ("QG", 14, 36)); m.part("P7", ("QG", 5, 32), drill=0.8, size=1.6, inner=True); m.track("QG", F, (4, 36), (14, 36)); m.via("QG", 9, 35.61); m.track("QG", IN2, (9, 35.61), (5, 32))
    m.track("QG", F, (9, 35.61), (9, 36.03)); pcb = m.save()      # (a joint on the other track, 0.03 mm beside its centre line and 0.39 mm from the centre of a via)
    left = tidy.prune_dangling(pcb); assert left == 0 and len(copper(pcb, "QF")) == 1, copper(pcb, "QF")
    N = ("QE", "QC", "QB", "QG"); was = [copper(pcb, n) for n in N]; added, kept, a, z = tidy.tidy(pcb); off = lambda r: [r[k]["off_centre"] for k in ("pad", "via", "track")]
    assert off(a) == [2, 1, 2] and off(z) == [0, 0, 0] and drc(pcb) == (0, [], 0), f"off centre: {off(a)} -> {off(z)}, DRC {drc(pcb)}"
    assert all(set(w) <= set(copper(pcb, n)) for w, n in zip(was, N)), "a track was moved"
    return f"{kept} short pieces added, off centre {sum(off(a))} -> 0, DRC clean"

@test
def rings():
    """a closed ring is opened at its thinner side, with the vias and the crumbs of track that only served it"""
    m = Mini("rings"); m.part("P1", ("QE", 10, 25), drill=1.0, size=2.0); m.part("P2", ("QE", 40, 25), drill=1.0, size=2.0); m.track("QE", F, (10, 25), (40, 25), w=1.0)
    m.track("QE", F, (10, 25), (10, 15), (10, 10), (15.1, 10.05), (15, 10)); m.via("QE", 15, 10); m.track("QE", IN2, (15, 10), (35, 10)); m.via("QE", 35, 10); m.track("QE", F, (35, 10), (34.9, 10.1), (40, 10), (40, 25))
    m.part("P3", ("QE", 5, 15)); m.track("QE", F, (5, 15), (10, 15)); pcb = m.save()                       # (hangs on the ring: this piece of it has to stay)
    n = len(tidy.find_rings(pcbnew.LoadBoard(pcb))); assert n == 1, f"{n} rings to begin with"
    left = tidy.break_rings(pcb); b = pcbnew.LoadBoard(pcb); now = copper(pcb, "QE")
    assert left == 0 and not tidy.find_rings(b) and drc(pcb) == (0, [], 0) and len(joined(b, "P1.1", "P2.1", "P3.1")) == 2, f"left {left}, DRC {drc(pcb)}"
    assert len(now) == 3 and any(t[1:] == ("F.Cu", 10, 25, 40, 25) for t in now), now
    return f"{len(now)} tracks left, all three pads connected, DRC clean"

@test
def necks():
    """a strip of plane too thin to rely on, and a track that only brushes its pad"""
    m = Mini("necks", thin=0.1); m.part("P1", ("QE", 20, 20), drill=1.0, size=1.6); m.part("P2", ("QC", 21.85, 20), drill=1.0, size=1.6)             # (0.15 mm of In1 between the two holes' openings)
    m.part("P3", ("QF", 10, 30), ("QF", 10, 10)); m.track("QF", F, (10, 10), (10, 29.26)); pcb = m.save()                                                    # (its round end reaches 0.01 mm into the pad)
    n = drc(pcb)[2]; assert n >= 2, f"only {n} narrow connection(s) to begin with"
    left = tidy.close_necks(pcb); assert left == 0 and drc(pcb) == (0, [], 0), f"left {left}, DRC {drc(pcb)}"
    return f"{n} -> 0, DRC clean"

# ---- what the autorouter is told ---------------------------------------------------------
@test
def told():
    """the router gets the two signal layers, the via cost and the clearances of both boards' rule files; its blind vias become through vias"""
    for p, f in (("smd", "smd/cambridge_reverb_smd"), ("tht", "cambridge_reverb")):
        rules = open(os.path.join(KICAD, f + ".kicad_dru")).read(); want = route_board.CLASS_CLEARANCE_UM[p]
        for rule, cls in (("hc_to_signal", "HighCurrent"), ("tank_drive_to_return", "TankDrive")):
            um = round(1000 * float(re.search(rule + r"\b.*?\(constraint clearance \(min ([\d.]+)mm\)\)", rules, re.S).group(1))); assert um == want[cls], f"{p}: {rule} asks {um} um, the router is given {want[cls]}"
        hiz = next(c["clearance"] for c in json.load(open(os.path.join(KICAD, f + ".kicad_pro")))["net_settings"]["classes"] if c["name"] == "HiZ"); assert round(1000 * hiz) == want["HiZ"], (p, hiz)
    m = Mini("told"); m.part("X1", ("VRAW", 10, 10), ("GUITAR_IN", 14, 10), ("TKDRV", 18, 10), ("GND", 22, 10)); m.part("X2", ("VRAW", 10, 30), ("GUITAR_IN", 14, 30), ("TKDRV", 18, 30), ("GND", 22, 30)); pcb = m.save()
    dsn = os.path.join(TMP, "told", "board.dsn"); b = pcbnew.LoadBoard(pcb); assert pcbnew.ExportSpecctraDSN(b, dsn)
    assert "In1.Cu" in open(dsn).read(); route_board.inject_autoroute_settings(dsn, pcb, ["F.Cu", "In2.Cu"], ["In1.Cu", "B.Cu"], 50); txt = open(dsn).read()
    assert "In1.Cu" not in txt and "B.Cu" not in txt and re.findall(r"\(layer (\S+)\s*\(type signal\)\s*\(property\s*\(index (\d)\)", txt) == [("F.Cu", "0"), ("In2.Cu", "1")], "the layers"
    assert "(via_costs 50)" in txt, "the via cost"; got = {c: int(re.search(rf"\(class {c} .*?\(clearance (\d+)\)", txt, re.S).group(1)) for c in ("HighCurrent", "HiZ", "TankDrive")}; assert got == route_board.CLASS_CLEARANCE_UM["smd"], got
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_BLIND_BURIED); v.SetLayerPair(F, IN2); b.Add(v); route_board.through_vias(b); assert (v.GetViaType(), v.BottomLayer()) == (pcbnew.VIATYPE_THROUGH, B), "a via that ends on In2 is left"
    return "F.Cu, In2.Cu; via cost 50; " + ", ".join(f"{c} {um} um" for c, um in sorted(got.items()))

@test
def answer():
    """what the router hands back comes onto the board, its blind vias made through and its crumbs left out; its saved session, read again, gives the same file"""
    m = Mini("answer"); m.part("X1", ("GUITAR_IN", 10, 10)); m.part("X2", ("GUITAR_IN", 30, 20)); m.part("X3", ("VRAW", 40, 30), ("TKDRV", 45, 30)); pcb = m.save(); placed = open(pcb, "rb").read(); ses = os.path.join(TMP, "answer", "by_hand.ses")
    wire = lambda layer, *pts: f"(wire (path {layer} 3000 {' '.join(f'{x}0000 -{y}0000' for x, y in pts)}))"; via = lambda x, y: f'(via "Via[0-3]_800:400_um" {x}0000 -{y}0000)'
    with open(ses, "w") as f:
        f.write('(session board (base_design board) (placement (resolution um 10)) (was_is) (routes (resolution um 10) (parser (host_cad "KiCad\'s Pcbnew") (host_version "8"))\n'
                '(library_out (padstack "Via[0-3]_800:400_um" (shape (circle F.Cu 8000 0 0)) (shape (circle In2.Cu 8000 0 0)) (attach off)))\n(network_out (net GUITAR_IN '
                + " ".join((wire("F.Cu", (10, 10), (20, 10)), via(20, 10), wire("In2.Cu", (20, 10), (20, 20)), via(20, 20), wire("F.Cu", (20, 20), (30, 20)), wire("F.Cu", (30, 20), (30, 20)))) + "))))\n")
    stand_in = f"import sys; sys.path.insert(0, {HERE!r}); import route_board as r; r.router_problems = lambda: []; r.wrap_display = lambda cmd: ['cp', {ses!r}, cmd[cmd.index('-do') + 1]]; r.main()"      # (for the router: a copy of that session)
    def run(*cmd):          # each in a process of its own, as in build.sh: KiCad draws other identifiers when it has loaded a board before
        open(pcb, "wb").write(placed); r = subprocess.run([sys.executable, "-B", *cmd, "--in", pcb, "--work", os.path.join(TMP, "answer", "work")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert r.returncode == 0, r.stdout[-400:]; return open(pcb, "rb").read()
    told = lambda: re.findall(r"\(via_costs (\d+)\)", open(os.path.join(TMP, "answer", "work", "board.dsn")).read())
    run("-c", stand_in, "--via-cost", "40"); assert set(told()) == {"40"}, f"--via-cost 40: the router is told {told()}"
    first = run("-c", stand_in); assert set(told()) == {"60"}, told(); got = copper(pcb, "GUITAR_IN"); assert drc(pcb) == (0, [], 0) and [t[0] for t in got] == ["PCB_TRACK"] * 3 + ["PCB_VIA"] * 2, f"DRC {drc(pcb)}, {got}"
    assert all(t.GetViaType() == pcbnew.VIATYPE_THROUGH for t in pcbnew.LoadBoard(pcb).GetTracks() if t.GetClass() == "PCB_VIA"), "a blind via is left"
    assert run(os.path.join(HERE, "route_board.py"), "--ses", ses) == first, "the same session read with --ses: another file"
    return "3 tracks, 2 through vias, DRC clean; twice the same file"

# ---- the generated board -----------------------------------------------------------------
@functools.cache
def generated():
    """The SMD schematic and placed board, made twice at the same time from the sources alone, the second time with a file more in the footprint library; returns the two kicad folders."""
    dirs = [os.path.join(TMP, n, "kicad") for n in ("made", "made a 2nd time")]; P = []
    for k, d in enumerate(dirs):
        shutil.copytree(KICAD, d, ignore=shutil.ignore_patterns("*.kicad_pcb", "*.kicad_sch", "*.kicad_prl", "reports", "routing", "gerbers", "golden", "*.jar", "__pycache__", "fp-info-cache"))
        if k: lib = os.path.join(d, "footprints", "cambridge_reverb.pretty"); shutil.copy(os.path.join(lib, "VTL5C1.kicad_mod"), os.path.join(lib, "A_file_that_nobody_uses.kicad_mod"))
        cmd = " && ".join(f'"{sys.executable}" -B gen/{t}.py --profile smd' for t in ("gen_kicad", "gen_pcb"))
        P.append(subprocess.Popen(cmd, shell=True, cwd=d, env=dict(os.environ, PYTHONHASHSEED=str(k + 1)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = [p.communicate()[0] for p in P]; assert [p.returncode for p in P] == [0, 0], "the generators failed:\n" + "\n".join(o[-600:] for o in out)
    return dirs

@test
def twice():
    """the generators write the same bytes every time, wherever the tree lies and whatever else is in the footprint library"""
    def files(d): return {os.path.relpath(os.path.join(r, f), d): open(os.path.join(r, f), "rb").read() for r, _, fs in os.walk(d) for f in fs if not r.startswith(os.path.join(d, "gen"))}
    a, b = map(files, generated()); differ = sorted(f for f in a.keys() | b.keys() if a.get(f) != b.get(f) and "nobody_uses" not in f); assert not differ, f"not the same: {', '.join(differ)}"
    assert "smd/cambridge_reverb_smd.kicad_pcb" in a; return f"{len(a)} files, {sum(map(len, a.values())) / 1e6:.1f} MB"

@test
def linked():
    """every part on the board is tied to its symbol, as KiCad's own netlist has it; holes and fiducials are "board only\""""
    import xml.etree.ElementTree as ET
    d = os.path.join(generated()[0], "smd"); net = os.path.join(TMP, "links.xml"); subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", net, os.path.join(d, "cambridge_reverb_smd.kicad_sch")], check=True, capture_output=True)
    want = {c.get("ref"): c.find("sheetpath").get("tstamps") + c.find("tstamps").text for c in ET.parse(net).iter("comp")}; n = free = 0
    for fp in pcbnew.LoadBoard(os.path.join(d, "cambridge_reverb_smd.kicad_pcb")).GetFootprints():
        ref, path = fp.GetReference(), fp.GetPath().AsString()
        if ref in want: assert path == want[ref] and fp.GetSheetfile(), f"{ref}: linked to {path or 'nothing'}, its symbol is {want[ref]}"; n += 1
        else: assert fp.GetAttributes() & pcbnew.FP_BOARD_ONLY and fp.GetFPIDAsString().count(":") == 1, f"{ref} has no symbol and is not marked as board only"; free += 1
    return f"{n} parts linked, {free} board only"

@test
def names():
    """every name on the silkscreen stands nearest to its own part, and two exchanged names are noticed"""
    import gen_pcb as G
    G.configure("smd"); pcb = os.path.join(generated()[0], "smd", "cambridge_reverb_smd.kicad_pcb"); b = pcbnew.LoadBoard(pcb); D = G.name_distances(b); bad = G.label_problems(b, distances=D); assert not bad, bad
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}; clear = lambda r: D[r][1] - D[r][0]; _, r, k = max((min(clear(r), clear(k)), r, k) for r, (_, _, k) in D.items() if r[:2] == k[:2] == "R_" and k in D)
    p, q = fps[r].Reference(), fps[k].Reference(); a, c = p.GetPosition(), q.GetPosition(); p.SetPosition(c); q.SetPosition(a)
    bad = {x.split(":")[0] for x in G.label_problems(b)}; assert {r, k} <= bad, f"{r} and {k} exchanged, noticed: {sorted(bad)}"
    return f"{len(D)} names, the closest call {min(o - w for w, o, _ in D.values()):.2f} mm; {r} and {k} exchanged: noticed"

@test
def refuse():
    """a board too small for the parts, or a footprint that does not exist: an error that says so, and the old board stays"""
    d = generated()[0]; pcb = os.path.join(d, "smd", "cambridge_reverb_smd.kicad_pcb"); was = open(pcb, "rb").read()
    def run(code): r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, 'gen'); import gen_pcb as G; " + code + "; G.main()"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); return r.returncode, r.stdout
    rc, said = run("G.PROFILES['smd'].update(BW=160.0, BH=100.0); G.configure('smd')"); size = re.search(r"do find a place.*?: (\d+ x \d+ mm)", said)
    assert rc not in (0, 139) and "do not fit on 160 x 100 mm" in said and size, f"exit {rc}: {said[-300:]}"
    r2, s2 = run("G.configure('smd'); G.HOLE_FP = 'MountingHole:NoSuchHole'"); assert r2 not in (0, 139) and "NoSuchHole" in s2, f"exit {r2}: {s2[-300:]}"
    assert open(pcb, "rb").read() == was, "the old board was overwritten"
    return f"160 x 100 mm refused, {size.group(1)} named; a missing footprint named; old board untouched"

# ---- the two shell scripts, on a tree of stand-ins ---------------------------------------------
def tree(name, files):
    d = os.path.join(TMP, name); shutil.rmtree(d, ignore_errors=True)
    for f, text in files.items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)
        if f.startswith("bin/"): os.chmod(p, 0o755)
    return d
def shell(d, *cmd, **env):
    r = subprocess.run(["bash", *cmd], cwd=d, env={**os.environ, "PATH": os.path.join(d, "bin") + os.pathsep + os.environ["PATH"], "TMPDIR": os.path.join(d, "tmp"), "PYTHONPATH": os.path.join(d, "fake"), **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout

KICAD_CLI = r'''#!/usr/bin/env bash
# answers for kicad-cli:  $ERC / $DRC = ok, found, or crash (exit 3, nothing written)
[ "$1" = version ] && { echo "${VERSION:-8.0.9}"; exit; }
while [ $# -gt 0 ]; do case "$1" in erc|drc) what=$1;; -o) out=$2;; esac; shift; done
if [ $what = erc ]; then how=${ERC:-ok}; else how=${DRC:-ok}; fi
[ $how = crash ] && { echo "Segmentation fault"; exit 3; }
if [ $what = erc ]; then echo "ERC report" > "$out"; [ $how = ok ] && exit; echo "[pin_not_connected]: Pin not connected" >> "$out"; exit 5; fi
[ $how = found ] && open='{"description": "", "items": [{"description": "Pad 1"}, {"description": "Pad 2"}]}'
echo "{\"date\": \"now\", \"violations\": [], \"unconnected_items\": [${open:-}]}" > "$out"
'''
@test
def check():
    """check.sh: exit 0 only when both checks ran and found nothing, and no report of an earlier run is left"""
    d = tree("check", {"kicad/gen/check.sh": open(os.path.join(HERE, "check.sh")).read(), "bin/kicad-cli": KICAD_CLI, "tmp/x": "", "kicad/smd/cambridge_reverb_smd.kicad_pcb": "", "kicad/reports/x": ""})
    erc, rep = (os.path.join(d, "kicad", "reports", f) for f in ("smd-erc.rpt", "smd-drc.json")); out = []
    for env, want in (({}, 0), ({"ERC": "found"}, 1), ({"DRC": "found"}, 1), ({"ERC": "crash"}, 1), ({"DRC": "crash"}, 1)):
        for f in (erc, rep): open(f, "w").write("OLD")
        rc, said = shell(d, "kicad/gen/check.sh", "smd", **env); left = [os.path.basename(f) for f in (erc, rep) if os.path.exists(f) and open(f).read() == "OLD"]
        assert rc == want and not left and ("DID NOT RUN" in said) == ("crash" in env.values()), f"{env}: exit {rc}, old reports left {left}\n{said}"
        out.append(f"{' '.join('='.join(q) for q in env.items()) or 'clean'} -> {rc}")
    rc, said = shell(d, "kicad/gen/check.sh", "smd", "--placed", DRC="found"); assert rc == 0, f"--placed: exit {rc}"
    return ", ".join(out)

@test
def tongue():
    """on a German desktop KiCad still answers the gate, check.sh and build.sh in English (its report is compared word for word)"""
    d = os.path.join(TMP, "tongue"); os.makedirs(d); out = os.path.join(d, "erc"); sch = os.path.join(KICAD, "power_amp_classa.kicad_sch"); erc = ["kicad-cli", "sch", "erc", "-o", out, sch]
    if not shutil.which("localedef"): return "not tried: no localedef here to make a German locale with"
    subprocess.run(["localedef", "-i", "de_DE", "-f", "UTF-8", os.path.join(d, "de_DE.UTF-8")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env = {k: v for k, v in os.environ.items() if k != "LC_ALL"}; env.update(LANG="de_DE.UTF-8", LC_MESSAGES="de_DE.UTF-8", LANGUAGE="de", LOCPATH=d)
    def first(*cmd):
        if os.path.exists(out): os.remove(out)
        r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); assert os.path.exists(out), r.stdout[-300:]; return open(out, encoding="utf-8").readline().split(" (")[0].strip("\ufeff")
    plain = first(*erc)
    if plain == "ERC report": return "not tried: this KiCad speaks only English"
    head = {f: open(os.path.join(HERE, f)).read().split(end)[0] for f, end in (("check.sh", "\ncd "), ("build.sh", "\nmain() {"))}          # (what each of them sets before its first command)
    said = {"gate.py": first(sys.executable, "-c", f"import sys; sys.path.insert(0, {HERE!r}); import gate; gate.sh({erc!r})"), **{f: first("bash", "-c", t + "\n" + subprocess.list2cmdline(erc)) for f, t in head.items()}}
    assert set(said.values()) == {"ERC report"}, f"KiCad alone: '{plain}'; {said}"; return f"KiCad alone: '{plain}'; through " + ", ".join(said) + ": 'ERC report'"

STAND_IN = r'''
import os, sys
COMPONENTS = []; NEW = {"gen_kicad": "kicad/smd/b.kicad_sch", "gen_pcb": "kicad/smd/cambridge_reverb_smd.kicad_pcb", "gen_bom": "bom/bom-smd.csv", "crosstalk_audit": "kicad/reports/crosstalk-smd.md", "rf_audit": "kicad/reports/rf-smd.md",
                        "names": "kicad/smd/cambridge_reverb_smd.kicad_pcb", "fab_jlcpcb": "production/smd/x-gerbers.zip", "verify": "kicad/reports/verify-smd.txt"}
def set_profile(p): pass
def build(): pass
def Context(p): pass
def run(rep, ctx): pass
class Report: rows = [0] * 0; fail = 0
def run_drc(pcb): return {"unconnected_items": [0] * int(os.environ.get("LINKS", 0)), "violations": []}
if __name__ == "__main__":
    me, a = os.path.basename(sys.argv[0])[:-3], sys.argv[1:]
    if "--check" in a: sys.exit()
    if "--names" in a: me = "names"
    if me == "route_board":
        w = a[a.index("--work") + 1]; os.makedirs(w)
        for e in ("dsn", "ses", "log"): open(w + "/board." + e, "w").close()
    if me == "verify": print("zip:", *(f for f in os.listdir("production/smd") if f.endswith(".zip")))
    if me in NEW: open(NEW[me], "a" if me == "names" else "w").write("new\n")
    if os.environ.get("FAIL") == me: print("something went wrong"); sys.exit(int(os.environ.get("CODE", 1)))
'''
@test
def chain():
    """build.sh: a failure at any stage ends it with exit code 1; no half new tree, no Gerber file under its final name that the gate has not passed"""
    G, R, pcb, ZIP, NOT = "kicad/gen/", "kicad/reports/", "kicad/smd/cambridge_reverb_smd.kicad_pcb", "production/smd/x-gerbers.zip", "production/smd/x-gerbers-NOT-VERIFIED.zip"
    files = {G + "build.sh": open(os.path.join(HERE, "build.sh")).read(), G + "check.sh": 'echo "new" > kicad/reports/smd-drc.json; [ "${FAIL:-}" != "check${2:-}" ]\n', "bin/kicad-cli": KICAD_CLI, "bin/ngspice": "#!/bin/sh\n", "tmp/x": "", "spice/x.cir": "", "README.md": "",
             "fake/numpy.py": "", "fake/scipy/__init__.py": "", "fake/scipy/ndimage.py": "", "fake/PIL/__init__.py": "", "fake/PIL/ImageFont.py": "", "fake/pcbnew.py": "def GetBuildVersion(): return '8.0.9'\n",
             pcb: "old\n", pcb[:-3] + "pro": "old\n", pcb[:-3] + "dru": "old\n", "bom/bom-smd.csv": "old\n", ZIP: "old\n", **{R + f: "old\n" for f in ("smd-erc.rpt", "smd-drc.json", "crosstalk-smd.md", "rf-smd.md", "verify-smd.txt")}}
    for t in {"gate", "layout_checks", *re.findall(r"kicad/gen/(\w+)\.py", files[G + "build.sh"])}: files[G + t + ".py"] = STAND_IN
    def state(d): return {f: open(os.path.join(d, f)).read() for f in (os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs) if not f.startswith(("kicad/routing", "tmp", "fake"))}
    def case(want, words, *args, **env):
        d = tree("chain", files); was = state(d); rc, said = shell(d, G + "build.sh", "smd", *args, **env); now = state(d); what = " ".join((*args, *(f"{k}={v}" for k, v in env.items()))) or "no fault"
        assert rc == want and all(w in said for w in words), f"{what}: exit {rc}, expected {want} and {words}\n{said}"
        assert os.listdir(os.path.join(d, "tmp")) == ["x"], f"{what}: left in the temporary folder"
        return was, now, what
    was, now, _ = case(0, ("ROUTED", "built and verified", "zip: x-gerbers-NOT-VERIFIED.zip")); assert now[pcb] == "new\nnew\n" and now[ZIP] == "new\n" and NOT not in now and "old\n" not in [now.get(R + f) for f in ("smd-drc.json", "verify-smd.txt")], now
    early = [("schematics", "gen_kicad"), ("Class-A sheet", "gen_classa"), ("placement", "gen_pcb"), ("parts lists", "gen_bom"), ("rules, before routing", "check--placed"), ("autoroute", "route_board"), ("close the open links", "finish_routes"), ("pull traces apart", "pull_apart"), ("stitch the grounds", "stitch"), ("tidy the tracks", "tidy_tracks")]
    for stage, tool in early:
        was, now, what = case(1, ("STOPPED at: " + stage, "Nothing in this tree has changed"), FAIL=tool); assert now == was, f"{what}: changed {[f for f in now if now[f] != was.get(f)]}"
    was, now, what = case(1, ("STOPPED at: routing: 2 open", "via cost 70 is not good enough"), FAIL="finish_routes", CODE="3", LINKS="2"); assert now == was, what
    late = [("part names", "names"), ("rules, finished board", "check"), ("crosstalk audit", "crosstalk_audit"), ("RF audit", "rf_audit"), ("order package", "fab_jlcpcb"), ("gate", "verify")]
    new = [n for n in re.findall(r'\bstage (?:-l )?"([^"]+)"', files[G + "build.sh"]) if not n.startswith((*(n for n, _ in early + late), "rules, the board as it is"))]; assert not new, f"build.sh has stages that this test lets nothing go wrong in: {new}"
    for stage, tool in late:
        was, now, what = case(1, ("ROUTED", "STOPPED at: " + stage, "not verified"), FAIL=tool); assert now[pcb].startswith("new") and ZIP not in now and (NOT in now) == (tool in ("fab_jlcpcb", "verify")), f"{what}: {[f for f in now if f.startswith('production')]}"
        assert not [f for f, t in now.items() if f.startswith(R) and t == "old\n" and f != R + "smd-erc.rpt"], f"{what}: a report of the old board is left"
    was, now, what = case(2, ("cannot start", "KiCad 8: kicad-cli is version 7.0.11"), VERSION="7.0.11"); assert now == was, what
    was, now, what = case(1, ("STOPPED at: rules, the board as it is",), "--no-route", FAIL="check"); assert now == was, what
    return f"{len(early) + len(late) + 3} faults, each named; before the board is complete nothing changes, after it only a NOT-VERIFIED Gerber file"

@test
def decks():
    """spice/run_all.sh: exit 0 and a results file only for a deck without an error; every other deck is named, with what ngspice said"""
    deck = "* a divider\nV1 a 0 DC 10\nR1 a b 1k\nR2 b 0 1k\n.control\nop\n{0}\nlet out = v(b)\nprint out\nquit\n.endc\n.end\n"; run_all = open(os.path.join(HERE, "..", "..", "spice", "run_all.sh")).read(); out = []
    for name, line, want, words in (("good", "", 0, "1 decks run"), ("measure", "tran 1u 1m\nmeas tran x when v(b)=99", 1, "failed"), ("vector", "let y = v(nothing)", 1, "not available"), ("silent", "quit", 1, "the deck printed no result")):
        d = tree("decks", {"spice/run_all.sh": run_all, f"spice/{name}.cir": deck.format(line)}); r = subprocess.run(["bash", "spice/run_all.sh", "--decks"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        t = open(os.path.join(d, "spice", "results", name + ".txt")).read(); assert r.returncode == want and words in r.stdout and (f"FAILED: {name}" in r.stdout) == ("!!" in t) == bool(want), f"{name}: exit {r.returncode}\n{r.stdout}\n--- {name}.txt\n{t}"
        if name == "good": assert "out = 5.0" in t, t
        out.append(f"{name} -> {r.returncode}")
    d = tree("decks", {"spice/run_all.sh": run_all, "spice/good.cir": deck.format(""), "spice/results/gone.txt": "a result of a deck that is no longer there\n"}); r = subprocess.run(["bash", "spice/run_all.sh", "--decks"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert r.returncode == 1 and "without a deck, delete them: gone.txt" in r.stdout, r.stdout; return ", ".join(out) + ", a result without a deck -> 1"

def main():
    global TMP
    if not __debug__: sys.exit("selftest.py tests with assert: run it without -O and without PYTHONOPTIMIZE")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0]); ap.add_argument("names", nargs="*", metavar="NAME", help="only these tests"); ap.add_argument("--list", action="store_true", help="show the names and end")
    a = ap.parse_args(); unknown = set(a.names) - {n for n, _ in TESTS}
    if unknown: sys.exit(f"no such test: {', '.join(sorted(unknown))}")
    if a.list: print("\n".join(f"{n:8s} {f.__doc__}" for n, f in TESTS)); return
    TMP = tempfile.mkdtemp(prefix="selftest-"); os.environ["KICAD_CONFIG_HOME"] = os.path.join(TMP, "config"); os.mkdir(os.environ["KICAD_CONFIG_HOME"]); bad = 0; todo = [t for t in TESTS if not a.names or t[0] in a.names]
    chatter = os.open(os.path.join(TMP, "chatter"), os.O_CREAT | os.O_WRONLY); stderr = os.dup(2); faulthandler.enable(stderr); os.dup2(chatter, 2)      # KiCad's "Debug: ..." lines come from its C++ side, past Python's streams
    try:
        for name, f in todo:
            t0 = time.time(); said = io.StringIO()
            try:
                with contextlib.redirect_stdout(said): result = f()
                print(f"ok    {name:8s} {time.time() - t0:5.1f} s  {f.__doc__}\n                      {result}", flush=True)
            except (Exception, SystemExit) as e:
                bad += 1; print(f"FAIL  {name:8s} {time.time() - t0:5.1f} s  {f.__doc__}\n" + textwrap.indent(f"{type(e).__name__}: {e}\n" + "".join(said.getvalue().splitlines(True)[-12:]), " " * 22), flush=True)
    finally: os.dup2(stderr, 2); shutil.rmtree(TMP, ignore_errors=True)
    print(f"{len(todo) - bad} of {len(todo)} tests passed"); sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
