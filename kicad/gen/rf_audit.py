#!/usr/bin/env python3
"""Ground and parasitics audit of a routed board: is the copper built the way an RF
board is, and does any stray capacitance to ground reach the audio band?

    python3 kicad/gen/rf_audit.py --board kicad/smd/cambridge_reverb_smd.kicad_pcb [--md report.md]

Measured on the board file:

  stack        which layers carry tracks and which are planes; tracks on a plane layer
  planes       every opening in each plane, by size: a row of pins whose clearance holes
               merge is a SLOT, and return current has to walk round it
  edge         nearest copper to the board outline per layer (JLCPCB: >= 0.2 mm from a
               routed edge, which itself is +/- 0.2 mm; 0.5 mm here)
  pour gaps    top pour to the nearest trace of another net, and to the nearest HiZ trace
  fence        ground vias along the perimeter: count and the largest gap between two
  stitching    ground vias in all, and the point of the board furthest from one
  SMD grounds  a ground via within 3.5 mm of every SMD ground pad

Calculated from it:

  parasitics   capacitance to ground of every net of the circuit -- trace over its plane, pads,
               vias -- and what it does to the sound: the change in level from guitar to
               loudspeaker (up to 20 kHz) and from the tank to the loudspeaker (up to 5 kHz: the springs pass
               nothing above), net by net and all together, in the circuit made of the board's own part
               values (ac_model.py) at the worst control setting. For comparison the corner frequency
               that the capacitance makes with the impedance of its node. The nets of the tremolo
               oscillator (10 Hz) are left out.
  feedback     the inverting inputs of the LM1875 and of the reverb mixer: there a capacitance costs phase
               margin, not treble

Capacitance (JLC04161H-7628: 0.2104 mm prepreg er 4.4 between F.Cu/In1 and In2/B.Cu,
1.065 mm core er 4.6 between In1 and In2; 35 um outer, 15 um inner copper), each compared with a field solution:
  F.Cu trace   microstrip over In1, Hammerstad-Jensen Z0 and eps_eff; C' = sqrt(eps_eff) / (c Z0)
               (within 3 %) x 1.10 for the top pour 0.5 mm (HiZ: 1.0 mm) to each side
  In2 trace    parallel plates with a fringe of one plate distance on each side to B.Cu, parallel plates to In1
               (within 5 % from 0.2 to 1.5 mm)
  SMD pad      parallel plate to In1 x 1.2 fringe
  PTH pad      0.35 pF (outer rings beside the top pour / bottom plane, barrel through
               two plane openings) -- an estimate, stated as one
  via          0.4 pF (same reasoning, smaller)
"""
import re, sys, os, math, json, argparse, collections
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from ac_model import Amp, LM1875, number
from ground_audit import dB
from crosstalk_audit import LFO, LOOSE, MAINS, settings

C0, EPS0 = 299792458.0, 8.854e-12
H_PP, ER_PP = 0.2104e-3, 4.4       # prepreg F.Cu-In1 and In2-B.Cu
H_CORE, ER_CORE = 1.065e-3, 4.6    # core In1-In2
T_OUT = 35e-6
C_PTH, C_VIA = 0.35e-12, 0.4e-12
PX = 0.05                          # raster pitch for the openings of the planes, mm
PATHS = (("guitar to loudspeaker", "GUITAR_IN", (1e3, 2e3, 3e3, 4.2e3, 5e3, 7e3, 1e4, 1.4e4, 2e4)), ("tank to loudspeaker", "TANK_OUT", (1e3, 3e3, 5e3)))
EFFECT_MAX, TOTAL_MAX = 1.5, 2.5   # dB: one net, all of them. At the guitar input 1.5 dB is 37 pF, some 40 cm more of guitar cable
PHASE_MAX = 5.0                    # degrees of the LM1875's phase margin that the copper at its pin 2 may cost
EDGE_MIN, POUR_MIN, POUR_HIZ_MIN, DRC_EPS = 0.50, 0.50, 1.00, 0.005     # mm; DRC_EPS: what KiCad's own DRC lets pass

