#!/usr/bin/env python3
"""Clean up after the routers: unused via escapes out, closed rings of copper open, every
track end on the CENTRE of the pad or via it connects to (or on the centre line of the track
it joins), no hair-thin copper bridges.

Both routers leave connections that are electrically fine and geometrically sloppy.
Freerouting ends a trace wherever it first touches a big pad; its session import snaps
to its own grid; the completion router joins a track at the nearest 0.1 mm cell. KiCad's
connectivity (and DRC) only ask whether the copper overlaps, so a 0.5 mm trace that
meets its pad with the rounded end cap alone -- its centre line stopping short of the
pad -- passes. The joint is then a neck narrower than the trace, the solder fillet of a
hand-soldered pad starts beside the trace instead of on it, and a later edit that moves
the part leaves the trace behind without anyone noticing.

For each such end this adds a short segment from the end to the centre (never wider
than the pad / via / track it lands on). KiCad's DRC is the judge of every change here: what
would open a connection, violate a clearance or leave a dangling end is taken out again.

    python3 kicad/gen/tidy_tracks.py --in kicad/smd/cambridge_reverb_smd.kicad_pcb
    python3 kicad/gen/tidy_tracks.py --in <board> --report      # measure only, change nothing

Exit code 0: nothing left to do; 3: a ring, a dangling end or a narrow bridge is left (listed),
which the gate would reject; anything else: a crash.
"""
import sys, os, math, argparse, collections
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from route_board import refill, run_drc, seed_ids
TOL = 0.002                       # mm: closer than this IS on the centre
mm, MM = pcbnew.ToMM, pcbnew.FromMM

def _xy(p): return (mm(p.x), mm(p.y))

def survey(board):
    """Every track end and what it lands on. Returns a list of dicts:
       kind  pad / via / track / free
       off   distance from the end to the centre (pad, via) or centre line (track), mm
       graze True when the centre-line end is OUTSIDE the pad copper (only the end cap touches)"""
    segs = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = collections.defaultdict(list); pads = collections.defaultdict(list); bynet = collections.defaultdict(list)
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA": vias[t.GetNetCode()].append(t)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() > 0: pads[p.GetNetCode()].append((fp.GetReference(), p, p.GetEffectivePolygon()))
    for t in segs: bynet[(t.GetNetCode(), t.GetLayer())].append(t)
    # centres that already HAVE a track end on them, per layer: a second end that merely brushes
    # the same pad or via with its end cap (a junction just outside it) is not a landing
    ends_at = set()
    for t in segs:
        for E in (t.GetStart(), t.GetEnd()): ends_at.add((t.GetLayer(), round(mm(E.x), 3), round(mm(E.y), 3)))
    def has_centre(layer, c): return (layer, round(c[0], 3), round(c[1], 3)) in ends_at
    out = []
    for t in segs:
        w = mm(t.GetWidth()); net = t.GetNetCode(); layer = t.GetLayer()
        for which, E in (("start", t.GetStart()), ("end", t.GetEnd())):
            e = _xy(E); best = None
            for ref, p, poly in pads[net]:
                if not p.IsOnLayer(layer): continue
                c = _xy(p.GetPosition()); d = math.dist(e, c)
                inside = p.HitTest(E)
                if inside or (not has_centre(layer, c) and d < max(mm(p.GetSize().x), mm(p.GetSize().y)) / 2 + w / 2 and poly.Collide(E, int(MM(w / 2 * 0.98)))):
                    cand = dict(kind="pad", off=d, graze=not inside, centre=c, limit=min(mm(p.GetSize().x), mm(p.GetSize().y)), what=f"{ref}.{p.GetNumber()}")
                    if best is None or d < best["off"]: best = cand
            if best is None:
                for v in vias[net]:
                    if not v.IsOnLayer(layer): continue
                    c = _xy(v.GetPosition()); d = math.dist(e, c)
                    if d < mm(v.GetWidth()) / 2 or (not has_centre(layer, c) and d < mm(v.GetWidth()) / 2 + w / 2 * 0.5):
                        cand = dict(kind="via", off=d, graze=d > mm(v.GetWidth()) / 2, centre=c, limit=mm(v.GetWidth()), what="via")
                        if best is None or d < best["off"]: best = cand
            if best is None:
                # another segment of the net on this layer: a shared end point, or a T-joint on its body
                for o in bynet[(net, layer)]:
                    if o is t: continue
                    a, b_ = _xy(o.GetStart()), _xy(o.GetEnd()); L = math.dist(a, b_)
                    if min(math.dist(e, a), math.dist(e, b_)) < TOL:
                        best = dict(kind="track", off=0.0, graze=False, centre=e, limit=mm(o.GetWidth()), what="end"); break
                    if L < 1e-6: continue
                    u = ((e[0] - a[0]) * (b_[0] - a[0]) + (e[1] - a[1]) * (b_[1] - a[1])) / (L * L)
                    if 0.0 < u < 1.0:
                        foot = (a[0] + u * (b_[0] - a[0]), a[1] + u * (b_[1] - a[1])); d = math.dist(e, foot)
                        if d < mm(o.GetWidth()) / 2 + w / 2 * 0.5 and (best is None or d < best["off"]):
                            best = dict(kind="track", off=d, graze=d > mm(o.GetWidth()) / 2, centre=foot, limit=mm(o.GetWidth()), what="body")
            if best is None:
                best = dict(kind="free", off=0.0, graze=False, centre=e, limit=w, what="")
            best.update(track=t, which=which, at=e, width=w, net=t.GetNetname(), layer=board.GetLayerName(layer))
            out.append(best)
    # an off-centre end is RESOLVED when short pieces of track lead from it to the centre (that is what tidy() adds)
    # without going further away: one of them, or two when the end was put on another track's centre line first
    at = lambda p: (round(p[0], 3), round(p[1], 3)); links = collections.defaultdict(list)
    for t in segs:
        a, b_ = at(_xy(t.GetStart())), at(_xy(t.GetEnd())); l = board.GetLayerName(t.GetLayer())
        links[l, a].append(b_); links[l, b_].append(a)
    for s in out:
        s["raw_off"] = s["off"]
        if s["off"] <= TOL: continue
        seen = set(); todo = [at(s["at"])]
        while todo:
            q = todo.pop()
            if q in seen or math.dist(q, s["centre"]) > s["off"] + 0.1: continue
            seen.add(q); todo += links[s["layer"], q]
        if at(s["centre"]) in seen: s["off"] = 0.0; s["graze"] = False
    return out

