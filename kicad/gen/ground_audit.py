#!/usr/bin/env python3
"""Ground-return audit: where the big currents flow in the ground copper, and what that
costs in hum and stability.

A ground plane is not an equipotential. The rectifier refills the reservoir capacitor in
short pulses of several times the average current, and the loudspeaker current returns
through the same copper. Each produces microvolts of drop across the planes, and whatever
part of that drop lies BETWEEN the two ground references of a stage is amplified like
signal -- behind the input jack by a few hundred to a few thousand times.

One resistor network per board (one sparse factorisation, everything else by superposition):
  * the signal-ground planes and the pour, rasterised from the filled zones, joined by every
    ground via;
  * the routed ground nets (PGND, SPK_N, TANK_G) as the tracks they are (track_graph.py):
    a raster would merge tracks that only pass each other (errata #58);
  * the 0R links between them.
Gains and node impedances come from the board's own values and nets (ac_model.py), at every
harmonic of the ripple, all controls at maximum. For each current it reports what arrives at the
loudspeaker, and adds the other ways the ripple gets there: through the bias divider and the
regulator, and through the LM1875 itself, whose supply rejection is finite.

    python3 kicad/gen/ground_audit.py --board kicad/smd/cambridge_reverb_smd.kicad_pcb \
            [--md report.md] [--json out.json] [--png map.png]

What it is not: a field solver, or a measurement. It is a DC / audio-frequency sheet model (skin
depth at 1 kHz is 2 mm, 60x the copper thickness), typical parts, and the transformer is a
resistance. Magnetic pick-up is not in it. Good for comparing layouts and for the order of
magnitude; the bench decides the rest.
"""
import sys, os, json, math, argparse
import numpy as np
from PIL import Image, ImageDraw
from scipy import sparse
from scipy.sparse import linalg as sla
from scipy.sparse import csgraph
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from track_graph import RHO, THICK, STACK, NetGraph, barrel_ohm
from ac_model import Amp, SPEAKER_OHM, FUSE_OHM, number

PX = 0.25                 # cell of the plane raster, mm
SUB = 2                   # raster oversampling per cell (a cell conducts when >= half of it is copper)
# The ground SYSTEM: the signal ground (planes), the power ground, the speaker return and the
# tank's input shield, joined by the links below. A wire link soldered into R_spk_rtn is 3 mohm; a
# 0805 "0R" chip is 50 mohm at most and typically 20. Boards before errata #32 have one net, GND.
GROUND_NETS = ["GND", "PGND", "SPK_N", "TANK_G"]
LINK_OHM = {"R_spk_rtn": 0.003, "R_gnd": 0.02, "R_tg": 10.0}      # R_tg: the loop breaker of errata #41
R_GND_RANGE = (0.0, 0.02, 0.05)

# ---- the currents in the ground copper: name -> ([(into the copper at, out of it at, share)], what)
LOOPS = {
  "charge-CT":  ([("C_main.2", "T1.2", 1.0)], "reservoir charging pulses, centre-tapped transformer (default build)"),
  "charge-BR":  ([("C_main.2", "JP_BR.2", 1.0)], "reservoir charging pulses, single winding + JP_BR fitted"),
  "prefilter":  ([("C_filt1.2", "C_main.2", 0.5), ("C_filt2.2", "C_main.2", 0.5)], "ripple current of the 100 R / 2000 uF pre-filter"),
  "speaker":    ([("LS1.2", "C_main.2", 1.0)], "loudspeaker return, positive half-cycle (supply -> IC -> speaker -> reservoir)"),
  "speaker-IC": ([("LS1.2", "IC_PA.3", 1.0)], "loudspeaker return, negative half-cycle (C_out -> IC ground pin -> speaker)"),
}
REF = "C_gain.2"                 # the power amplifier's feedback ground: what "the same potential" means below
# ---- the rectifier
MAINS_HZ = 50.0                  # the worse case: 20 % more ripple than at 60 Hz
V_SEC_PK = 25.0 * math.sqrt(2)   # each half of the secondary, no load (AnTek AS-0524 at 120 V)
R_SRC = 1.72                     # ohm per half winding with the primary's share (its load and short-circuit tests; docs/09)
V_DIODE = 0.85
I_IDLE = 0.10                    # A: LM1875 70 mA + 17 V rail 26 mA + bleeder and bias 4 mA
I_FULL, I_CLIP = 0.64, 0.90      # A average at full power and overdriven: 0.62 and 0.82 A with 132 V mains (F1_mean in spice/results/full_amp.txt), rounded up
NHARM = 40                       # harmonics of 2 x mains: up to 4 kHz
# ---- the LM1875's supply rejection, referred to its input (TI SNAS524A p.3, 1 kHz): typical, tested limit
PSRR_VCC, PSRR_VEE = (95.0, 52.0), (83.0, 52.0)
P_REF_V = 8.8                    # Vrms at the speaker at full power: 9.7 W (power.120V.sustained in spice/results/full_amp.txt)
SPK_SENS = 97.0                  # dB SPL at 1 W / 1 m, a typical 10 in guitar speaker (assumed)
FEEDBACK_HZ = (50.0, 100.0, 200.0, 500.0, 1000.0, 2000.0, 3000.0, 5000.0, 10000.0, 20000.0)