# A fence via is nominally 2.7 mm from the edge. Where the pads of an edge connector sit on
# that line (the SMD board's input jacks) the nearest free site is further in: up to 4.5 mm
# still counts as the fence (it was 3.5 until 2026-11-12, when two such vias came out at
# 3.5 and 4.1 mm and the audit reported a 34 mm "gap" across a row of ground pins).
FENCE_BAND = 4.5

def mm(v): return pcbnew.ToMM(v)

def microstrip(w, h, er, t):
    """Z0, eps_eff of a microstrip (Hammerstad-Jensen, with the thickness correction)."""
    we = w + (t / math.pi) * (1 + math.log(2 * h / t)) if w / h > 1 / (2 * math.pi) else w + (t / math.pi) * (1 + math.log(4 * math.pi * w / t))
    u = we / h
    ee = (er + 1) / 2 + (er - 1) / 2 / math.sqrt(1 + 12 / u)
    z = 60 / math.sqrt(ee) * math.log(8 / u + u / 4) if u <= 1 else 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z, ee

def c_fcu(w):
    """F/m of an F.Cu trace of width w (m) over the In1 plane."""
    z, ee = microstrip(w, H_PP, ER_PP, T_OUT)
    return math.sqrt(ee) / (C0 * z)

def c_in2(w):
    """F/m of an In2 trace: B.Cu plane 0.21 mm below, In1 plane 1.07 mm above. (The stripline formula that stood here is
    right at 0.2 mm, 44 % high at 0.5 mm and four times too high at 0.85 mm.)"""
    return EPS0 * ER_PP * (w + 2 * H_PP) / H_PP + EPS0 * ER_CORE * w / H_CORE

def plane_names(b):
    return {b.GetLayerName(z.GetLayer()): z for z in b.Zones() if not z.GetIsRuleArea() and z.GetZoneName().startswith("plane_")}

def raster_fill(zone, W, H, x0, y0):
    """Boolean image of a zone's filled copper."""
    img = Image.new("1", (W, H), 0); d = ImageDraw.Draw(img); ps = zone.GetFilledPolysList(zone.GetLayer())
    px = lambda line: [((mm(line.CPoint(k).x) - x0) / PX, (mm(line.CPoint(k).y) - y0) / PX) for k in range(line.PointCount())]
    for i in range(ps.OutlineCount()):
        if ps.Outline(i).PointCount() >= 3: d.polygon(px(ps.Outline(i)), fill=1)
        for k in range(ps.HoleCount(i)): d.polygon(px(ps.Hole(i, k)), fill=0)
    return np.array(img, dtype=bool)

def hiz_nets(path):
    """The nets of class HiZ, from the project file beside the board."""
    try: pro = json.load(open(os.path.splitext(path)[0] + ".kicad_pro"))
    except FileNotFoundError: return set()
    return {p["pattern"] for p in pro["net_settings"]["netclass_patterns"] if p["netclass"] == "HiZ"}

def capacitance(b):
    """{net: what its copper has to ground, F, and what that is made of}"""
    cap = collections.defaultdict(lambda: dict(c=0.0, f=0.0, i=0.0, pads=0, vias=0))
    for t in b.GetTracks():
        q = cap[t.GetNetname()]
        if t.GetClass() == "PCB_VIA": q["c"] += C_VIA; q["vias"] += 1; continue
        w, L, outer = mm(t.GetWidth()) * 1e-3, mm(t.GetLength()) * 1e-3, t.GetLayer() == pcbnew.F_Cu
        q["c"] += (c_fcu(w) * 1.10 if outer else c_in2(w)) * L; q["f" if outer else "i"] += L * 1e3
    for p in (p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname()):
        q = cap[p.GetNetname()]; q["pads"] += 1
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD: q["c"] += EPS0 * ER_PP * mm(p.GetSize().x) * mm(p.GetSize().y) * 1e-6 / H_PP * 1.2
        elif p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: q["c"] += C_PTH
    return cap