def summary(S):
    r = {}
    for kind in ("pad", "via", "track"):
        k = [s for s in S if s["kind"] == kind]
        off = [s for s in k if s["off"] > TOL]
        r[kind] = dict(ends=len(k), off_centre=len(off), max_off=round(max((s["off"] for s in off), default=0.0), 3),
                       graze=sum(1 for s in off if s["graze"]),
                       worst=[(s["what"], s["net"], round(s["off"], 2)) for s in sorted(off, key=lambda s: -s["off"])[:5]])
    r["free_ends"] = sum(1 for s in S if s["kind"] == "free")
    return r

def drc(pcb):
    """(open connections, errors and dangling ends as [(type, [(x, y), ...]), ...], narrow
    connections as KiCad reports them). Sorted: KiCad's own order changes from run to run."""
    d = run_drc(pcb); V = d["violations"]
    bad = sorted((v["type"], sorted((i["pos"]["x"], i["pos"]["y"]) for i in v["items"])) for v in V
                 if v["severity"] == "error" or v["type"] in ("track_dangling", "via_dangling"))
    return len(d["unconnected_items"]), bad, sorted((v for v in V if v["type"] == "connection_width"), key=lambda v: str(v["items"]))

def tidy(pcb, verbose=True):
    """Add the centring stubs to the board FILE; returns (added, kept, before, after)."""
    board = pcbnew.LoadBoard(pcb)
    before = summary(survey(board))
    unconn0, bad0, _ = drc(pcb)
    todo = [s for s in survey(board) if s["kind"] in ("pad", "via", "track") and s["off"] > TOL]
    seen = set(); stubs = []
    for s in todo:
        key = (s["layer"], round(s["at"][0], 4), round(s["at"][1], 4), round(s["centre"][0], 4), round(s["centre"][1], 4))
        if key in seen: continue
        seen.add(key)
        t = s["track"]
        n = pcbnew.PCB_TRACK(board)
        n.SetStart(pcbnew.VECTOR2I(MM(s["at"][0]), MM(s["at"][1]))); n.SetEnd(pcbnew.VECTOR2I(MM(s["centre"][0]), MM(s["centre"][1])))
        n.SetWidth(MM(min(s["width"], s["limit"]))); n.SetLayer(t.GetLayer()); n.SetNetCode(t.GetNetCode())
        board.Add(n); stubs.append((n, s))
    keep = open(pcb, "rb").read()
    removed = 0
    for rounds in range(4):
        refill(board); pcbnew.SaveBoard(pcb, board)
        unconn, bad, _ = drc(pcb)
        new = [b for b in bad if b not in bad0]
        if not new and unconn <= unconn0:
            break
        # take out every stub that sits at a reported position
        pts = [(x, y) for _, items in new for (x, y) in items]
        board = pcbnew.LoadBoard(pcb)
        victims = []
        for t in board.GetTracks():
            if t.GetClass() != "PCB_TRACK": continue
            a, b_ = _xy(t.GetStart()), _xy(t.GetEnd())
            for (n_, s) in stubs:
                sa, sb = _xy(n_.GetStart()), _xy(n_.GetEnd())
                if math.dist(a, sa) < 1e-4 and math.dist(b_, sb) < 1e-4 and t.GetLayer() == n_.GetLayer():
                    mid = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2)
                    if any(math.dist(mid, q) < max(1.0, math.dist(a, b_)) for q in pts): victims.append(t)
                    break
        if not victims:
            open(pcb, "wb").write(keep); board = pcbnew.LoadBoard(pcb)       # could not pin it down: undo everything
            removed = len(stubs); stubs = []
            break
        for t in victims: board.Delete(t)
        removed += len(victims)
    else:
        open(pcb, "wb").write(keep); board = pcbnew.LoadBoard(pcb); removed = len(stubs); stubs = []
    after = summary(survey(pcbnew.LoadBoard(pcb)))
    if verbose:
        print(f"tidy: {len(todo)} off-centre ends, {len(seen)} centring stubs added, {removed} taken out again by DRC")
        for kind in ("pad", "via", "track"):
            print(f"  {kind:5s} ends {after[kind]['ends']:4d}: off-centre {before[kind]['off_centre']:3d} -> {after[kind]['off_centre']:3d} "
                  f"(max {before[kind]['max_off']} -> {after[kind]['max_off']} mm; grazing {before[kind]['graze']} -> {after[kind]['graze']})")
    return len(seen), len(seen) - removed, before, after