def mm(v): return pcbnew.ToMM(v)

def rnd(x, digits=2):
    """`digits` significant figures: more than the model can carry only invites comparisons. Never -0.0."""
    if x == 0 or not math.isfinite(x): return 0.0 if x == 0 else x
    return round(float(x), digits - 1 - math.floor(math.log10(abs(x)))) + 0.0

def dB(x): return round(20 * math.log10(max(abs(x), 1e-15)), 1) + 0.0

def raster_poly_set(ps, W, H, x0, y0, px):
    img = Image.new("1", (W, H), 0); d = ImageDraw.Draw(img)
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        pts = [((mm(o.CPoint(k).x) - x0) / px, (mm(o.CPoint(k).y) - y0) / px) for k in range(o.PointCount())]
        if len(pts) >= 3: d.polygon(pts, fill=1)
        for h in range(ps.HoleCount(i)):
            ho = ps.Hole(i, h)
            pts = [((mm(ho.CPoint(k).x) - x0) / px, (mm(ho.CPoint(k).y) - y0) / px) for k in range(ho.PointCount())]
            if len(pts) >= 3: d.polygon(pts, fill=0)
    return img

def a_weight(f):
    f2 = f * f
    ra = (12194.0 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    return ra * 10 ** (2.0 / 20)

def rectifier(i_load, c_res, steps=2000, halves=60):
    """Full-wave rectifier into the reservoir, settled: {peak and rms of the charging current, ripple V rms, and the
    charging current's harmonics at 2f, 4f, ... as complex amplitudes}."""
    dt = 0.5 / MAINS_HZ / steps; s = [V_SEC_PK * math.sin(math.pi * k / steps) - V_DIODE for k in range(steps)]
    v = V_SEC_PK - V_DIODE - 2 * i_load * R_SRC
    for _ in range(halves):
        i_d, v_c = [], []
        for x in s:
            i = max(0.0, (x - v) / R_SRC); v += (i - i_load) * dt / c_res; i_d.append(i); v_c.append(v)
    i_d, v_c = np.array(i_d), np.array(v_c); spec = np.fft.rfft(i_d) / steps * 2
    return dict(peak=float(i_d.max()), rms=float(np.sqrt((i_d ** 2).mean())), ripple=float(v_c.std()), harmonics=[complex(spec[m]) for m in range(1, NHARM + 1)])

class Net:
    """The ground copper of one board as a resistor network. Poured nets are sheets of cells, one per (net, layer); routed nets are track graphs."""
    def __init__(self, board, px=PX):
        self.px = px
        b = self.board = pcbnew.LoadBoard(board) if isinstance(board, str) else board
        edge = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edge); bb = edge.BBox()      # the outline itself, without its line width
        self.x0, self.y0, self.bw, self.bh = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetWidth()), mm(bb.GetHeight())
        self.W, self.H = int(round(self.bw / px)) + 1, int(round(self.bh / px)) + 1
        fw, fh, fpx = self.W * SUB, self.H * SUB, px / SUB
        self.nets = [n for n in GROUND_NETS if b.FindNet(n) is not None]
        cu = [l for l in STACK if b.IsLayerEnabled(b.GetLayerID(l))]
        imgs, draws = {}, {}
        def sheet(net, layer):
            k = (net, layer)
            if k not in imgs:
                imgs[k] = Image.new("1", (fw, fh), 0); draws[k] = ImageDraw.Draw(imgs[k])
            return draws[k]
        def disc(net, layer, x, y, r):
            cx, cy = (x - self.x0) / fpx, (y - self.y0) / fpx
            sheet(net, layer).ellipse([cx - r / fpx, cy - r / fpx, cx + r / fpx, cy + r / fpx], fill=1)
        zone_layer = {}
        for z in b.Zones():
            net, layer = z.GetNetname(), b.GetLayerName(z.GetLayer())
            if z.GetIsRuleArea() or net not in self.nets or layer not in cu: continue
            img = raster_poly_set(z.GetFilledPolysList(z.GetLayer()), fw, fh, self.x0, self.y0, fpx)
            sheet(net, layer); imgs[(net, layer)] = Image.fromarray(np.array(img) | np.array(imgs[(net, layer)])); draws[(net, layer)] = ImageDraw.Draw(imgs[(net, layer)])
            zone_layer.setdefault(net, []).append(layer)
        self.graphs = {n: NetGraph(b, n) for n in self.nets if n not in zone_layer}
        # a through-hole pad of a poured net is copper on the layer whose zone connects it (In1 on the
        # four-layer boards, else the bottom pour) -- on the other planes it is an island
        self.pads = {}                    # "REF.pad" -> (net, x, y, [layers])
        self.lands = []                   # (net, layer, x0, y0, x1, y1, round) in mm: solder and pin make this area one potential
        self.barrels = []                 # (net, x, y, drill, [layers]) of the poured nets
        for fp in b.GetFootprints():
            for p in fp.Pads():
                key, net = f"{fp.GetReference()}.{p.GetNumber()}", p.GetNetname(); x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
                if net not in zone_layer:
                    self.pads.setdefault(key, (net if net in self.graphs else None, x, y, [])); continue
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    l = "In1.Cu" if "In1.Cu" in zone_layer[net] else zone_layer[net][-1]
                    disc(net, l, x, y, mm(min(p.GetSize().x, p.GetSize().y)) / 2); self.pads[key] = (net, x, y, [l])
                    r = mm(min(p.GetDrillSize().x, p.GetDrillSize().y)) / 2; self.lands.append((net, l, x - r, y - r, x + r, y + r, True))
                elif p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    q = p.GetBoundingBox(); q = [mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom())]
                    sheet(net, "F.Cu").rectangle([(v - o) / fpx for v, o in zip(q, (self.x0, self.y0) * 2)], fill=1)
                    self.pads[key] = (net, x, y, ["F.Cu"]); self.lands.append((net, "F.Cu", *q, False))
        self.vias = 0; thin = []
        for t in b.GetTracks():
            net = t.GetNetname()
            if net not in zone_layer: continue
            if t.GetClass() == "PCB_VIA":
                x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); ls = [l for l in cu if t.IsOnLayer(b.GetLayerID(l))]
                for l in ls: disc(net, l, x, y, mm(t.GetWidth()) / 2)
                self.barrels.append((net, x, y, mm(t.GetDrill()), ls)); self.vias += net == "GND"
            else:
                l = b.GetLayerName(t.GetLayer())
                if l not in cu: continue
                a, e = t.GetStart(), t.GetEnd(); w = mm(t.GetWidth())
                sheet(net, l).line([((mm(a.x) - self.x0) / fpx, (mm(a.y) - self.y0) / fpx), ((mm(e.x) - self.x0) / fpx, (mm(e.y) - self.y0) / fpx)],
                                   fill=1, width=max(1, int(round(w / fpx))))
                for pt in (a, e): disc(net, l, mm(pt.x), mm(pt.y), w / 2)
                if w < 2 * px: thin.append((net, l, mm(a.x), mm(a.y), mm(e.x), mm(e.y)))
        self.sheets = sorted(imgs, key=lambda k: (self.nets.index(k[0]), STACK.index(k[1])))
        self.cu = {k: np.array(imgs[k], dtype=np.float32).reshape(self.H, SUB, self.W, SUB).mean(axis=(1, 3)) >= 0.5 for k in self.sheets}
        # a track narrower than two cells can fall between the cells and come out as a dotted line (the ground
        # stubs of small parts). Walk its centre line cell by cell, 4-connected, so that it always conducts.
        for net, l, x1, y1, x2, y2 in thin:
            n = max(1, int(math.hypot(x2 - x1, y2 - y1) / (px / 4))); prev = None; g = self.cu[(net, l)]
            for i in range(n + 1):
                c = self.cell(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n)
                if not (0 <= c[0] < self.H and 0 <= c[1] < self.W): continue
                if prev is not None and c[0] != prev[0] and c[1] != prev[1]: g[prev[0], c[1]] = True
                g[c] = True; prev = c
        self.links = [(ref, f"{ref}.1", f"{ref}.2", ohm) for ref, ohm in LINK_OHM.items() if all(self.pads.get(f"{ref}.{p}", (None,))[0] for p in "12")]
        self.layers = sorted(set(zone_layer.get("GND", [])), key=STACK.index)      # the layers that carry signal-ground planes / pours
        self._build()

    def cell(self, x, y): return int(round((y - self.y0) / self.px)), int(round((x - self.x0) / self.px))

    def _find(self, net, layers, x, y, reach=6):
        """Raw node of the copper cell nearest (x, y) on one of `layers` of a poured net."""
        iy, ix = self.cell(x, y)
        for r in range(0, reach + 1):
            best = None
            for l in layers:
                i = self.idx.get((net, l))
                if i is None: continue
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if max(abs(dy), abs(dx)) != r: continue
                        yy, xx = iy + dy, ix + dx
                        if 0 <= yy < self.H and 0 <= xx < self.W and i[yy, xx] >= 0:
                            d2 = dy * dy + dx * dx
                            if best is None or d2 < best[0]: best = (d2, int(i[yy, xx]))
            if best: return best[1]
        return None

    def _raw(self, key):
        """Raw node of a ground pad, or None."""
        net, x, y, ls = self.pads.get(key, (None, 0, 0, []))
        if net in self.graphs: return self.base[net] + self.gidx[net][(self.graphs[net].named[key][0], None)]
        return self._find(net, ls, x, y) if net else None

    def _build(self):
        self.idx = {}; n = 0; rows, cols, vals = [], [], []
        for k in self.sheets:
            m = self.cu[k]; i = -np.ones((self.H, self.W), dtype=np.int64); c = int(m.sum())
            i[m] = np.arange(n, n + c); n += c; self.idx[k] = i
            g = THICK[k[1]] * 1e-6 / RHO                   # sheet conductance, S per square
            for a, b_ in ((i[:, :-1], i[:, 1:]), (i[:-1, :], i[1:, :])):
                ok = (a >= 0) & (b_ >= 0)
                rows.append(a[ok]); cols.append(b_[ok]); vals.append(np.full(int(ok.sum()), g))
        er, ec, ev = [], [], []
        def join(a, b_, ohm): er.append(a); ec.append(b_); ev.append(1.0 / ohm)
        for net, l, xa, ya, xb, yb, round_ in self.lands:  # a current that enters at one cell would meet a contact resistance that grows as the cells shrink
            i = self.idx[(net, l)]; mid = self._find(net, [l], (xa + xb) / 2, (ya + yb) / 2, reach=1)
            if mid is None: continue
            (r0, c0), (r1, c1) = self.cell(xa, ya), self.cell(xb, yb)
            for r in range(max(r0, 0), min(r1 + 1, self.H)):
                for c in range(max(c0, 0), min(c1 + 1, self.W)):
                    x, y = self.x0 + c * self.px, self.y0 + r * self.px
                    if i[r, c] >= 0 and i[r, c] != mid and xa <= x <= xb and ya <= y <= yb and (not round_ or math.hypot(x - (xa + xb) / 2, y - (ya + yb) / 2) <= (xb - xa) / 2): join(mid, int(i[r, c]), 1e-7)
        for net, x, y, drill, ls in self.barrels:          # vias of the poured nets: layer to layer
            nodes = [(l, self._find(net, [l], x, y, reach=1)) for l in sorted(ls, key=STACK.index)]
            nodes = [(l, nd) for l, nd in nodes if nd is not None]
            for (la, na), (lb, nb) in zip(nodes, nodes[1:]): join(na, nb, barrel_ohm(drill, la, lb))
        self.base, self.gidx = {}, {}
        for net, g in self.graphs.items():                 # the routed nets as they are
            idx, R, _ = g.resistors(); self.base[net], self.gidx[net] = n, idx; n += len(idx)
            for a, b_, ohm in R: join(self.base[net] + a, self.base[net] + b_, ohm)
        for ref, pa, pb, ohm in self.links:
            na, nb = self._raw(pa), self._raw(pb)
            if na is not None and nb is not None: join(na, nb, ohm)
        r = np.concatenate(rows + [np.array(er, dtype=np.int64)]); c = np.concatenate(cols + [np.array(ec, dtype=np.int64)]); v = np.concatenate(vals + [np.array(ev)])
        A = sparse.coo_matrix((np.concatenate([v, v]), (np.concatenate([r, c]), np.concatenate([c, r]))), shape=(n, n)).tocsr()
        ncomp, lab = csgraph.connected_components(A, directed=False)
        keep = np.nonzero(lab == np.bincount(lab).argmax())[0]
        self.islands = ncomp - 1; self.m = len(keep)
        self.remap = -np.ones(n, dtype=np.int64); self.remap[keep] = np.arange(self.m)
        A = A[keep][:, keep]
        Lap = (sparse.diags(np.asarray(A.sum(axis=1)).ravel()) - A).tolil()
        Lap[0, 0] += 1.0                                   # reference node: every loop is balanced, so no current flows here
        self.lu = sla.splu(Lap.tocsc())

    def node(self, key):
        """Solver node of a ground pad 'REF.pad', or None when it is not a ground pad or not connected."""
        raw = self._raw(key)
        return None if raw is None or self.remap[raw] < 0 else int(self.remap[raw])

    def solve(self, src, snk):
        """Potential of every node for 1 A into the copper at pad `src`, out at pad `snk`."""
        a, b_ = self.node(src), self.node(snk)
        if a is None or b_ is None: return None
        rhs = np.zeros(self.m); rhs[a] += 1.0; rhs[b_] -= 1.0
        return self.lu.solve(rhs)

    def field(self, phi, layer, net="GND"):
        out = np.full((self.H, self.W), np.nan); i = self.idx.get((net, layer))
        if i is not None:
            m = i >= 0; r = self.remap[i[m]]; out[m] = np.where(r >= 0, phi[np.maximum(r, 0)], np.nan)
        return out