def parasitics(b, cap):
    """Rows of the table (lowest corner first), the change by all of it together, and what the two feedback nodes pay.
    A capacitance C on node k changes the transfer Z[out, in] by the factor 1 - jwC Z[out, k] Z[k, in] / (1 + jwC Z[k, k]) / Z[out, in]."""
    amp = Amp(b); n = amp.n; C = np.array([0.0 if m in LFO or m in LOOSE else cap[m]["c"] for m in amp.nets]); none = (0.0, 0.0, "", ""); one, total, ohm = [none] * len(C), none, [none] * len(C)
    for path, src, freqs in PATHS:
        if not {src, "SPK_P"} <= set(n): continue
        o, i = n["SPK_P"], n[src]
        for label, how in settings():
            for f in freqs:
                Z = amp.at(f, **how).Z; y = 2j * math.pi * f * C; H = Z[o, i]
                every = dB(abs(Z[o] @ np.linalg.solve(np.eye(len(C)) + y[:, None] * Z, np.eye(len(C))[i]) / H)); each = 20 * np.log10(np.abs(1 - y * Z[o] * Z[:, i] / (1 + y * np.diag(Z)) / H))
                if abs(every) > abs(total[0]): total = (every, f, path, label)
                for k in np.nonzero(np.abs(each) > np.abs([q[0] for q in one]))[0]: one[k] = (float(each[k]), f, path, label)
                if f == freqs[-1]:
                    for k in range(len(C)):        # the impedance at the top of the band; the tank's own nets belong to the second path
                        if (path == PATHS[1][0]) == (amp.nets[k] in ("TANK_OUT", "RF2", "QRG")) and abs(Z[k, k]) > 1.001 * ohm[k][0]: ohm[k] = (float(abs(Z[k, k])), f, path, label)
    rows = sorted((dict(net=m, corner=1 / (2 * math.pi * ohm[k][0] * C[k]), pF=C[k] * 1e12, fcu=cap[m]["f"], in2=cap[m]["i"], pads=cap[m]["pads"], vias=cap[m]["vias"], ohm=ohm[k][0], dB=round(one[k][0], 2) + 0.0, Hz=one[k][1])
                   for m, k in n.items() if C[k] > 0 and ohm[k][0] > 0 and m not in MAINS), key=lambda r: (r["corner"], r["net"]))
    total = dict(dB=round(total[0], 2) + 0.0, Hz=total[1], path=total[2], setting=total[3])
    val = {r: number(v) for r, (v, _) in amp.parts.items()}; fb = {}
    ends = lambda r: set(amp.parts.get(r, ("", {}))[1].values())
    if val.get("R_fb") and val.get("R_gain") and "PA_INV" in amp.n:       # the pole of R_fb || R_gain with C, at the frequency where the loop gain is 1
        rp = 1 / (1 / val["R_fb"] + 1 / val["R_gain"]); c = cap["PA_INV"]["c"]; f1 = LM1875["gbw"] * val["R_gain"] / (val["R_fb"] + val["R_gain"])
        fb["PA_INV"] = dict(pF=c * 1e12, ohm=rp, cross_Hz=f1, degrees=math.degrees(math.atan(2 * math.pi * f1 * rp * c)))
    if val.get("R_mixfb") and "SUMJ" in amp.n:                            # C_mixfb makes up for C when C_mixfb * R_mixfb >= C * (everything else that hangs on the node)
        rest = sum(1 / val[r] for r, (_, p) in amp.parts.items() if r.startswith("R_") and "SUMJ" in p.values() and r != "R_mixfb" and val[r])
        there = ends("C_mixfb") == {"SUMJ", "BLEND"} == ends("R_mixfb")
        fb["SUMJ"] = dict(pF=cap["SUMJ"]["c"] * 1e12, ohm=1 / rest, there=there, have_pF=(val.get("C_mixfb") or 0.0) * 1e12, need_pF=cap["SUMJ"]["c"] / rest / val["R_mixfb"] * 1e12)
    return rows, total, fb, amp.unknown

