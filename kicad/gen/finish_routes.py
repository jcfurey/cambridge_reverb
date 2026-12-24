#!/usr/bin/env python3
"""Close the connections the autorouter left open -- a small grid maze router that knows
this project's rules exactly.

Freerouting gets every net class as ONE clearance and ONE width, so two kinds of link
stay open on every run:

  * signal-level branches of a power net -- PA_OUT to the feedback resistor R_fb, the speaker return to the star link R_gnd,
    +33V5 to the bias divider: a 1.5 mm trace with 0.4 mm of clearance does not fit
    between 0805 pads, although those branches carry microamps;
  * the reverb tank drive: its 0.6 / 0.8 mm separation is only required from the tank
    RETURN nets (the .kicad_dru rule), but the router has to keep it from everything.

This script routes exactly those leftovers on a 0.1 mm grid (A*, 45-degree moves, through
vias) with the real rules: per-pair clearances as the .kicad_dru states them, the
footprint / edge / hole keepouts, hole-to-hole spacing, no via on an SMD pad or next to
a ground pin's thermal relief -- and a necked-down width where a branch only feeds a
resistor, a small capacitor or a test point. A link may start and end anywhere on the
copper that already belongs to its two sides, so it takes the shortest way and never runs
beside copper of its own net (which used to leave closed rings, errata #61). KiCad's own
DRC is the judge afterwards (kicad/gen/check.sh <profile>).

    python3 kicad/gen/finish_routes.py --in kicad/smd/cambridge_reverb_smd.kicad_pcb

Run it in place (next to the .kicad_pro / .kicad_dru), after route_board.py. Exit code 0:
everything connected, no DRC error; 3: something is left (listed); anything else: a crash.
"""
import sys, os, json, math, heapq, argparse
import numpy as np
from scipy import ndimage
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from route_board import CLASS_CLEARANCE_UM, profile_of, prune_zero_length, refill, run_drc, seed_ids, through_vias

RES = 0.1                     # grid pitch, mm
SAFETY = 0.08                 # added to every clearance: grid quantisation + 45-degree corners
PAINT = RES / 2               # shapes are painted this much fat, so a cell centre just outside one still counts
VIA_EXTRA = 0.1               # vias keep this much more than tracks
ROUTE_LAYERS = ["F.Cu", "In2.Cu"]                  # set from the board in configure(): every copper layer
                                                   # that is not a plane (a zone named "plane_...")
LAYER_COST = {"B.Cu": 1.15}                        # (only on a board that still routes on B.Cu)

def plane_layers(board):
    return {z.GetLayer() for z in board.Zones() if not z.GetIsRuleArea() and z.GetZoneName().startswith("plane_")}

def configure(board):
    """Signal layers = the copper layers without a full-board plane."""
    global ROUTE_LAYERS
    planes = plane_layers(board)
    ROUTE_LAYERS = [board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack() if l not in planes]
    return ROUTE_LAYERS
VIA_COST = 400                # in units of 0.01 mm of track (a via ~ 4 mm of detour)
SLIT_COST = 400               # same units, on top of it: a via so close to a through-hole pad that the openings of the two in the ground planes run together
WEB = 0.3                     # mm of plane that has to fit between two openings (the zones' minimum width is 0.25)
TURN_COST = 3                 # same units, per bend: of all shortest ways the one with the fewest corners
RIP_COST = 60                 # same units, per cell of another finished link's lane: what pushing it aside costs the first time
RIPS = 40                     # ... and how often that may happen before the script settles for what it has
EDGE_CLEAR = 2.0              # copper stays this far inside the board outline, all layers (the frame gen_pcb.keepouts() draws)
TANK_RETURN = {"TANK_OUT", "RF2", "QRG", "WET", "DRVP"}
def light_ref(ref):
    """Parts that take signal-level current from whatever net they hang on: test points,
    resistors (the bleeders R_bleed and R_spk_bl and the supply dropper R_27V, about 0.1 A,
    included), the snubber capacitors and the parts of the mains detector. The two resistors that carry the loudspeaker's
    amperes are not, and neither is the fuse F2 in front of the small-signal supply. A link
    may be necked down when ALL pads on one of its two sides belong to such parts: then
    nothing else can flow through it. (One light pad at the end of the ratsnest line is not
    enough -- the link may be the only copper to the heavy part behind it.)"""
    return (ref.startswith(("TP_", "R_")) and ref not in ("R_spk_rtn", "R_zobel")) or ref in ("C_bref", "C_det", "D_det", "D_ref", "C101", "C102", "C103", "C104")
NECK_W = 0.5                  # mm, the necked-down width for a signal-level branch (1 oz copper: > 1 A)
LAST_W = 0.3                  # mm, last resort for a signal net that finds no way at its class width (the HiZ width)
RELIEF_W = 0.8                # mm, second try for a rail link that cannot get through at the class width
                              # (narrower than an 0805 pad, so its end cap stays out of the keepout between the pads)

