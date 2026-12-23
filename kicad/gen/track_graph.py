"""The routed copper of one net as a network: pads, vias and junctions joined by pieces of track.

Tracks of one net have no clearance rule between them, so two of them, or a track and a pad, may
overlap side by side without sharing an end. That is a connection all the same. A graph that
only follows track ends misses it, and a raster merges tracks that merely pass close by; both
mistakes have been made here (errata #58). NetGraph works on the outlines: every place where copper of the net
touches or crosses is a node, whatever the tracks' ends do.

  g = NetGraph(board, "PGND")
  g.rings(), g.hole(...)            closed loops, and the bare laminate inside them
  g.path("T1.2", "C_main.2")        the shortest way along the copper: points, length, pieces
  g.flow("T1.2", {"C_main.2": 1.0}) the current through every way there is: potentials, amperes per piece and via

Used by loop_audit.py, ground_audit.py, offset_audit.py and tidy_tracks.py.
Resistances: against a 0.1 mm field solution of both boards (26 pairs of pads) within 6 % for paths of 8 mohm
and more, within 1.6 mohm below that. Not in it: zones (only GND has them), solder on the tracks.
"""
import collections, heapq, math
import numpy as np
import pcbnew

mm = pcbnew.ToMM
TOUCH = 0.005             # mm: copper that overlaps by more than this is one conductor
RHO = 1.72e-8             # ohm.m, copper
# finished copper per layer, um (JLC04161H-7628: 1 oz outer, 0.5 oz inner)
THICK = {"F.Cu": 35.0, "In1.Cu": 15.2, "In2.Cu": 15.2, "B.Cu": 35.0}
STACK = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
# layer-to-layer distance along a barrel, mm (prepreg 0.2104, core 1.065, + copper)
SPAN = {("F.Cu", "In1.Cu"): 0.2104 + 0.025, ("In1.Cu", "In2.Cu"): 1.065 + 0.015, ("In2.Cu", "B.Cu"): 0.2104 + 0.025}
PLATING = 18e-6           # m, barrel plating

def barrel_ohm(drill, la, lb):
    """A plated hole (drill in mm) between two layers."""
    span = sum(SPAN[(STACK[q], STACK[q + 1])] for q in range(STACK.index(la), STACK.index(lb)))
    return RHO * span * 1e-3 / (math.pi * max(drill, 0.3) * 1e-3 * PLATING)

def poly_area(poly):
    return 0.5 * sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))

def lerp(a, e, u): return (a[0] + u * (e[0] - a[0]), a[1] + u * (e[1] - a[1]))

def on_seg(q, a, e):
    """Parameter (0..1) of the point of segment a-e nearest to q."""
    dx, dy = e[0] - a[0], e[1] - a[1]; L2 = dx * dx + dy * dy
    return 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / L2))

def closest(a, e, c, f):
    """Closest approach of two segments: (distance, parameter on a-e, parameter on c-f)."""
    rx, ry, sx, sy = e[0] - a[0], e[1] - a[1], f[0] - c[0], f[1] - c[1]; den = rx * sy - ry * sx
    if abs(den) > 1e-9:
        u = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den; v = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
        if 0 <= u <= 1 and 0 <= v <= 1: return 0.0, u, v
    best = None
    for u in (0.0, 1.0):
        q = lerp(a, e, u); v = on_seg(q, c, f); d = math.dist(q, lerp(c, f, v))
        if best is None or d < best[0] - 1e-9: best = (d, u, v)
    for v in (0.0, 1.0):
        q = lerp(c, f, v); u = on_seg(q, a, e); d = math.dist(q, lerp(a, e, u))
        if d < best[0] - 1e-9: best = (d, u, v)
    return best