class Returns:
    """One board's ground copper and circuit together: what a current in the one does to the loudspeaker through the other."""
    def __init__(self, path, px=PX):
        self.path = path; self.net = Net(path, px); b = self.net.board; self.unit = {}
        self.amp = {"std": Amp(b), "hot": Amp(b, hot=True)}
        P = self.amp["std"].parts; value = lambda r, d: (number(P[r][0]) or d) if r in P else d
        self.c_res = value("C_main", 4700e-6); self.r_pre = value("R_27V", 100.0) + (FUSE_OHM["F2"] if "F2" in P else 0.0); self.c_filt = value("C_filt1", 1e-3) + value("C_filt2", 1e-3)
        self.pads = sorted(p for p in self.amp["std"].gpads.keys() | self.amp["hot"].gpads.keys() if self.net.node(p) is not None)
        self.at = np.array([self.net.node(p) for p in self.pads]); self.ref = self.net.node(REF)
        self.idle = rectifier(I_IDLE, self.c_res); self.solved = {}
    def circuit(self, build, f):
        """Per ground pad the volts at the loudspeaker per volt on it; the same for ripple on +33V5, by way of the bias divider and of the
        regulator; and for an error at the LM1875's input."""
        if (build, f) not in self.solved:
            s = self.amp[build].at(f); h = s.ground(); reg = s.regulator()
            self.solved[(build, f)] = (np.array([h.get(p, 0.0) for p in self.pads]), s.gain("SPK_P", "+33V5") - reg, reg, abs(s.pa_error()))
        return self.solved[(build, f)]
    def one(self, src, snk):
        if (src, snk) not in self.unit: self.unit[(src, snk)] = self.net.solve(src, snk)
        return self.unit[(src, snk)]
    def potentials(self, loop, links=(), r_gnd=None):
        """Volts per ampere of the current `loop` (a name in LOOPS or a pair of pads) at every node. links: extra connections [(pad, pad, ohm)] that are not
        on the board, r_gnd: another value for R_gnd. Both are resistors added to the solved network: nothing is factorised again."""
        parts = [self.one(a, b_) for a, b_, _ in LOOPS[loop][0]] if loop in LOOPS else [self.one(*loop)]
        if any(p is None for p in parts): return None
        phi = sum(w * p for (_, _, w), p in zip(LOOPS[loop][0], parts)) if loop in LOOPS else parts[0]
        add = [(a, b_, ohm) for a, b_, ohm in links if self.net.node(a) is not None and self.net.node(b_) is not None]
        have = next((ohm for ref, _, _, ohm in self.net.links if ref == "R_gnd"), None)
        if r_gnd is not None and have and r_gnd != have: add.append(("R_gnd.1", "R_gnd.2", 1 / (1 / max(r_gnd, 1e-6) - 1 / have)))    # in parallel; negative when R_gnd grows
        if not add: return phi
        psi = [self.one(a, b_) for a, b_, _ in add]; ends = [(self.net.node(a), self.net.node(b_)) for a, b_, _ in add]
        M = np.array([[psi[j][a] - psi[j][b_] + (add[k][2] if j == k else 0.0) for j in range(len(add))] for k, (a, b_) in enumerate(ends)])
        i = np.linalg.solve(M, np.array([phi[a] - phi[b_] for a, b_ in ends]))
        return phi - sum(x * p for x, p in zip(i, psi))
    def hum(self, build="std", links=(), r_gnd=None):
        """Volts rms at the loudspeaker at idle, all controls at maximum, by the way the ripple takes:
        copper, copper_BR   the charging pulses in the ground copper (centre-tapped transformer / bridge option)
        link                the pre-filter's ripple current through the planes and R_gnd
        bias, regulator     ripple on +33V5 through the LM1875's bias divider, through the LM317
        chip, chip_limit    ... through the LM1875 itself, typical and at the data sheet's tested limit
        total, total_limit  all of it: the copper's and the rails' parts as they add up, the chip's on top (its phase is not known); a = A-weighted"""
        zc = self.potentials("charge-CT", links, r_gnd); zp = self.potentials("prefilter", links, r_gnd)
        zb = self.potentials("charge-BR", links, r_gnd)
        if zc is None or zp is None: return None
        zc, zp = zc[self.at], zp[self.at]; zb = zc if zb is None else zb[self.at]
        S = dict.fromkeys(("copper", "copper_BR", "link", "bias", "regulator", "chip", "chip_limit", "total", "total_limit", "a"), 0.0)
        for m, i in enumerate(self.idle["harmonics"], 1):
            f = 2 * MAINS_HZ * m; w = 2j * math.pi * f; h, bias, reg, chip = self.circuit(build, f)
            v = i / (w * self.c_res); c, l, r = h @ zc * i, h @ zp * v / (self.r_pre + 1 / (w * self.c_filt)), (bias + reg) * v
            x = {"copper": c, "copper_BR": h @ zb * i, "link": l, "bias": bias * v, "regulator": reg * v, "chip": abs(v) * chip * 10 ** (-PSRR_VCC[0] / 20), "chip_limit": abs(v) * chip * 10 ** (-PSRR_VCC[1] / 20)}
            x["total"] = abs(c + l + r) + x["chip"]; x["total_limit"] = abs(c + l + r) + x["chip_limit"]; x["a"] = x["total"] * a_weight(f)
            for k in S: S[k] += abs(x[k]) ** 2 / 2
        return {k: math.sqrt(v) for k, v in S.items()}
    def shares(self, loop, build="std", f=2 * MAINS_HZ):
        """Volts at the loudspeaker per ampere, and the ground pads that contribute most (each against the feedback ground)."""
        phi = self.potentials(loop); h = self.circuit(build, f)[0]
        if phi is None: return None
        c = h * (phi[self.at] - (phi[self.ref] if self.ref is not None else 0.0)); order = np.argsort(-np.abs(c), kind="stable")
        return abs(c.sum()), [(self.pads[k], abs(c[k])) for k in order[:3] if abs(c[k]) > 0.05 * abs(c).max()]
    def feedback(self, build="std", links=()):
        """Largest gain round the loop loudspeaker current -> ground copper -> amplifier -> loudspeaker, 50 Hz to 20 kHz: (gain, Hz, the same with the
        LM1875's typical and tested rejection of what its ground pin does). Signal ground moving as a whole against the loudspeaker's return is
        resistance in series with the loudspeaker, not feedback."""
        best = (0.0, 0.0); chip = [0.0, 0.0]
        for loop in ("speaker", "speaker-IC"):
            phi = self.potentials(loop, links)
            if phi is None or self.ref is None: continue
            pin3 = self.net.node("IC_PA.3"); z = phi[self.at] - phi[self.ref]
            keep = np.array([p != self.amp["std"].spk_ret for p in self.pads])
            for f in FEEDBACK_HZ:
                h, _, _, e = self.circuit(build, f); t = abs((h * keep) @ z) / SPEAKER_OHM; best = max(best, (t, f))
                if pin3 is not None: chip = [max(c, t + e * abs(phi[pin3] - phi[self.ref]) * 10 ** (-p / 20) / SPEAKER_OHM) for c, p in zip(chip, PSRR_VEE)]
        return best[0], best[1], chip[0], chip[1]