def mm(v): return pcbnew.FromMM(v)
def to_mm(v): return pcbnew.ToMM(v)

class Rules:
    def __init__(self, pcb_path):
        pro = json.load(open(os.path.splitext(pcb_path)[0] + ".kicad_pro"))
        ns = pro["net_settings"]
        self.cls = {c["name"]: c for c in ns["classes"]}
        self.pat = {p["pattern"]: p["netclass"] for p in ns["netclass_patterns"]}
        cc = CLASS_CLEARANCE_UM[profile_of(pcb_path)]
        self.hc = cc["HighCurrent"] / 1000.0; self.td = cc["TankDrive"] / 1000.0
        r = pro["board"]["design_settings"]["rules"]
        self.min_clear = r["min_clearance"]; self.hole_clear = r["min_hole_clearance"]; self.hole_hole = r["min_hole_to_hole"]
    def klass(self, net):
        return self.pat.get(net, "Default")
    def width(self, net): return self.cls[self.klass(net)]["track_width"]
    def via(self, net):
        c = self.cls[self.klass(net)]; return c["via_diameter"], c["via_drill"]
    def clearance(self, net, other, other_is_track):
        """Required copper gap between a NEW TRACK / VIA of `net` and an existing item of `other`."""
        k, ko = self.klass(net), self.klass(other)
        c = max(self.cls[k]["clearance"], self.cls[ko]["clearance"], self.min_clear)
        if k == "HighCurrent" and ko in ("Default", "HiZ"): c = max(c, self.hc)
        if ko == "HighCurrent" and k in ("Default", "HiZ") and other_is_track: c = max(c, self.hc)
        if k == "TankDrive" and other in TANK_RETURN: c = max(c, self.td)
        if ko == "TankDrive" and net in TANK_RETURN and other_is_track: c = max(c, self.td)
        return c