def audit(path, board=None):
    b = board or pcbnew.LoadBoard(path); o = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(o); box = o.BBox()
    x0, y0, bw, bh = mm(box.GetLeft()), mm(box.GetTop()), mm(box.GetWidth()), mm(box.GetHeight()); W, H = int(round(bw / PX)) + 1, int(round(bh / PX)) + 1
    R = {"board": os.path.relpath(path, ROOT), "size": (round(bw, 1), round(bh, 1))}
    cu = [b.GetLayerName(l) for l in b.GetEnabledLayers().CuStack()]; planes = plane_names(b)
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    pads = [(fp.GetReference(), p) for fp in b.GetFootprints() for p in fp.Pads()]
    # ---- stack
    length = collections.Counter()
    for t in tracks: length[b.GetLayerName(t.GetLayer())] += mm(t.GetLength())
    R["stack"] = [(l, "GND plane" if l in planes else "signal", round(length.get(l, 0))) for l in cu]
    R["tracks_on_planes"] = sum(1 for t in tracks if b.GetLayerName(t.GetLayer()) in planes)
    # ---- planes: openings
    pads_xy = [(r, mm(p.GetPosition().x), mm(p.GetPosition().y)) for r, p in pads]
    nearest_ref = lambda x, y: min(pads_xy, key=lambda q: ((q[1] - x) ** 2 + (q[2] - y) ** 2, q[0]))[0]
    R["planes"] = {}; margin = int(1.0 / PX)
    for name, z in planes.items():
        fill = raster_fill(z, W, H, x0, y0)
        void = ~fill; void[:margin, :] = void[-margin:, :] = False; void[:, :margin] = void[:, -margin:] = False
        openings = []
        for sy, sx in ndimage.find_objects(ndimage.label(void)[0]):
            hh, ww = (sy.stop - sy.start) * PX, (sx.stop - sx.start) * PX; near = nearest_ref((sx.start + sx.stop) / 2 * PX + x0, (sy.start + sy.stop) / 2 * PX + y0)
            if not re.fullmatch(r"H\d", near): openings.append((round(max(hh, ww), 2), round(min(hh, ww), 2), near))     # the copper-free land round a mounting hole is deliberate (errata #40)
        openings.sort(key=lambda q: (-q[0], -q[1], q[2]))
        R["planes"][name] = dict(coverage=round(100 * fill.sum() * PX * PX / (bw * bh), 1), pieces=int(ndimage.label(fill)[1]), openings=len(openings), longest=openings[:6], over5=sum(1 for q in openings if q[0] > 5.0))
    # ---- copper to the board edge
    edge = {l: 1e9 for l in cu}
    def near_edge(l, xa, ya, xb, yb, r=0.0): edge[l] = min(edge[l], xa - r - x0, ya - r - y0, x0 + bw - xb - r, y0 + bh - yb - r)
    for t in tracks:
        a, e = t.GetStart(), t.GetEnd(); near_edge(b.GetLayerName(t.GetLayer()), mm(min(a.x, e.x)), mm(min(a.y, e.y)), mm(max(a.x, e.x)), mm(max(a.y, e.y)), mm(t.GetWidth()) / 2)
    for v in vias:
        for l in cu: p = v.GetPosition(); near_edge(l, mm(p.x), mm(p.y), mm(p.x), mm(p.y), mm(v.GetWidth()) / 2)
    for l in cu:
        lid = b.GetLayerID(l)
        for q in [p.GetBoundingBox() for _, p in pads if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and p.IsOnLayer(lid)] + [z.GetFilledPolysList(lid).BBox() for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(lid) and z.GetFilledPolysList(lid).OutlineCount()]:
            near_edge(l, mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()))
    R["edge"] = {l: round(v, 2) for l, v in edge.items()}
    # ---- top pour: distance to the copper of other nets (exact: polygon against centre line)
    hiz = hiz_nets(path); pour = [z.GetFilledPolysList(pcbnew.F_Cu) for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.F_Cu]; pour = [p for p in pour if p.OutlineCount()]
    if pour:
        gaps = [(min(math.sqrt(p.SquaredDistanceToSeg(pcbnew.SEG(t.GetStart(), t.GetEnd()))) for p in pour) - t.GetWidth() / 2, t.GetNetname()) for t in tracks if t.GetLayer() == pcbnew.F_Cu and t.GetNetname() != "GND"]
        near = lambda nets: min(((round(mm(g), 3), n) for g, n in gaps if nets is None or n in nets), default=None)
        R["pour_gap"] = dict(any=near(None), hiz=near(hiz), pieces=sum(p.OutlineCount() for p in pour), coverage=round(100 * sum(p.Area() for p in pour) / 1e12 / (bw * bh), 1))
    # ---- fence and stitching
    gnd_vias = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in vias if v.GetNetname() == "GND"]; per = []
    for x, y in gnd_vias:
        d = min(x - x0, x0 + bw - x, y - y0, y0 + bh - y)
        if d < FENCE_BAND:                           # on the perimeter: its position along the outline, clockwise from the top-left
            per.append((x - x0) if d == y - y0 else (bw + (y - y0)) if d == x0 + bw - x else (2 * bw + bh - (x - x0)) if d == y0 + bh - y else (2 * bw + 2 * bh - (y - y0)))
    per.sort(); gaps = [q - p for p, q in zip(per, per[1:])] + ([per[0] + 2 * (bw + bh) - per[-1]] if per else [])
    R["fence"] = dict(vias=len(per), median=round(float(np.median(gaps)), 1) if gaps else 999.0, largest=round(max(gaps), 1) if gaps else 999.0, over10=sum(1 for g in gaps if g > 10.0))
    pts = np.ones((int(bh / 0.25) + 1, int(bw / 0.25) + 1), bool)
    for x, y in gnd_vias: pts[min(pts.shape[0] - 1, int(round((y - y0) / 0.25))), min(pts.shape[1] - 1, int(round((x - x0) / 0.25)))] = False
    far = ndimage.distance_transform_edt(pts) * 0.25 if gnd_vias else np.full(pts.shape, 1e9)
    iy, ix = np.unravel_index(np.argmax(far), far.shape)
    R["stitch"] = dict(gnd_vias=len(gnd_vias), per_cm2=round(len(gnd_vias) / (bw * bh / 100), 2), furthest=round(float(far.max()), 1), furthest_at=nearest_ref(x0 + ix * 0.25, y0 + iy * 0.25), mean=round(float(far.mean()), 1))
    # ---- SMD ground pads: a ground via within 3.5 mm
    smd = [(r, mm(p.GetPosition().x), mm(p.GetPosition().y)) for r, p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetname() == "GND"]
    R["smd_gnd"] = dict(pads=len(smd), lonely=[r for r, x, y in smd if not any(math.dist((x, y), q) <= 3.5 for q in gnd_vias)])
    # ---- parasitic capacitance
    R["parasitics"], R["stray"], R["feedback"], R["unknown"] = parasitics(b, capacitance(b))
    return R