def audit(path, px=PX, png=None, ret=None):
    ret = ret or Returns(path, px); net = ret.net; uV = lambda v: rnd(v * 1e6)
    R = {"board": os.path.relpath(path, ROOT), "size": (round(net.bw, 1), round(net.bh, 1)), "layers": net.layers, "cell_mm": net.px, "nodes": net.m, "ground_vias": net.vias,
         "floating_copper_pieces": net.islands, "nets": net.nets, "links": [(ref, f"{net.pads[a][0]} - {net.pads[b_][0]}", ohm) for ref, a, b_, ohm in net.links],
         "star": "PGND" in net.nets, "unknown_parts": ret.amp["std"].unknown}
    full, clip = rectifier(I_FULL, ret.c_res), rectifier(I_CLIP, ret.c_res); idle = ret.idle
    R["rectifier"] = dict(idle_A=I_IDLE, full_A=I_FULL, clip_A=I_CLIP, peak_A=[rnd(x["peak"]) for x in (idle, full, clip)], rms_A=[rnd(x["rms"]) for x in (idle, full, clip)],
                          ripple_mV=[rnd(x["ripple"] * 1e3) for x in (idle, full, clip)], prefilter_mA=rnd(idle["ripple"] / ret.r_pre * 1e3))
    R["loops"] = {}
    for name, (ways, what) in LOOPS.items():
        phi = ret.potentials(name)
        if phi is None: R["loops"][name] = dict(what=what, missing=True); continue
        src, snk = ways[0][0], ways[0][1]; L = R["loops"][name] = dict(what=what, src=src, snk=snk, mohm=rnd(float(phi[net.node(src)] - phi[net.node(snk)]) * 1e3))
        if name.startswith("speaker"):                    # the loudspeaker's minus against signal ground: resistance in series with it
            L["series_mohm"] = rnd(float(phi[net.node(src)] - phi[ret.ref]) * 1e3) if ret.ref is not None else None; continue
        s = {b: ret.shares(name, b) for b in ("std", "hot")}; L["uV_per_A"] = {b: uV(s[b][0]) for b in s}; L["largest"] = [(p, uV(v)) for p, v in s["hot"][1]]
    R["hum"] = {}; R["feedback"] = {}
    for b in ("std", "hot"):
        rows = {r: ret.hum(b, r_gnd=r) for r in R_GND_RANGE}; h = rows[LINK_OHM["R_gnd"]]
        if h is None: continue
        ways = {"the charging pulses in the ground copper": max(h["copper"], h["copper_BR"]), "the pre-filter's ripple current through the planes and R_gnd": max(x["link"] for x in rows.values()),
                "the LM1875's bias divider (R_bias1 / R_bias2 with C_bref)": h["bias"], "the LM317's ripple rejection": h["regulator"], "the LM1875's own supply rejection": h["chip"]}
        worst = max(rows.values(), key=lambda x: x["total"])
        R["hum"][b] = dict(pulses_uV=uV(max(h["copper"], h["copper_BR"])), link_uV=[uV(rows[r]["link"]) for r in R_GND_RANGE], bias_uV=uV(h["bias"]), regulator_uV=uV(h["regulator"]), chip_uV=uV(h["chip"]), chip_limit_uV=uV(h["chip_limit"]),
                           total_uV=[uV(rows[r]["total"]) for r in R_GND_RANGE], worst_uV=uV(worst["total"]), limit_chip_uV=uV(worst["total_limit"]), dominant=max(ways, key=ways.get),
                           dB_re_full_power=round(dB(worst["total"] / P_REF_V)), dBA_1m=round(SPK_SENS + 10 * math.log10(max(worst["a"] ** 2 / SPEAKER_OHM, 1e-18))))
        g, f, typ, lim = ret.feedback(b)
        R["feedback"][b] = dict(planes_dB=dB(g), at_Hz=f, typical_dB=dB(typ), limit_dB=dB(lim))
    if png and not R["loops"]["charge-CT"].get("missing"): picture(ret, png)
    return R