class Grid:
    """Rasterised board: exact copper shapes per layer, grouped by owner net."""
    def __init__(self, board, rules):
        self.b = board; self.r = rules
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = to_mm(bb.GetLeft()), to_mm(bb.GetTop())
        self.rim = max((to_mm(d.GetWidth()) / 2 for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts), default=0.0)      # (the box is that much larger than the board: the outline has a line width)
        self.W = int(round(to_mm(bb.GetWidth()) / RES)) + 1; self.H = int(round(to_mm(bb.GetHeight()) / RES)) + 1
        self.yy, self.xx = np.mgrid[0:self.H, 0:self.W]
        self.collect()
    def cell(self, x, y):
        return int(round((y - self.y0) / RES)), int(round((x - self.x0) / RES))
    def pos(self, iy, ix):
        return self.x0 + ix * RES, self.y0 + iy * RES
    # --- primitive rasterisers: paint cells whose centre is within `grow` of the shape
    def _win(self, xa, ya, xb, yb, grow):
        i0 = max(0, int((min(ya, yb) - grow - self.y0) / RES) - 1); i1 = min(self.H, int((max(ya, yb) + grow - self.y0) / RES) + 3)
        j0 = max(0, int((min(xa, xb) - grow - self.x0) / RES) - 1); j1 = min(self.W, int((max(xa, xb) + grow - self.x0) / RES) + 3)
        if i0 >= i1 or j0 >= j1: return None
        X = self.x0 + self.xx[i0:i1, j0:j1] * RES; Y = self.y0 + self.yy[i0:i1, j0:j1] * RES
        return (slice(i0, i1), slice(j0, j1)), X, Y
    def seg(self, g, xa, ya, xb, yb, r):
        w = self._win(xa, ya, xb, yb, r)
        if w is None: return
        sl, X, Y = w
        dx, dy = xb - xa, yb - ya; L2 = dx * dx + dy * dy
        t = np.clip(((X - xa) * dx + (Y - ya) * dy) / L2, 0, 1) if L2 > 1e-12 else 0.0
        d2 = (X - (xa + t * dx)) ** 2 + (Y - (ya + t * dy)) ** 2
        g[sl] |= d2 <= r * r
    def rect(self, g, cx, cy, hx, hy, grow=0.0):
        w = self._win(cx - hx, cy - hy, cx + hx, cy + hy, grow)
        if w is None: return
        sl, X, Y = w
        ddx = np.maximum(np.abs(X - cx) - hx, 0); ddy = np.maximum(np.abs(Y - cy) - hy, 0)
        g[sl] |= ddx * ddx + ddy * ddy <= grow * grow + 1e-12
    def pad_shape(self, g, p, grow=0.0):
        c = p.GetPosition(); cx, cy = to_mm(c.x), to_mm(c.y)
        sx, sy = to_mm(p.GetSize().x), to_mm(p.GetSize().y)
        if int(round(p.GetOrientationDegrees())) % 180 == 90: sx, sy = sy, sx
        sh = p.GetShape()
        if sh == pcbnew.PAD_SHAPE_CIRCLE:
            self.seg(g, cx, cy, cx, cy, sx / 2 + grow)
        elif sh == pcbnew.PAD_SHAPE_OVAL:
            r = min(sx, sy) / 2
            if sx >= sy: self.seg(g, cx - (sx / 2 - r), cy, cx + (sx / 2 - r), cy, r + grow)
            else:        self.seg(g, cx, cy - (sy / 2 - r), cx, cy + (sy / 2 - r), r + grow)
        else:                                   # rect / roundrect / anything else: its box (conservative)
            self.rect(g, cx, cy, sx / 2, sy / 2, grow)
    def collect(self):
        """Lists of copper items per routing layer: (kind, net, is_track, painter, UUID of a track / via)."""
        b = self.b; self.items = {l: [] for l in ROUTE_LAYERS}; self.holes = []; self.smd_pads = []; self.gnd_tht = []; self.tht_pads = []
        lid = {l: b.GetLayerID(l) for l in ROUTE_LAYERS}
        for fp in b.GetFootprints():
            for p in fp.Pads():
                net = p.GetNetname(); ds = p.GetDrillSize(); c = p.GetPosition()
                if ds.x > 0:
                    self.holes.append((to_mm(c.x), to_mm(c.y), to_mm(max(ds.x, ds.y)) / 2, ""))
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    for l in ROUTE_LAYERS:      # bare hole: keep copper 0.5 mm off its edge
                        self.items[l].append(("npth", "", False, lambda g, grow, p=p, c=c, ds=ds: self.seg(g, to_mm(c.x), to_mm(c.y), to_mm(c.x), to_mm(c.y), to_mm(max(ds.x, ds.y)) / 2 + 0.3 + grow), ""))
                    continue
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    self.smd_pads.append(p)
                else:
                    self.tht_pads.append(p)
                    if net == "GND": self.gnd_tht.append(p)
                for l in ROUTE_LAYERS:
                    if not p.IsOnLayer(lid[l]):
                        continue
                    if p.FlashLayer(lid[l]):
                        self.items[l].append(("pad", net, False, lambda g, grow, p=p: self.pad_shape(g, p, grow), ""))
                    else:
                        # a through-hole pad with nothing connected on this inner layer has no copper
                        # here (errata #31): what a track has to clear is the HOLE, for every net --
                        # touching it would connect, and bring the pad's copper back
                        self.items[l].append(("hole", net, False, lambda g, grow, c=c, ds=ds: self.seg(g, to_mm(c.x), to_mm(c.y), to_mm(c.x), to_mm(c.y), to_mm(max(ds.x, ds.y)) / 2 + grow), ""))
        for t in b.GetTracks():
            net = t.GetNetname(); uid = t.m_Uuid.AsString()
            if t.GetClass() == "PCB_VIA":
                c = t.GetPosition(); r = to_mm(t.GetWidth()) / 2
                self.holes.append((to_mm(c.x), to_mm(c.y), to_mm(t.GetDrill()) / 2, uid))
                for l in ROUTE_LAYERS:
                    self.items[l].append(("via", net, True, lambda g, grow, c=c, r=r: self.seg(g, to_mm(c.x), to_mm(c.y), to_mm(c.x), to_mm(c.y), r + grow), uid))
            else:
                l = b.GetLayerName(t.GetLayer())
                if l in self.items:
                    a, e = t.GetStart(), t.GetEnd(); r = to_mm(t.GetWidth()) / 2
                    self.items[l].append(("track", net, True, lambda g, grow, a=a, e=e, r=r: self.seg(g, to_mm(a.x), to_mm(a.y), to_mm(e.x), to_mm(e.y), r + grow), uid))
        self.keep_track = {l: [] for l in ROUTE_LAYERS}; self.keep_via = []
        for z in b.Zones():
            if not z.GetIsRuleArea(): continue
            bb = z.GetBoundingBox(); cx, cy = to_mm(bb.GetCenter().x), to_mm(bb.GetCenter().y)
            hx, hy = to_mm(bb.GetWidth()) / 2, to_mm(bb.GetHeight()) / 2
            for l in ROUTE_LAYERS:
                if z.IsOnLayer(lid[l]) and z.GetDoNotAllowTracks():
                    self.keep_track[l].append((cx, cy, hx, hy))
            if z.GetDoNotAllowVias():
                self.keep_via.append((cx, cy, hx, hy))
    def blocked(self, net, width, margin=SAFETY, skip=(), only=None):
        """Per layer: cells where a track of `width` on `net` may NOT have its centre line.
        `skip`: tracks and vias (UUIDs) to look through; `only`: what THESE alone block."""
        hw = width / 2; out = {}
        edge = np.zeros((self.H, self.W), bool)
        if only is None:
            e = int(math.ceil((EDGE_CLEAR + hw + self.rim) / RES)); edge[:] = True; edge[e:self.H - e, e:self.W - e] = False
        for l in ROUTE_LAYERS:
            groups = {}
            for kind, onet, is_track, paint, uid in self.items[l]:
                if (onet == net and kind not in ("npth", "hole")) or uid in skip or (only is not None and uid not in only): continue
                # the hole of a pad that is not flashed on this layer: KiCad checks the HOLE against the
                # hole clearance AND against the copper clearance of the two nets (the .kicad_dru
                # class rules included -- a 1.5 mm PA_OUT track 0.43 mm from the hole of a signal
                # pad is an hc_to_signal error, found on a candidate on 2026-11-12). The same net
                # only has to keep the drill clear.
                c = (0.2 if kind == "npth" else
                     (self.r.hole_clear if onet == net else max(self.r.hole_clear, self.r.clearance(net, onet, False))) if kind == "hole" else
                     self.r.clearance(net, onet, is_track))
                groups.setdefault(round(c, 3), []).append(paint)
            blk = edge.copy()
            for c, painters in groups.items():
                g = np.zeros((self.H, self.W), bool)
                for paint in painters: paint(g, PAINT)
                d = ndimage.distance_transform_edt(~g) * RES
                blk |= d < (hw + c + margin)
            for cx, cy, hx, hy in self.keep_track[l] if only is None else ():
                self.rect(blk, cx, cy, hx, hy, hw + 0.05)
            out[l] = blk
        return out
    def via_blocked(self, net, skip=(), only=None):
        """Cells where a via of `net` may NOT be centred (skip / only as in blocked())."""
        vd, vdr = self.r.via(net); vr = vd / 2
        vb = np.zeros((self.H, self.W), bool)
        viablk = self.blocked(net, vd + 2 * VIA_EXTRA, SAFETY, skip, only)  # a via is a track of its own diameter, standing still
        for l in ROUTE_LAYERS: vb |= viablk[l]
        for x, y, r, uid in self.holes:
            if uid not in skip and (only is None or uid in only): self.seg(vb, x, y, x, y, r + vdr / 2 + self.r.hole_hole + SAFETY)
        if only is not None: return vb
        for cx, cy, hx, hy in self.keep_via: self.rect(vb, cx, cy, hx, hy, vr + 0.05)
        g = np.zeros((self.H, self.W), bool)
        for p in self.smd_pads: self.pad_shape(g, p)    # no via in / on an SMD pad (any net)
        vb |= ndimage.distance_transform_edt(~g) * RES < (vr + 0.2)
        g = np.zeros((self.H, self.W), bool)
        for p in self.gnd_tht: self.pad_shape(g, p)     # keep the In1 plane's thermal spokes whole
        vb |= ndimage.distance_transform_edt(~g) * RES < (vr + 1.0)
        g = np.zeros((self.H, self.W), bool)
        for p in self.tht_pads: self.pad_shape(g, p)    # a through-hole pad IS a via: none beside it. A via that
        vb |= ndimage.distance_transform_edt(~g) * RES < (vr + 0.2)   # overlaps its own net's pad leaves a sliver between the two
        return vb

    def slits(self, net):
        """Cells where a via of `net` would lengthen the slit that a through-hole pad, or a row of them, cuts into the ground planes."""
        g = np.zeros((self.H, self.W), bool); own = lambda n: max(0.2, self.r.cls[self.r.klass(n)]["clearance"])
        for p in self.tht_pads: self.pad_shape(g, p, own(p.GetNetname()))
        return ndimage.distance_transform_edt(~g) * RES < self.r.via(net)[0] / 2 + own(net) + WEB