def drop_loose(board, net=None):
    """Delete what leads nowhere: vias that connect on one layer only, then tracks with a free
    end, and again, until no such item is left (one net, or all but ground). The board's
    connectivity says what is loose -- the same test as DRC's "dangling". Returns (vias, tracks)."""
    nv = nt = 0
    while True:
        board.BuildConnectivity(); conn = board.GetConnectivity()
        T = [t.Cast() for t in board.GetTracks() if (t.GetNetname() == net if net else t.GetNetname() != "GND")]
        loose = [t for t in T if conn.TestTrackEndpointDangling(t, True)]
        vias = [t for t in loose if t.GetClass() == "PCB_VIA"]
        for t in vias or loose: board.Delete(t)        # a via first: it explains the free end of its stub
        nv += len(vias); nt += 0 if vias else len(loose)
        if not loose: return nv, nt

def prune_dangling(pcb, verbose=True):
    """The via escapes placed before routing (stitch.fanout_taps) are an OFFER. Where the
    router reached the pad on the component side instead, the via is left connected on one
    layer only: take it out. Its stub stays if the router ran on from it (it is then part
    of the trace); a stub or any other track left with a free end is a spur and goes too.
    Returns how many loose ends are left (0, unless taking them out would break something)."""
    unconn0, bad0, _ = drc(pcb)
    loose0 = [b for b in bad0 if b[0] in ("via_dangling", "track_dangling")]
    if not loose0: return 0
    keep = open(pcb, "rb").read(); board = pcbnew.LoadBoard(pcb)
    vias, spurs = drop_loose(board)
    refill(board); pcbnew.SaveBoard(pcb, board)
    unconn, bad, _ = drc(pcb)
    if unconn > unconn0 or [b for b in bad if b not in bad0]:
        open(pcb, "wb").write(keep)
        print(f"loose ends left alone, taking them out would break something: {loose0}")
        return len(loose0)
    if verbose: print(f"unused via escapes removed: {vias} (and {spurs} spur track(s) they left)")
    return sum(1 for b in bad if b[0] in ("via_dangling", "track_dangling"))