def merged(a, e, w, c, f, w2):
    """The stretch (u0, u1) of track a-e whose edge lies inside track c-f, or None: there the two are one piece of copper."""
    L = math.dist(a, e)
    if L < 1e-6: return None
    nx, ny = -(e[1] - a[1]) / L * w / 2, (e[0] - a[0]) / L * w / 2; out = []
    for s in (1, -1):
        p, q = (a[0] + s * nx, a[1] + s * ny), (e[0] + s * nx, e[1] + s * ny)
        d, u, _ = closest(p, q, c, f)
        if d > w2 / 2 - TOUCH: continue
        inside = lambda t: math.dist(lerp(p, q, t), lerp(c, f, on_seg(lerp(p, q, t), c, f))) <= w2 / 2 - TOUCH
        for far in (0.0, 1.0):          # the distance to a segment is convex along a line: one crossing on each side
            lo, hi = u, far
            if inside(far): out.append(far); continue
            for _ in range(24):
                m = (lo + hi) / 2
                if inside(m): lo = m
                else: hi = m
            out.append(lo)
    return (min(out), max(out)) if out else None

def outline(pts):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in pts: ps.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    return ps

def enclosed(poly):
    """Area inside a closed line, mm2, also when it crosses itself (poly_area() is the net area then: what a uniform field sees)."""
    ps = outline(poly); ps.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST); return ps.Area() / 1e12

def stadium(a, e, w):
    """Outline of a piece of track with its round ends (a == e: a disc)."""
    t = math.atan2(e[1] - a[1], e[0] - a[0])
    return [(c[0] + w / 2 * math.cos(t + s + k * math.pi / 12), c[1] + w / 2 * math.sin(t + s + k * math.pi / 12))
            for c, s in ((e, -math.pi / 2), (a, math.pi / 2)) for k in range(13)]

def inside_ring(q, ring):
    """Is the point inside the closed polygon given as a list of sides?"""
    c = False
    for (x1, y1), (x2, y2) in ring:
        if (y1 > q[1]) != (y2 > q[1]) and q[0] < (x2 - x1) * (q[1] - y1) / (y2 - y1) + x1: c = not c
    return c