def reachable(blk, vb, src, dst):
    """Is there any way at all? Floods the free cells of each layer and joins the floods where a
    via fits: a fraction of a second, where a search that ends in NO PATH takes a minute."""
    free = [~blk[l] for l in ROUTE_LAYERS]
    for li, iy, ix in src | dst: free[li][iy, ix] = True
    lab = []; base = 0
    for f in free:                                  # (a diagonal step needs both cells beside it: 4-neighbour regions)
        m, n = ndimage.label(f); lab.append(np.where(m > 0, m + base, 0)); base += n
    root = np.arange(base + 1)
    def find(a):
        while root[a] != a: root[a] = root[root[a]]; a = root[a]
        return a
    for a in range(len(lab)):
        for b in range(a):
            ok = ~vb & (lab[a] > 0) & (lab[b] > 0)
            for p, q in np.unique(np.stack([lab[a][ok], lab[b][ok]], 1), axis=0): root[find(p)] = find(q)
    return bool({find(lab[li][iy, ix]) for li, iy, ix in src} & {find(lab[li][iy, ix]) for li, iy, ix in dst})

def astar(grid, blk, vb, src, dst, toll=None, slits=None, max_nodes=3_000_000):
    """src / dst: sets of cells (layer index, iy, ix) -- a pad's centre, every cell on a
    track's centre line. `toll`: extra cost per cell, [layer 1, layer 2, ..., vias]; `slits`:
    cells where a via costs SLIT_COST more. Returns [(layer, iy, ix), ...] from a source to a
    target cell, or None."""
    L = ROUTE_LAYERS; H, W = grid.H, grid.W
    m = np.ones((H, W), bool)
    for _, iy, ix in dst: m[iy, ix] = False
    # distance to the nearest target as the crow flies: never more than the cost of a path
    # (9.899 = 14 / sqrt 2, so that a diagonal step cannot cost less than it gains)
    h = np.floor(9.899 * ndimage.distance_transform_edt(m)).astype(np.int64)
    openq = []; best = {}; came = {}
    for s in src: best[s] = 0; openq.append((int(h[s[1], s[2]]), 0, s))
    heapq.heapify(openq)
    # the copper being joined is no obstacle to the link -- on its own layer: the same spot on
    # the other layer may belong to another net (that an end is legal: see ends_on())
    own = src | dst
    if not reachable(blk, vb, src, dst): return None
    free = lambda li, iy, ix: not blk[L[li]][iy, ix] or (li, iy, ix) in own
    n = 0
    while openq:
        f, gc, s = heapq.heappop(openq)
        if gc > best.get(s, 1e18): continue
        if s in dst:
            path = [s]
            while s in came: s = came[s]; path.append(s)
            return [(L[a], b, c) for a, b, c in reversed(path)]
        n += 1
        if n > max_nodes: return None
        li, iy, ix = s; lc = LAYER_COST.get(L[li], 1.0); p = came.get(s)
        way = (iy - p[1], ix - p[2]) if p and p[0] == li else None
        for dy, dx, c in ((1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)):
            y, x = iy + dy, ix + dx
            if not (0 <= y < H and 0 <= x < W) or not free(li, y, x): continue
            if dy and dx and not (free(li, iy + dy, ix) and free(li, iy, ix + dx)): continue   # no corner cutting
            t = (li, y, x); ng = gc + c * lc + (TURN_COST if way and way != (dy, dx) else 0) + (int(toll[li][y, x]) if toll else 0)
            if ng < best.get(t, 1e18):
                best[t] = ng; came[t] = s; heapq.heappush(openq, (ng + int(h[y, x]), ng, t))
        if not vb[iy, ix]:
            for lj in range(len(L)):
                if lj == li or blk[L[lj]][iy, ix]: continue
                t = (lj, iy, ix); ng = gc + VIA_COST + (SLIT_COST if slits is not None and slits[iy, ix] else 0) + (int(toll[-1][iy, ix]) if toll else 0)
                if ng < best.get(t, 1e18):
                    best[t] = ng; came[t] = s; heapq.heappush(openq, (ng + int(h[iy, ix]), ng, t))
    return None