def _segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)

def necks(board, limit):
    """Places where a zone fill necks down below `limit` between two bodies of copper:
    [(width, (x, y), layer name, zone)].

    KiCad prunes fill narrower than the zone's minimum width, but two bodies that part
    and meet again behind a pair of via antipads, or along the edge of a pour, can still be
    left joined by a strip a few 0.01 mm wide -- the "connection_width" warning of its DRC,
    which names the zone but not the place. This is the same test as KiCad's
    (drc_test_provider_connection_width.cpp), so that it finds what KiCad reports and no
    more: a vertex where the copper's edge is concave, another vertex closer than the
    limit with copper between the two, and on each side an edge that moves away by more
    than the limit in both x and y before it comes round (a long straight strip is not a
    neck)."""
    out = []
    for z in board.Zones():
        if z.GetIsRuleArea(): continue
        for lid in z.GetLayerSet().Seq():
            ps = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lid)); ps.Unfracture(pcbnew.SHAPE_POLY_SET.PM_FAST); rings = []
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i); rings.append(([_xy(o.CPoint(k)) for k in range(o.PointCount())], False))
                for h in range(ps.HoleCount(i)):
                    hh = ps.Hole(i, h); rings.append(([_xy(hh.CPoint(k)) for k in range(hh.PointCount())], True))
            H = collections.defaultdict(list); sign = []
            for r, (ring, hole) in enumerate(rings):
                A2 = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])); sign.append(1 if A2 > 0 else -1)
                for k, q in enumerate(ring): H[(int(q[0] // limit), int(q[1] // limit))].append((r, k))
            def concave(r, k):                  # is the COPPER's edge concave at this vertex?
                ring, hole = rings[r]; n = len(ring); p0, p1, p2 = ring[k - 1], ring[k], ring[(k + 1) % n]
                c = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])
                if abs(c) < 1e-12: return False
                return ((c > 0) == (sign[r] > 0)) == hole
            def substantial(r, k, r2, k2):
                ring = rings[r][0]; n = len(ring); x0, y0 = ring[k]
                for step in (1, -1):
                    xc = yc = False; j = k
                    for _ in range(n):
                        j = (j + step) % n
                        if r2 == r and j == k2: break
                        if abs(ring[j][0] - x0) > limit: xc = True
                        if abs(ring[j][1] - y0) > limit: yc = True
                        if xc and yc: break
                    if not (xc and yc): return False
                return True
            found = []
            for r, (ring, hole) in enumerate(rings):
                n = len(ring)
                for k, q in enumerate(ring):
                    if not concave(r, k): continue
                    gx, gy = int(q[0] // limit), int(q[1] // limit); best = None
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            for (r2, k2) in H.get((gx + dx, gy + dy), ()):
                                if r2 == r and min(abs(k2 - k), n - abs(k2 - k)) <= 1: continue
                                q2 = rings[r2][0][k2]; d = math.dist(q, q2)
                                if not (1e-6 < d < limit) or (best and d >= best[0]): continue
                                m = ((q[0] + q2[0]) / 2, (q[1] + q2[1]) / 2)
                                if not ps.Contains(pcbnew.VECTOR2I(MM(m[0]), MM(m[1]))): continue
                                if substantial(r, k, r2, k2) and substantial(r2, k2, r, k): best = (d, m)
                    if best: found.append((round(best[0], 4), best[1]))
            found.sort(); kept = []
            code = z.GetNetCode()
            def healed(m):                      # a pad, via or track of the same net lies across it: KiCad sees one piece of copper
                P = pcbnew.VECTOR2I(MM(m[0]), MM(m[1]))
                for tr in board.GetTracks():
                    if tr.GetNetCode() != code or not tr.IsOnLayer(lid): continue
                    if tr.GetClass() == "PCB_VIA":
                        if math.dist(m, _xy(tr.GetPosition())) <= mm(tr.GetWidth()) / 2: return True
                    elif _segd(m, _xy(tr.GetStart()), _xy(tr.GetEnd())) <= mm(tr.GetWidth()) / 2: return True
                return any(pd.GetNetCode() == code and pd.IsOnLayer(lid) and pd.HitTest(P) for fp in board.GetFootprints() for pd in fp.Pads())
            for d, m in found:
                if all(math.dist(m, m2) > 0.5 for _, m2 in kept) and not healed(m): kept.append((d, m))
            out += [(d, m, board.GetLayerName(lid), z) for d, m in kept]
    return sorted(out, key=lambda n: n[:3])

def _box_gap(it, q):
    """Distance (mm) from a point to an item's bounding box."""
    b = it.GetBoundingBox()
    return math.hypot(max(mm(b.GetLeft()) - q[0], 0, q[0] - mm(b.GetRight())), max(mm(b.GetTop()) - q[1], 0, q[1] - mm(b.GetBottom())))

def _neck_fixes(board, W):
    """How to get rid of the narrow connections KiCad reports: [(text, item to add), ...].
      - between a pad or via (or a track's end) and a track of its own net that only brushes
        past it: a short segment from the centre to the track makes the brush a joint;
      - in a zone fill: a 0.6 mm no-pour dot joins the two openings beside the strip. KiCad
        names such a place by whatever lies near it -- the zone alone, or the zone and a
        FOREIGN pad whose opening it touches, or two foreign pads -- so the place itself is
        looked up in the fill (necks()), on the layer the report names."""
    import finish_routes as fr
    out = []; zone_side = []
    for v in W:
        its = [fr.item(board, i["uuid"]) for i in v["items"]]
        trk = next((i for i in its if i.GetClass() == "PCB_TRACK"), None); oth = next((i for i in its if i is not trk and i.GetClass() != "ZONE"), None)
        if trk is None or oth is None or trk.GetNetCode() != oth.GetNetCode(): zone_side.append((v, its)); continue
        a, e = _xy(trk.GetStart()), _xy(trk.GetEnd()); L2 = max(math.dist(a, e) ** 2, 1e-12)
        def foot(c):
            u = max(0, min(1, ((c[0] - a[0]) * (e[0] - a[0]) + (c[1] - a[1]) * (e[1] - a[1])) / L2)); return (a[0] + u * (e[0] - a[0]), a[1] + u * (e[1] - a[1]))
        c = min([_xy(oth.GetStart()), _xy(oth.GetEnd())] if oth.GetClass() == "PCB_TRACK" else [_xy(oth.GetPosition())], key=lambda q: math.dist(q, foot(q)))
        f = foot(c)
        if not 0.01 < math.dist(c, f) < 3.0: continue
        s = pcbnew.PCB_TRACK(board); s.SetStart(pcbnew.VECTOR2I(MM(c[0]), MM(c[1]))); s.SetEnd(pcbnew.VECTOR2I(MM(f[0]), MM(f[1])))
        s.SetWidth(trk.GetWidth()); s.SetLayer(trk.GetLayer()); s.SetNetCode(trk.GetNetCode())
        out.append((f"narrow joint made solid: {trk.GetNetname()} on {board.GetLayerName(trk.GetLayer())} at ({c[0]:.2f}, {c[1]:.2f}), {math.dist(c, f):.2f} mm segment", s))
    if zone_side:
        N = necks(board, board.GetDesignSettings().m_MinConn / 1e6 or 0.2); use = []
        for v, its in zone_side:
            on = [n for n in N if n[2] in v["description"]] or N
            near = [n for n in on if any(i.GetClass() != "ZONE" and _box_gap(i, n[1]) < 1.5 for i in its)]
            use += [n for n in near or on if n not in use]
        k0 = max([int(z.GetZoneName()[5:]) for z in board.Zones() if z.GetZoneName().startswith("neck_")], default=0)
        for k, (w, (x, y), layer, zone) in enumerate(use):
            z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName(f"neck_{k0 + k + 1}")
            z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            ls = pcbnew.LSET(); ls.addLayer(board.GetLayerID(layer)); z.SetLayerSet(ls)
            sps = z.Outline(); sps.NewOutline()
            for i in range(16):
                a = 2 * math.pi * i / 16
                sps.Append(MM(x + 0.3 * math.cos(a)), MM(y + 0.3 * math.sin(a)))
            out.append((f"plane neck closed: {w:.3f} mm of {zone.GetNetname()} on {layer} at ({x:.2f}, {y:.2f})", z))
    return out

def close_necks(pcb, verbose=True):
    """Copper necks narrower than the board's minimum connection width: an acid trap in
    the making and a strip that may or may not survive etching. KiCad's DRC finds them and
    vetoes anything that would cut a net; what does not help as a whole is tried piece by
    piece. Returns how many are left."""
    unconn0, bad0, W = drc(pcb)
    for _ in range(12):
        if not W: return 0
        keep = open(pcb, "rb").read(); n = len(_neck_fixes(pcbnew.LoadBoard(pcb), W)); better = False
        for pick in [None] + (list(range(n)) if n > 1 else []) if n else []:      # all of them together, else one at a time
            board = pcbnew.LoadBoard(pcb); fixes = _neck_fixes(board, W)
            for k, (_, it) in enumerate(fixes):
                if pick in (None, k): board.Add(it)
            refill(board); pcbnew.SaveBoard(pcb, board)
            unconn, bad, W2 = drc(pcb)
            better = unconn <= unconn0 and not [b for b in bad if b not in bad0] and len(W2) < len(W)
            if better:
                if verbose:
                    for k, (line, _) in enumerate(fixes):
                        if pick in (None, k): print(line)
                W = W2; break
            open(pcb, "wb").write(keep)
        if not better: break
    print(f"close_necks: {len(W)} narrow connection(s) left: " + "; ".join(" / ".join(f"({i['pos']['x']:.2f}, {i['pos']['y']:.2f})" for i in v["items"]) + " " + v["description"][-10:] for v in W))
    return len(W)

def find_rings(board):
    """Closed loops of copper with a hole of at least loop_audit.RING_MIN mm2, as the gate counts
    them: [(net, graph, polygon, edges, nodes, area), ...]."""
    import loop_audit
    out = []
    for net in sorted({p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetname() and p.GetNetname() != "GND"}):
        g = loop_audit.NetGraph(board, net)
        for poly, es, cyc in g.rings():
            if g.hole(poly, es) >= loop_audit.RING_MIN: out.append((net, g, poly, es, cyc, round(abs(loop_audit.poly_area(poly)), 1)))
    return out

def break_rings(pcb, verbose=True):
    """Open every closed loop in the routed copper: take out the higher-resistance branch of
    the ring (whole tracks, the stretch of a track between two junctions, and vias that only
    served it) and everything that then leads nowhere. A ring is a redundant connection -- and
    a shorted turn for any stray field. If the board is not whole and clean without the
    branch, it goes back and the next one is tried. Returns how many rings are left.

    The clean-up of what is left over matters: a branch ends in vias and joints with crumbs of
    track inside them (centring stubs, a router's 0.1 mm segments) that belong to no branch of
    the graph. Left behind they dangle, DRC objects, and the ring used to stay closed (errata #61)."""
    import loop_audit, ground_audit as ga
    skip = set()
    for _ in range(30):
        board = pcbnew.LoadBoard(pcb)
        job = next((r for r in find_rings(board) if (r[0], r[5]) not in skip), None)
        if job is None: break
        net, g, poly, es, cyc, area = job
        deg = {k: len({v for v, _ in g.uadj[k]}) for k in cyc}
        branchy = [i for i, k in enumerate(cyc) if deg[k] >= 3 or g.nodes[k][0] == "pad"] or [0]
        chains = []                                    # the ring between consecutive branch points
        for a, b_ in zip(branchy, branchy[1:] + [branchy[0] + len(cyc)]):
            idx = [i % len(cyc) for i in range(a, b_ + 1)]
            ce = [n for p, q in zip(idx, idx[1:]) for n in [next((n for v, n in g.uadj[cyc[p]] if v == cyc[q]), None)] if n is not None]
            cut = [n for n in ce if g.piece[n] is not None]      # (None: the joint of an end that sits off-centre on another track -- it goes with its track)
            if not cut or any(g.tracks[g.piece[n][0]].IsLocked() for n in cut): continue
            ohm = sum(ga.RHO * (g.edges[n][2] * 1e-3) / ((g.edges[n][3] * 1e-3) * ga.THICK[g.edges[n][4]] * 1e-6) for n in ce)
            chains.append((ohm, cut, [cyc[i] for i in idx[1:-1]]))
        keep = open(pcb, "rb").read(); unconn0, bad0, width0 = drc(pcb); done = False
        for ohm, cut, inner in sorted(chains, key=lambda c: (-c[0], c[1])):
            board = pcbnew.LoadBoard(pcb); g2 = loop_audit.NetGraph(board, net)      # fresh objects, same indices
            cover = collections.defaultdict(list)
            for n in cut: cover[g.piece[n][0]].append(g.piece[n][1:])
            lands = [x for x in [p for fp in board.GetFootprints() for p in fp.Pads()] + [v for v in board.GetTracks() if v.GetClass() == "PCB_VIA"] if x.GetNetname() == net]
            for ti, spans in cover.items():
                t = g2.tracks[ti]; a, e = _xy(t.GetStart()), _xy(t.GetEnd()); L = math.dist(a, e)
                lo, hi = min(s_[0] for s_ in spans), max(s_[1] for s_ in spans)
                pt = lambda d: pcbnew.VECTOR2I(MM(a[0] + (e[0] - a[0]) * d / L), MM(a[1] + (e[1] - a[1]) * d / L))
                # (a branch ends at the rim of a pad or via; the bit of track that would stay inside goes with it)
                within = lambda p, q: any(x.IsOnLayer(t.GetLayer()) and x.HitTest(p, MM(0.01)) and x.HitTest(q, MM(0.01)) for x in lands)
                if within(t.GetStart(), pt(lo)): lo = 0.0
                if within(pt(hi), t.GetEnd()): hi = L
                if lo <= 1e-6 and hi >= L - 1e-6: board.Delete(t)
                elif lo <= 1e-6: t.SetStart(pt(hi))
                elif hi >= L - 1e-6: t.SetEnd(pt(lo))
                else:
                    n2 = pcbnew.PCB_TRACK(board); n2.SetStart(pt(hi)); n2.SetEnd(t.GetEnd()); n2.SetWidth(t.GetWidth()); n2.SetLayer(t.GetLayer()); n2.SetNetCode(t.GetNetCode())
                    t.SetEnd(pt(lo)); board.Add(n2)
            for k in inner:
                if g.nodes[k][0] == "via":
                    v = next((v for kk, v in g2.vias.items() if math.dist(g2.nodes[kk][1:], g.nodes[k][1:]) < 1e-4), None)
                    if v is not None: board.Delete(v)
            vias, crumbs = drop_loose(board, net)
            refill(board); pcbnew.SaveBoard(pcb, board)
            unconn, bad, width = drc(pcb)
            if unconn <= unconn0 and not [b for b in bad if b not in bad0] and len(width) <= len(width0):
                done = True
                if verbose: print(f"ring opened: {net}, {area:.1f} mm2 -- removed the {ohm * 1e3:.0f} mohm branch ({len(cover)} track(s), and {vias} via(s) and {crumbs} crumb(s) left over)")
                break
            open(pcb, "wb").write(keep)
        if not done: skip.add((net, area))
    if skip: print(f"rings left closed (no branch could be removed cleanly): {sorted(skip)}")
    return len(skip)

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        r = summary(survey(pcbnew.LoadBoard(a.src)))
        for kind in ("pad", "via", "track"):
            print(f"{kind:5s} ends {r[kind]['ends']:4d}: {r[kind]['off_centre']} off-centre, max {r[kind]['max_off']} mm, {r[kind]['graze']} touching by the end cap only; worst {r[kind]['worst'][:3]}")
        print("free ends:", r["free_ends"])
        return
    seed_ids("tidy_tracks", a.src)
    prune_dangling(a.src); break_rings(a.src); tidy(a.src)
    necks_left = close_necks(a.src)
    # the stubs and dots just added are judged once more, by the same measures as the gate's
    rings = find_rings(pcbnew.LoadBoard(a.src))
    _, bad, _ = drc(a.src)
    print(f"result: {len(rings)} closed ring(s) {[(r[0], r[5]) for r in rings] or ''}, {sum(1 for b in bad if b[0].endswith('_dangling'))} loose end(s), {necks_left} narrow connection(s), "
          f"{sum(1 for b in bad if not b[0].endswith('_dangling'))} DRC error(s)")
    sys.exit(3 if rings or bad or necks_left else 0)

if __name__ == "__main__":
    main()