def _font(size):
    from PIL import ImageFont
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, size)
        except Exception: pass
    return ImageFont.load_default()

def picture(ret, png, layer="In1.Cu", scale=6):
    """Signal-ground potential for 1 A of reservoir charging current, on the In1 plane:
    log colour scale in uV, relative to the power amp's feedback ground."""
    net = ret.net; phi = ret.potentials("charge-CT"); f = net.field(phi, layer if layer in net.layers else net.layers[0])
    f = (f - (phi[ret.ref] if ret.ref is not None else np.nanmedian(f))) * 1e6          # uV per A
    t = (np.log10(np.clip(np.abs(f), 0.1, 1e4)) + 1) / 5.0                              # 0.1 uV .. 10 mV
    stops = [(0.0, (16, 24, 48)), (0.25, (34, 84, 140)), (0.5, (60, 160, 120)), (0.75, (235, 200, 70)), (1.0, (220, 60, 50))]
    colour = lambda x, c: np.interp(x, [s_[0] for s_ in stops], [s_[1][c] for s_ in stops])
    rgb = np.stack([colour(np.nan_to_num(t, nan=0), c) for c in range(3)], axis=-1).astype(np.uint8); rgb[np.isnan(f)] = (0, 0, 0)
    s = max(1, int(round(scale * net.px / 0.5))); img = Image.fromarray(rgb).resize((f.shape[1] * s, f.shape[0] * s), Image.NEAREST)
    d = ImageDraw.Draw(img); font = _font(15); pt = lambda q: ((q[0] - net.x0) / net.px * s, (q[1] - net.y0) / net.px * s)
    for nm, g in net.graphs.items():                       # power ground and speaker return, drawn over the plane
        for a, e, w, _ in g.S: d.line([pt(a), pt(e)], fill=(255, 120, 220) if nm == "PGND" else (120, 220, 255), width=max(1, int(w / net.px * s)))
    for key in ["C_main.2", "T1.2", "LS1.2", "IC_PA.3", "J_IN1.2", "REV1.4", "C_rec_byp.2", "C_pre.2", "R_s1.2", "C_gain.2", "POT_VOL.1"]:
        if key not in net.pads: continue
        cx, cy = pt(net.pads[key][1:3]); d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=(255, 255, 255), width=2)
        d.text((cx + 9 if cx < img.width - 110 else cx - 9 - d.textlength(key, font=font), cy - 9), key, fill=(255, 255, 255), font=font)
    x0, y0, w = 24, 14, 300
    for i in range(w): d.line([(x0 + i, y0), (x0 + i, y0 + 16)], fill=tuple(int(colour(i / (w - 1.0), c)) for c in range(3)))
    for k, lab in enumerate(["0.1", "1", "10", "100", "1 mV", "10 mV per A"]): d.text((x0 + k * w / 5 - 8, y0 + 20), lab, fill=(255, 255, 255), font=font)
    img.save(png)