# ---- which copper belongs together --------------------------------------------------
# Items are known by their UUIDs, never by the text of a DRC report: KiCad writes that in the
# language of the user's desktop (a German system calls a pad "Durchsteckpad 1 [BR_NEG] von JP_BR").
def item(board, uuid):
    return board.GetItem(pcbnew.KIID(uuid)).Cast()
def is_pad(it): return it.GetClass() == "PAD"
def pad_ref(p): return p.GetParentFootprint().GetReference()
def name_of(it):
    return pad_ref(it) if is_pad(it) else {"PCB_VIA": "via", "ZONE": "pour"}.get(it.GetClass(), "track")

def cluster(board, it, through=lambda t: True):
    """Every pad, via and track this item is connected with, itself included, sorted by
    UUID. `through` can refuse a track or via: the walk then stops there."""
    conn = board.GetConnectivity(); seen = {}; todo = [it] if isinstance(it, pcbnew.BOARD_ITEM) else list(it)
    while todo:
        x = todo.pop(); k = x.m_Uuid.AsString()
        if k in seen or x.GetClass() == "ZONE": continue
        seen[k] = x
        todo += [t.Cast() for t in conn.GetConnectedTracks(x) if through(t.Cast())] + list(conn.GetConnectedPads(x))
    return [seen[k] for k in sorted(seen)]