def ohms(z): return f"{z / 1e3:.3g} k" if z >= 1e3 else f"{z:.0f} ohm"

def report(R, top=25):
    out = []; P = out.append
    P(f"### Ground and parasitics audit — `{os.path.basename(R['board'])}` ({R['size'][0]:g} × {R['size'][1]:g} mm)\n")
    P("| Layer | Role | Track length (mm) |\n|---|---|---:|")
    for l, role, L in R["stack"]: P(f"| `{l}` | {role} | {L if role == 'signal' else '—'} |")
    P(f"\nTracks on a plane layer: **{R['tracks_on_planes']}**.\n")
    P("| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |\n|---|---:|---:|---:|---:|---|")
    for name, d in R["planes"].items():
        P(f"| `{name}` | {d['coverage']} % | {d['pieces']} | {d['openings']} | **{d['over5']}** | " + "; ".join(f"{a:g} × {b_:g} `{r}`" for a, b_, r in d["longest"][:5]) + " |")
    P("\n| Check | Measured | Rule |\n|---|---:|---|")
    P("| Copper to board edge, per layer | " + ", ".join(f"{l} {v:g}" for l, v in R["edge"].items()) + f" mm | ≥ {EDGE_MIN:g} mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |")
    if "pour_gap" in R:
        g = R["pour_gap"]
        P(f"| Top pour to the nearest trace of another net | {g['any'][0]:.2f} mm (`{g['any'][1]}`) | ≥ {POUR_MIN:g} mm (2.4 × the 0.21 mm to the plane) |")
        if g["hiz"]: P(f"| Top pour to the nearest HiZ trace | {g['hiz'][0]:.2f} mm (`{g['hiz'][1]}`) | ≥ {POUR_HIZ_MIN:g} mm |")
        P(f"| Top pour | {g['coverage']} % of the board in {g['pieces']} piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |")
    f = R["fence"]
    P(f"| Perimeter ground fence | {f['vias']} vias, median pitch {f['median']:g} mm, largest gap {f['largest']:g} mm ({f['over10']} gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |")
    s_ = R["stitch"]
    P(f"| Ground vias, whole board | {s_['gnd_vias']} ({s_['per_cm2']:g} per cm²) | — |")
    P(f"| Furthest point from a ground via | {s_['furthest']:g} mm (near `{s_['furthest_at']}`), mean {s_['mean']:g} mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |")
    g = R["smd_gnd"]
    P(f"| SMD ground pads with a ground via within 3.5 mm | {g['pads'] - len(g['lonely'])} of {g['pads']}" + (f" (missing: {', '.join(g['lonely'])})" if g["lonely"] else "") + " | all |")
    rows, st = R["parasitics"], R["stray"]
    P(f"\n**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the {min(top, len(rows))} nets with the lowest corner of {len(rows)}. Impedances and changes in level are calculated from the "
      "board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).\n")
    P("| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows[:top]:
        P(f"| `{r['net']}` | {r['pF']:.1f} | {r['fcu']:.0f} | {r['in2']:.0f} | {r['pads']} | {r['vias']} | {ohms(r['ohm'])} | {r['corner'] / 1e3:.0f} kHz | {r['dB']:.2f} dB at {r['Hz'] / 1e3:g} kHz |")
    if rows: P(f"\nAll nets together: **{st['dB']:.2f} dB** at {st['Hz'] / 1e3:g} kHz, {st['path']}, {st['setting']} (limit {TOTAL_MAX:g} dB; {EFFECT_MAX:g} dB for one net).")
    fb = R["feedback"]
    if fb: P("\n**Inverting inputs** (capacitance costs phase margin there):\n")
    if "PA_INV" in fb: q = fb["PA_INV"]; P(f"- LM1875 pin 2: {q['pF']:.1f} pF of copper against {ohms(q['ohm'])} (R_fb and R_gain) take {q['degrees']:.1f} degrees at {q['cross_Hz'] / 1e3:.0f} kHz, where its loop gain is 1 (limit {PHASE_MAX:g} degrees).")
    if "SUMJ" in fb: q = fb["SUMJ"]; P(f"- Mixer: {q['pF']:.1f} pF of copper against {ohms(q['ohm'])} are made up for by {q['need_pF']:.1f} pF across R_mixfb; C_mixfb has {q['have_pF']:g} pF.")
    if rows: q = max(rows, key=lambda r: abs(r["dB"])); P(f"\nLowest corner: `{rows[0]['net']}` at {rows[0]['corner'] / 1e3:.0f} kHz ({rows[0]['dB']:.2f} dB); largest change by one net: `{q['net']}`, {q['dB']:.2f} dB at {q['Hz'] / 1e3:g} kHz.")
    return "\n".join(out) + "\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", required=True); ap.add_argument("--md", default=None); ap.add_argument("--json", default=None)
    a = ap.parse_args()
    R = audit(a.board); txt = report(R)
    print(txt)
    if a.md: open(a.md, "w").write(txt)
    if a.json: json.dump(R, open(a.json, "w"), indent=1)

if __name__ == "__main__":
    main()