class NetGraph:
    """nodes   [(kind, x, y)], kind = pad / via / junction          named   {"REF.pad": [node, ...]}
    edges   [(node, node, length mm, width mm, layer name)]         piece   per edge (track index, from mm, to mm), or None for a joint
    tracks  the board's track objects                               vias    {node: via object}
    A joint is copper that touches although it is more than 2.5 widths away along the tracks (nearer than that it is
    a step of one and the same trace, and would add 1.2 mohm at most)."""
    def __init__(self, board, netname):
        self.board, self.net = board, netname
        self.tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname]
        vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == netname]
        pads = [(fp.GetReference(), p) for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetname() == netname]
        self.copper = vias + [p for _, p in pads]
        self.nodes = []; self.named = collections.defaultdict(list); self.vias = {}; self.edges = []; self.piece = []; self.adj = collections.defaultdict(list)
        def add(kind, x, y): self.nodes.append((kind, x, y)); return len(self.nodes) - 1
        lands = []               # (node, sides of the outline or None for a disc, x, y, radius, layer test, smallest size)
        for ref, p in pads:
            c = (mm(p.GetPosition().x), mm(p.GetPosition().y)); k = add("pad", *c); self.named[f"{ref}.{p.GetNumber()}"].append(k)
            o = p.GetEffectivePolygon().Outline(0); pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
            lands.append((k, list(zip(pts, pts[1:] + pts[:1])), *c, max(math.dist(q, c) for q in pts), p.IsOnLayer, mm(min(p.GetSize().x, p.GetSize().y))))
        for v in vias:
            c = (mm(v.GetPosition().x), mm(v.GetPosition().y)); k = add("via", *c); self.vias[k] = v
            lands.append((k, None, *c, mm(v.GetWidth()) / 2, v.IsOnLayer, mm(v.GetWidth())))
        S = self.S = [((mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth()), t.GetLayer()) for t in self.tracks]
        # ---- where a track runs over a pad or via: that stretch of it IS the pad
        runs, rim = [], []       # per track [(u0, u1, node)];  (track, u, node, distance, width): the land touches the track's edge only
        for i, (a, e, w, layer) in enumerate(S):
            r = []; L = math.dist(a, e)
            for k, sides, x, y, R, on, size in lands:
                u = on_seg((x, y), a, e); d = math.dist((x, y), lerp(a, e, u))
                if d > R + w / 2 or not on(layer): continue
                if sides is None:
                    if d < R:
                        if L < 1e-9: r.append((0.0, 1.0, k)); continue
                        dx, dy = e[0] - a[0], e[1] - a[1]; foot = ((x - a[0]) * dx + (y - a[1]) * dy) / (L * L)      # on the endless line
                        h = math.sqrt(max(R * R - ((x - a[0]) * dy - (y - a[1]) * dx) ** 2 / (L * L), 0.0)) / L
                        r.append((max(0.0, foot - h), min(1.0, foot + h), k))
                    elif d < R + w / 2 - TOUCH: rim.append((i, u, k, d - R, min(w, size)))
                    continue
                if L < 1e-9:
                    if inside_ring(a, sides): r.append((0.0, 1.0, k))
                    continue
                near = [closest(a, e, p, q) for p, q in sides]; cuts = sorted({0.0, 1.0} | {c[1] for c in near if c[0] == 0.0}); got = False
                for u0, u1 in zip(cuts, cuts[1:]):
                    if not inside_ring(lerp(a, e, (u0 + u1) / 2), sides): continue
                    got = True
                    if r and r[-1][2] == k and r[-1][1] == u0: r[-1] = (r[-1][0], u1, k)
                    else: r.append((u0, u1, k))
                best = min(near, key=lambda c: c[0])
                if not got and best[0] < w / 2 - TOUCH: rim.append((i, best[1], k, best[0], min(w, size)))
            runs.append(r)
        # ---- where two tracks touch: both ends of the stretch on which they are one piece of copper, or the point where they cross
        touch = []               # (track, u, track, u, distance, width)
        box = [(min(a[0], e[0]) - w / 2, min(a[1], e[1]) - w / 2, max(a[0], e[0]) + w / 2, max(a[1], e[1]) + w / 2) for a, e, w, _ in S]
        for i, (a, e, w, layer) in enumerate(S):
            for j in range(i):
                c, f, w2, l2 = S[j]
                if l2 != layer or box[i][0] > box[j][2] or box[j][0] > box[i][2] or box[i][1] > box[j][3] or box[j][1] > box[i][3]: continue
                d, u, v = closest(a, e, c, f)
                if d > (w + w2) / 2 - TOUCH: continue
                m, m2 = merged(a, e, w, c, f, w2), merged(c, f, w2, a, e, w)
                long = lambda m, p, q: m is not None and (m[1] - m[0]) * math.dist(p, q) > (w + w2) / 2
                spots = [(uu, None) for uu in m] if long(m, a, e) else [(u, v)]
                if long(m2, c, f): spots += [(None, vv) for vv in m2]
                for uu, vv in spots:
                    if uu is None: uu = on_seg(lerp(c, f, vv), a, e)
                    if vv is None: vv = on_seg(lerp(a, e, uu), c, f)
                    touch.append((i, uu, j, vv, math.dist(lerp(a, e, uu), lerp(c, f, vv)), min(w, w2)))
        # ---- nodes along each track, pieces between them
        cluster = {}
        def node_at(i, u):
            a, e, w, layer = S[i]
            for u0, u1, k in runs[i]:
                if u0 - 1e-9 <= u <= u1 + 1e-9: return k
            pt = lerp(a, e, u); key = (layer, round(pt[0], 3), round(pt[1], 3))
            if key not in cluster:
                for (l2, x2, y2), k2 in cluster.items():
                    if l2 == layer and math.dist(pt, (x2, y2)) <= max(0.02, w / 4): cluster[key] = k2; break
                else: cluster[key] = add("junction", *pt)
            return cluster[key]
        cuts = [[0.0, 1.0] + [u for u0, u1, k in r for u in (u0, u1)] for r in runs]
        for i, u, *_ in rim: cuts[i].append(u)
        for i, u, j, v, *_ in touch: cuts[i].append(u); cuts[j].append(v)
        for i, (a, e, w, layer) in enumerate(S):
            L = math.dist(a, e); us = sorted(set(cuts[i])); ks = [node_at(i, u) for u in us]
            for u0, u1, k1, k2 in zip(us, us[1:], ks, ks[1:]): self._edge(k1, k2, (u1 - u0) * L, w, board.GetLayerName(layer), (i, u0 * L, u1 * L))
        # ---- joints
        def joint(k1, k2, d, w, layer):
            if k1 != k2 and not self._near(k1, k2, 2.5 * w): self._edge(k1, k2, d, w, layer, None)
        for i, u, k, d, w in rim: joint(node_at(i, u), k, d, w, board.GetLayerName(S[i][3]))
        for i, u, j, v, d, w in touch: joint(node_at(i, u), node_at(j, v), d, w, board.GetLayerName(S[i][3]))
        for n, (k, sides, x, y, R, on, size) in enumerate(lands):       # a via or pad that overlaps a pad
            for k2, sides2, x2, y2, R2, on2, size2 in lands[:n]:
                if math.dist((x, y), (x2, y2)) > R + R2 or (sides is None and sides2 is None): continue
                one, two = self.copper[k - len(pads)] if k in self.vias else pads[k][1], pads[k2][1]
                l = next((l for l in STACK if on(board.GetLayerID(l)) and on2(board.GetLayerID(l))), None)
                if l and one.GetEffectiveShape(board.GetLayerID(l)).Collide(two.GetEffectiveShape(board.GetLayerID(l)), 0): joint(k, k2, 0.0, min(size, size2), l)

    def _edge(self, a, b, L, w, layer, piece):
        if a == b: return
        n = len(self.edges); self.edges.append((a, b, L, w, layer)); self.piece.append(piece); self.adj[a].append((b, n)); self.adj[b].append((a, n))

    def _near(self, a, b, limit):
        """Is b within `limit` mm of a along the copper known so far?"""
        dist = {a: 0.0}; h = [(0.0, a)]
        while h:
            c, u = heapq.heappop(h)
            if u == b: return True
            if c > dist[u]: continue
            for v, n in self.adj[u]:
                nc = c + self.edges[n][2]
                if nc <= limit and nc < dist.get(v, 1e18): dist[v] = nc; heapq.heappush(h, (nc, v))
        return False

    def rings(self):
        """Closed loops in the copper: (polygon, [edge index, ...], [node, ...]) per independent loop."""
        uniq = {}
        for n, (a, b, L, w, l) in enumerate(self.edges):
            key = (min(a, b), max(a, b))
            if key not in uniq or L < self.edges[uniq[key]][2]: uniq[key] = n
        self.uadj = collections.defaultdict(list)
        for (a, b), n in uniq.items(): self.uadj[a].append((b, n)); self.uadj[b].append((a, n))
        # a spanning tree out of the shortest pieces: every piece left over closes one ring, and is the longest in it
        group = {k: k for k in self.uadj}; tree = collections.defaultdict(list); left = []
        def find(k):
            while group[k] != k: group[k] = group[group[k]]; k = group[k]
            return k
        for (a, b), n in sorted(uniq.items(), key=lambda t: (self.edges[t[1]][2], t[1])):
            ra, rb = find(a), find(b)
            if ra == rb: left.append((a, b, n)); continue
            group[ra] = rb; tree[a].append((b, n)); tree[b].append((a, n))
        out = []
        for a, b, n in left:
            prev = {a: None}; st = [a]
            while b not in prev:
                u = st.pop()
                for v, m in tree[u]:
                    if v not in prev: prev[v] = (u, m); st.append(v)
            cyc, es, u = [b], [], b
            while prev[u]: u, m = prev[u]; cyc.append(u); es.append(m)
            out.append(([self.nodes[k][1:] for k in cyc], es + [n], cyc))
        return out

    def hole(self, poly, es):
        """Bare laminate inside a ring, mm2: its outline minus the net's copper on the ring's layers (0: the traces fill it -- a blob, not a ring)."""
        F = pcbnew.SHAPE_POLY_SET.PM_FAST; ring = outline(poly); ring.Simplify(F); layers = {self.edges[n][4] for n in es}
        x0, y0, x1, y1 = min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)
        for a, e, w, l in self.S:
            if self.board.GetLayerName(l) in layers and min(a[0], e[0]) - w / 2 < x1 and max(a[0], e[0]) + w / 2 > x0 and min(a[1], e[1]) - w / 2 < y1 and max(a[1], e[1]) + w / 2 > y0:
                ring.BooleanSubtract(outline(stadium(a, e, w)), F)
        for it in self.copper:
            c = (mm(it.GetPosition().x), mm(it.GetPosition().y)); pad = it.GetClass() == "PAD"; r = mm(max(it.GetSize().x, it.GetSize().y)) if pad else mm(it.GetWidth())
            if x0 - r < c[0] < x1 + r and y0 - r < c[1] < y1 + r and any(it.IsOnLayer(self.board.GetLayerID(l)) for l in layers):
                ring.BooleanSubtract(it.GetEffectivePolygon() if pad else outline(stadium(c, c, r)), F)
        return ring.Area() / 1e12

    def path(self, src, dst):
        """Shortest way along the copper between two pads: (points, length mm, edges) or None."""
        S, D = set(self.named.get(src, [])), set(self.named.get(dst, []))
        if not S or not D: return None
        dist = {s: 0.0 for s in S}; prev = {}; h = [(0.0, s) for s in sorted(S)]; end = None
        while h:
            c, u = heapq.heappop(h)
            if u in D: end = u; break
            if c > dist.get(u, 1e18): continue
            for v, n in self.adj[u]:
                nc = c + self.edges[n][2]
                if nc < dist.get(v, 1e18): dist[v] = nc; prev[v] = (u, n); heapq.heappush(h, (nc, v))
        if end is None: return None
        pts, es, u = [], [], end
        while u not in S:
            pts.append(self.nodes[u][1:]); u, n = prev[u]; es.append(n)
        pts.append(self.nodes[u][1:])
        return pts[::-1], dist[end], [self.edges[n] for n in es[::-1]]

    def resistors(self):
        """The copper as resistors: ({(node, layer or None): index}, [(index, index, ohm)] -- the edges first, in their order --, [(via node, layer, layer)]).
        A via is one node per layer it is used on, joined by its barrel; a pad or a junction is one node."""
        idx, R, barrels = {}, [], []
        sub = lambda k, l: idx.setdefault((k, l if k in self.vias else None), len(idx))
        for a, b, L, w, l in self.edges: R.append((sub(a, l), sub(b, l), max(RHO * L * 1e-3 / (w * 1e-3 * THICK[l] * 1e-6), 1e-7)))
        for k in sorted(self.vias):
            ls = [l for l in STACK if (k, l) in idx]
            for la, lb in zip(ls, ls[1:]): barrels.append((k, la, lb)); R.append((idx[(k, la)], idx[(k, lb)], barrel_ohm(mm(self.vias[k].GetDrill()), la, lb)))
        for ks in self.named.values():
            for k in ks: sub(k, None)
        return idx, R, barrels

    def flow(self, src, sinks):
        """Current in at pad `src`, out at the pads in `sinks` ({pad: A}), through every way there is. None when a pad is missing or not connected.
        volt {pad: V below src}, edge [A, per edge], via [(A, node, layer, layer)]"""
        idx, R, barrels = self.resistors()
        if not self.named.get(src) or any(not self.named.get(p) for p in sinks): return None
        at = {p: idx[(self.named[p][0], None)] for p in [src, *sinks]}
        N = len(idx); G = np.zeros((N, N)); adj = collections.defaultdict(list); rhs = np.zeros(N)
        for a, b, r in R: G[a, a] += 1 / r; G[b, b] += 1 / r; G[a, b] -= 1 / r; G[b, a] -= 1 / r; adj[a].append(b); adj[b].append(a)
        s = at[src]; seen = {s}; st = [s]
        while st:
            for v in adj[st.pop()]:
                if v not in seen: seen.add(v); st.append(v)
        if any(at[p] not in seen for p in sinks): return None
        for p, a in sinks.items(): rhs[at[p]] += a
        keep = sorted(seen - {s}); x = np.zeros(N)
        if keep: x[keep] = np.linalg.solve(G[np.ix_(keep, keep)], rhs[keep])        # volts below the source
        amps = [abs(x[a] - x[b]) / r for a, b, r in R]
        return dict(volt={p: float(x[idx[(ks[0], None)]]) for p, ks in self.named.items() if idx[(ks[0], None)] in seen}, edge=amps[:len(self.edges)],
                    via=[(a, *b) for a, b in zip(amps[len(self.edges):], barrels)])