def ends_on(board, grid, rules, items, net, w):
    """Where a new track of width `w` may start or end on this copper: {(layer index, iy, ix):
    exact point}. Pads and vias at their centres, tracks anywhere along their centre lines (at
    the grid cell itself: it is within 0.07 mm of the line, and tidy_tracks.py centres it).
    The round end of the new track must lie inside the copper it lands on, or be legal by itself."""
    out = {}; legal = []
    def offer(l, x, y, size, exact):
        iy, ix = grid.cell(x, y)
        if size < w - 1e-6:
            if not legal: legal.append(grid.blocked(net, w, 0.0))
            if legal[0][l][iy, ix]: return
        out.setdefault((ROUTE_LAYERS.index(l), iy, ix), exact or grid.pos(iy, ix))
    for it in items:
        layers = [l for l in ROUTE_LAYERS if it.IsOnLayer(board.GetLayerID(l))]
        if it.GetClass() == "PCB_TRACK":
            a, e = it.GetStart(), it.GetEnd(); ax, ay, ex, ey = to_mm(a.x), to_mm(a.y), to_mm(e.x), to_mm(e.y)
            n = max(1, int(math.dist((ax, ay), (ex, ey)) / (RES / 2)))
            for l in layers:
                for k in range(n + 1): offer(l, ax + (ex - ax) * k / n, ay + (ey - ay) * k / n, to_mm(it.GetWidth()), None)
        else:
            c = it.GetPosition(); x, y = to_mm(c.x), to_mm(c.y)
            size = min(to_mm(it.GetSize().x), to_mm(it.GetSize().y)) if is_pad(it) else to_mm(it.GetWidth())
            for l in layers:
                # a through-hole pad only where it has copper now (none on a layer where nothing connects)
                if not is_pad(it) or it.FlashLayer(board.GetLayerID(l)): offer(l, x, y, size, (x, y))
    return out

def anchors(items):
    """[(x, y, uuid, item), ...]: pad and via centres, both ends of every track."""
    out = []
    for it in items:
        for q in ((it.GetStart(), it.GetEnd()) if it.GetClass() == "PCB_TRACK" else (it.GetPosition(),)): out.append((to_mm(q.x), to_mm(q.y), it.m_Uuid.AsString(), it))
    return out

def open_links(board):
    """What is still to be connected, as [link, ...], shortest first: per net the shortest set
    of lines that joins its separate pieces of copper. KiCad's DRC lists the same gaps, but
    names other items for one gap from run to run, and the order of the links decides the
    result; this list depends on the board alone. Ground is not in it: see report()."""
    board.BuildConnectivity(); nets = {}
    for it in [p for fp in board.GetFootprints() for p in fp.Pads()] + [t.Cast() for t in board.GetTracks()]:
        if it.GetNetCode() > 0 and it.GetNetname() != "GND": nets.setdefault(it.GetNetname(), {})[it.m_Uuid.AsString()] = it
    links = []
    for net in sorted(nets):
        left = nets[net]; groups = []
        while left:
            g = cluster(board, left[min(left)]); groups.append(anchors(g))
            for it in g: left.pop(it.m_Uuid.AsString(), None)
        lines = []
        for j in range(len(groups)):
            for i in range(j):
                d, a, b = min((round(math.dist(p[:2], q[:2]), 3), p[2:], q[2:]) for p in groups[i] for q in groups[j])
                lines.append((d, a[0], b[0], a[1], b[1], i, j))
        root = list(range(len(groups)))
        for d, ka, kb, a, b, i, j in sorted(lines, key=lambda t: t[:3]):
            if root[i] == root[j]: continue
            root = [root[i] if r == root[j] else r for r in root]
            links.append(dict(net=net, ids=[ka, kb], names=[name_of(a), name_of(b)], length=d))
    return sorted(links, key=lambda u: (u["length"], u["net"], u["ids"]))

def report(pcb):
    """What KiCad's DRC says of a board file: (open links, errors, positions of dangling track
    ends). The links are worked out by open_links(), ground pads without a way to the planes added."""
    d = run_drc(pcb); links = []
    if d["unconnected_items"]:
        board = pcbnew.LoadBoard(pcb); links = open_links(board); pads = {}
        for i in (i for u in d["unconnected_items"] for i in u["items"]):
            it = item(board, i["uuid"])
            if it.GetNetname() == "GND" and is_pad(it): pads[pad_ref(it)] = it.m_Uuid.AsString()
        links += [dict(net="GND", ids=[pads[r]], names=[r, "planes"], length=0.0) for r in sorted(pads)]
        for u in d["unconnected_items"][len(links):]: links.append(dict(net="?", ids=[], names=["KiCad", "reports more"], length=0.0))
    return (links, [v for v in d["violations"] if v["severity"] == "error"],
            sorted((v["items"][0]["pos"]["x"], v["items"][0]["pos"]["y"]) for v in d["violations"] if v["type"] == "track_dangling"))