def volts(uv):
    """Microvolts as a person reads them."""
    return f"{uv / 1000:g} mV" if abs(uv) >= 1000 else f"{uv:g} uV" if abs(uv) >= 0.1 else "0" if uv == 0 else "< 0.1 uV"

def report(R):
    o = [f"# Ground-return audit -- {R['board']}\n"]
    o.append(f"Board {R['size'][0]:g} x {R['size'][1]:g} mm. Signal-ground copper on {', '.join(R['layers'])}, joined by {R['ground_vias']} ground vias, solved on a {R['cell_mm']:g} mm grid; "
             f"the routed ground nets as the tracks they are ({R['nodes']} nodes in all). Gains and impedances from the board's own part values, all controls at maximum. "
             "Calculated, not measured: copper resistances are good to about 10 %, the hum figures to a factor of two.\n")
    if R["star"]:
        o.append("Ground system: " + ", ".join(R["nets"]) + f" -- {len(R['nets'])} nets, joined only by "
                 + " and ".join(f"{ref} ({nets})" for ref, nets, _ in R["links"]) + ". The planes carry signal ground only.\n")
    else: o.append("Ground system: one net. Every return current shares the planes.\n")
    if R["unknown_parts"]: o.append(f"**Not in the circuit model: {', '.join(R['unknown_parts'])}.**\n")
    rc = R["rectifier"]
    o.append("## The rectifier\n")
    o.append(f"24-0-24 V, 50 VA toroid (AnTek AS-0524: 25 V per half without load, {R_SRC:g} ohm per half winding), {MAINS_HZ:g} Hz:\n")
    o.append("| | average | charging current, peak | rms (through F1) | ripple on the reservoir |")
    o.append("|---|---:|---:|---:|---:|")
    for k, (label, amps) in enumerate((("idle", rc["idle_A"]), ("full sine power", rc["full_A"]), ("driven into clipping", rc["clip_A"]))):
        o.append(f"| {label} | {amps:.2f} A | {rc['peak_A'][k]:g} A | {rc['rms_A'][k]:g} A | {rc['ripple_mV'][k]:g} mV rms |")
    o.append(f"\nAt idle the ripple drives {rc['prefilter_mA']:g} mA rms through the 100 R pre-filter into C_filt1 / C_filt2 -- the one supply current that returns through the planes.\n")
    if R["hum"]:
        H = R["hum"]; g = " / ".join(f"{r * 1e3:g}" for r in R_GND_RANGE); one = lambda v: f"{v:g}" if v >= 0.1 else "< 0.1"; three = lambda b, k: " / ".join(one(v) for v in H[b][k])
        o.append("## Hum at the loudspeaker at idle, uV rms\n")
        o.append("| what the ripple goes through | standard build | with C_s1 / C_s2 fitted |")
        o.append("|---|---:|---:|")
        for label, val in (("the ground copper, as charging pulses", lambda b: one(H[b]["pulses_uV"])),
                           (f"the planes and R_gnd, as the pre-filter's current; R_gnd = {g} mohm", lambda b: three(b, "link_uV")),
                           ("the LM1875's bias divider, R_bias1 / R_bias2 with C_bref", lambda b: one(H[b]["bias_uV"])),
                           ("the LM317 (64 dB, the older die) and what the preamp does with it", lambda b: one(H[b]["regulator_uV"])),
                           (f"the LM1875 itself, typical chip ({PSRR_VCC[0]:g} dB)", lambda b: f"{H[b]['chip_uV']:g}"),
                           (f"**all of it, typical chip**, R_gnd = {g} mohm", lambda b: f"**{three(b, 'total_uV')}**"),
                           (f"all of it with an LM1875 at the data sheet's tested limit ({PSRR_VCC[1]:g} dB)", lambda b: f"{H[b]['limit_chip_uV']:g}")):
            o.append(f"| {label} | {val('std')} | {val('hot')} |")
        o.append(f"\nWhat dominates with a typical chip: {H['std']['dominant']}" + (f"; with C_s1 / C_s2 fitted: {H['hot']['dominant']}" if H["hot"]["dominant"] != H["std"]["dominant"] else "") + ". "
                 f"A chip at the tested limit would by itself be {volts(H['std']['chip_limit_uV'])}, more than everything the layout does; the typical one is 43 dB better. "
                 f"R_gnd is a 0 ohm chip (50 mohm at most, typically 20), which is why its line is a range. What comes over it partly cancels what comes through the "
                 "bias divider, so the sum falls where that line rises.\n")
        o.append(f"In sound, with a loudspeaker of {SPK_SENS:g} dB / W / m: about {H['std']['dBA_1m']} dB(A) at 1 m (with C_s1 / C_s2 {H['hot']['dBA_1m']}), {H['std']['dB_re_full_power']} dB below full power.\n")
    o.append("## What one ampere of each current does\n")
    o.append("| current | from - to | between the two pads | at the loudspeaker, 100 Hz (standard / C_s1, C_s2) | largest shares, each against the feedback ground |")
    o.append("|---|---|---:|---:|---|")
    for name, L in R["loops"].items():
        if L.get("missing"): o.append(f"| {L['what']} | not on this board | | | |"); continue
        if name.startswith("speaker"): at, big = "--", f"{L['series_mohm']:g} mohm in series with the loudspeaker"
        else: at, big = f"{volts(L['uV_per_A']['std'])} / {volts(L['uV_per_A']['hot'])}", ", ".join(f"`{p}` {volts(v)}" for p, v in L["largest"] if v >= 0.1) or "none over 0.1 uV"
        o.append(f"| {L['what']} | {L['src']} - {L['snk']} | {L['mohm']:g} mohm | {at} | {big} |")
    if R["feedback"]:
        F = R["feedback"]; way = lambda v: "none" if v < -200 else f"{v:.0f} dB"
        o.append("\n## Loudspeaker current fed back into the amplifier\n")
        o.append(f"Gain round the loop through the ground copper, 50 Hz to 20 kHz: {way(F['std']['planes_dB'])} (with C_s1 / C_s2 {way(F['hot']['planes_dB'])}). "
                 f"The LM1875's ground pin moves with the loudspeaker current; the chip rejects that by {PSRR_VEE[0]:g} dB typically and {PSRR_VEE[1]:g} dB at the tested limit, "
                 f"which makes {way(F['hot']['typical_dB'])} and {way(F['hot']['limit_dB'])}. 0 dB would oscillate; below -40 dB it changes nothing by more than 1 %.\n")
    return "\n".join(o).rstrip("\n") + "\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", required=True); ap.add_argument("--md"); ap.add_argument("--json"); ap.add_argument("--png")
    ap.add_argument("--px", type=float, default=PX)
    a = ap.parse_args()
    R = audit(a.board, a.px, a.png)
    txt = report(R)
    if a.md: open(a.md, "w").write(txt)
    if a.json: json.dump(R, open(a.json, "w"), indent=1)
    print(txt)

if __name__ == "__main__":
    main()