def clean_stubs(pcb):
    """KiCad's dangling-end test counts a segment shorter than its own width as connected
    at one end only (both ends touch the same neighbours) and reports the other end. Such
    a stub lies inside the copper it joins, so it is redundant: delete it, and keep the
    deletion only if nothing came apart."""
    todo, errs0, dangling = report(pcb)
    removed = 0
    for x, y in dangling:
        board = pcbnew.LoadBoard(pcb)
        hit = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and not t.IsLocked() and to_mm(t.GetLength()) < to_mm(t.GetWidth())
               and min(math.dist((x, y), (to_mm(t.GetStart().x), to_mm(t.GetStart().y))), math.dist((x, y), (to_mm(t.GetEnd().x), to_mm(t.GetEnd().y)))) < 0.01]
        if not hit:
            continue
        keep = open(pcb, "rb").read()
        board.Delete(hit[0]); refill(board); pcbnew.SaveBoard(pcb, board)
        after, errs, _ = report(pcb)
        if len(after) > len(todo) or len(errs) > len(errs0):
            open(pcb, "wb").write(keep)                 # it mattered after all: put it back
        else:
            removed += 1
    return removed

def add_path(board, grid, rules, net, width, path, a_xy, b_xy):
    """Path cells -> tracks and vias; returns the new items. a_xy / b_xy are the end points: a
    pad's exact centre, or the grid cell on a track's centre line."""
    code = board.FindNet(net).GetNetCode(); vd, vdr = rules.via(net)
    pts = [(l,) + grid.pos(iy, ix) for l, iy, ix in path]
    pts[0] = (pts[0][0], a_xy[0], a_xy[1]); pts[-1] = (pts[-1][0], b_xy[0], b_xy[1])
    new = []; i = 0
    while i < len(pts) - 1:
        l, x, y = pts[i]
        if pts[i + 1][0] != l:                     # layer change: a through via here
            v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            v.SetWidth(mm(vd)); v.SetDrill(mm(vdr)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNetCode(code); board.Add(v); new.append(v); i += 1
            continue
        j = i + 1                                   # extend while collinear on this layer
        while (j + 1 < len(pts) and pts[j + 1][0] == l and
               abs((pts[j][1] - x) * (pts[j + 1][2] - pts[j][2]) - (pts[j][2] - y) * (pts[j + 1][1] - pts[j][1])) < 1e-9):
            j += 1
        t = pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetEnd(pcbnew.VECTOR2I(mm(pts[j][1]), mm(pts[j][2])))
        t.SetWidth(mm(width)); t.SetLayer(board.GetLayerID(l)); t.SetNetCode(code); board.Add(t); new.append(t)
        i = j
    return new

def route_link(board, pcb, rules, u, done={}, ripped={}):
    """Route one open link on `board`. If no way is left because links this script laid
    before (done: {link: its items}) are in it, look through them, at a toll that grows with
    every time a link had to give way (ripped). Returns (line for the log or None = no
    path, the new items, the links whose copper now has to come out)."""
    net = u["net"]; what = f"{net:10s} {u['names'][0]:10s} <-> {u['names'][1]:10s}"
    if not u["ids"]: return None, [], []
    if net == "GND":                               # ground is the planes' business: give the pad a via to them
        import stitch
        n = stitch.fanout(board, pcb, only={u["names"][0]})
        return f"  {what} {n} via(s) to the planes" if n else None, [], []
    board.BuildConnectivity(); uid = lambda its: {i.m_Uuid.AsString() for i in its}
    A, B = (cluster(board, item(board, k)) for k in u["ids"])
    if uid(A) & uid(B): return f"  {what} connected by an earlier link", [], []
    def light(items):                              # nothing but signal current can flow to this side
        refs = {pad_ref(i) for i in items if is_pad(i)}
        return bool(refs) and all(light_ref(r) for r in refs)
    signal = rules.klass(net) not in ("HighCurrent", "Power"); thin = light(A) or light(B)
    widths = [rules.width(net)]
    if widths[0] > RELIEF_W: widths.append(RELIEF_W)
    if thin and widths[0] > NECK_W: widths.append(NECK_W)
    if signal and widths[-1] > LAST_W: widths.append(LAST_W)
    if not signal and not thin:
        # amperes: join the thick part of both sides, never the thin branch to some resistor on it
        need = min(rules.width(net), RELIEF_W); vd = rules.via(net)[0]
        for side in (A, B):
            trunk = cluster(board, [i for i in side if is_pad(i) and not light_ref(pad_ref(i))], lambda t: to_mm(t.GetWidth()) > (vd if t.GetClass() == "PCB_VIA" else need) - 0.01)
            if trunk: side[:] = trunk
    grid = Grid(board, rules)                       # read the board again: earlier links are obstacles now
    ends = {w: [ends_on(board, grid, rules, side, net, w) for side in (A, B)] for w in widths}
    laid = {k: uid(its) for k, its in done.items() if its}; li = ROUTE_LAYERS.index; slits = grid.slits(net)
    for through in (False, True) if laid else (False,):
        skip = set().union(*laid.values()) if through else ()
        vb = grid.via_blocked(net, skip); walls = {}
        for w in widths:
            src, dst = ends[w]
            if not src or not dst: continue
            toll = None
            if through:
                walls = {k: (grid.blocked(net, w, SAFETY, (), its), grid.via_blocked(net, (), its)) for k, its in laid.items()}
                price = {k: RIP_COST * (1 + 2 * ripped.get(k, 0)) for k in walls}
                toll = [sum(price[k] * walls[k][0][l].astype(np.int32) for k in walls) for l in ROUTE_LAYERS] + [sum(10 * price[k] * walls[k][1].astype(np.int32) for k in walls)]
            path = astar(grid, grid.blocked(net, w, SAFETY, skip), vb, set(src), set(dst), toll, slits)
            if not path: continue
            cross = [k for k, (wb, wv) in walls.items() if any(wb[l][y, x] for l, y, x in path) or any(wv[p[1], p[2]] for p, q in zip(path, path[1:]) if p[0] != q[0])]
            new = add_path(board, grid, rules, net, w, path, src[(li(path[0][0]),) + path[0][1:]], dst[(li(path[-1][0]),) + path[-1][1:]])
            length = sum(math.dist(grid.pos(p[1], p[2]), grid.pos(q[1], q[2])) for p, q in zip(path, path[1:])); nv = sum(1 for i in new if i.GetClass() == "PCB_VIA")
            note = "" if w == widths[0] else (f"  (necked down from {widths[0]} mm: signal-level branch)" if w == NECK_W and widths[0] > NECK_W
                                              else f"  (reduced from {widths[0]} mm: no room at the class width)")
            return f"  {what} {length:5.1f} mm, {w} mm wide, {len(new) - nv} segments, {nv} via(s){note}", new, cross
    return None, [], []

def finish(pcb, rips=RIPS):
    """Close every open link of the board file; returns (links left, DRC errors)."""
    rules = Rules(pcb); todo, errors, _ = report(pcb)
    print(f"{len(todo)} open connection(s), {len(errors)} DRC error(s)")
    if todo:
        # Short local links first: they need the space next to their pads, a long one can go round.
        # A link that finds no way takes the place of the one in its way, which is laid again
        # afterwards -- the router's own copper is never touched.
        board = pcbnew.LoadBoard(pcb); configure(board)
        links = dict(enumerate(todo)); queue = list(links); done = {}; lines = {}; ripped = {}; failed = []
        while queue:
            k = queue.pop(0)
            line, new, cross = route_link(board, pcb, rules, links[k], done if sum(ripped.values()) < rips else {}, ripped)
            if line is None: failed.append(k); continue
            order = list(done)                      # a later link of the same net may start on the copper of the one that goes
            out = [v for v in order if v in cross or any(links[c]["net"] == links[v]["net"] and order.index(c) < order.index(v) for c in cross)]
            for v in out:
                for t in done.pop(v): board.Delete(t)
                lines.pop(v); ripped[v] = ripped.get(v, 0) + 1; queue.append(v)
            if out: print(f"  {links[k]['net']} takes the place of {', '.join(links[v]['net'] for v in out)}")
            done[k] = new; lines[k] = line
        prune_zero_length(board); refill(board); pcbnew.SaveBoard(pcb, board)
        print(f"{len(lines)} link(s) routed" + (f", {sum(ripped.values())} of them moved out of the way once more" if ripped else ""))
        for k in sorted(lines): print(lines[k])
        for k in sorted(failed): print(f"  {links[k]['net']:10s} {links[k]['names'][0]:10s} <-> {links[k]['names'][1]:10s} NO PATH")
        # anything KiCad still reports open (a joint that only looked connected): one plain pass
        rest = report(pcb)[0]
        if rest and not failed:
            board = pcbnew.LoadBoard(pcb); configure(board)
            for u in rest: print(route_link(board, pcb, rules, u)[0] or f"  {u['net']:10s} NO PATH")
            prune_zero_length(board); refill(board); pcbnew.SaveBoard(pcb, board)
    n = clean_stubs(pcb)
    if n: print(f"removed {n} redundant stub segment(s) (shorter than their own width, inside the copper they joined)")
    todo, errors, _ = report(pcb)
    if not todo and not errors:                     # both power-ground nets are whole: make them one again
        import stitch
        line = stitch.join_ct(pcb)
        if line: print(line)
        todo, errors, _ = report(pcb)
    print(f"result: {len(todo)} open connection(s), {len(errors)} DRC error(s)")
    for u in todo: print(f"  open: {u['net']:10s} {u['names'][0]} <-> {u['names'][1]}")
    for e in errors: print("  DRC:", e["type"], "|", "; ".join(i["description"][:60] for i in e["items"]))
    return len(todo), len(errors)

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--rips", type=int, default=RIPS, help=f"how many times a link may push another one of this script's own aside (default {RIPS})")
    a = ap.parse_args()
    seed_ids("finish_routes", a.src)
    sys.exit(3 if any(finish(a.src, a.rips)) else 0)

if __name__ == "__main__":
    main()
