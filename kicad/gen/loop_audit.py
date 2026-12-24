#!/usr/bin/env python3
"""Ground-loop audit: every way a current can go round instead of there and back.

ground_audit.py prices the return currents that are SUPPOSED to flow. This tool looks for
the loops nobody drew, and measures the ones that were:

  1. Closed loops in the routed copper of a net (a ring is a shorted turn for any stray
     field, and usually a routing accident). Copper that only touches side by side counts.
  2. The big current loops -- reservoir charging, loudspeaker -- traced through the actual
     tracks and parts: enclosed area (the magnetic moment per ampere) and the field of the
     charging loop at 10 cm, copper resistance, and the narrowest copper that carries the
     whole current. With them the star: what the charging pulses share with the rest of
     power ground.
  3. Decoupling, measured along the copper and not through the air: the way from a supply
     pin through its capacitor and back (errata #49).
  4. Copper under the mounting hardware: a screw head on ground copper is a chassis bond
     that nobody planned.
  5. Wiring mistakes, simulated: each adds one off-board connection between two of the
     board's grounds (a bare LM1875 tab on the chassis, a metal speaker jack, ...) and
     ground_audit's network says what the SAME currents then do.
  6. Loops that close OFF the board -- two jack sleeves joined by the panel, the two tank
     shields joined at the tank, a chassis bonded twice: the current a stray field drives
     round such a loop crosses the board between two pads; the network gives the volts at
     the loudspeaker per milliamp, and the wiring rule that keeps the loop open.

    python3 kicad/gen/loop_audit.py --board kicad/smd/cambridge_reverb_smd.kicad_pcb [--md out.md] [--json out.json]

Convergence, both boards of December 2026: from 0.25 to 0.2 mm cells the figures of 5 rise by 3 % on the SMD
board and by up to 7 % on the THT board; the contact of one jack pad to its plane, solved alone at 0.05 mm, comes out
5 to 10 % higher than here. On the 0.5 mm grid used before they were 30 % low and more, and tracks that
merely pass each other ran together.
"""
import sys, os, json, math, argparse
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import ground_audit as ga
from ac_model import number, GROUNDS
from ground_audit import rnd, dB, volts
from track_graph import NetGraph, poly_area, enclosed, on_seg, lerp, THICK, PLATING, STACK

mm = pcbnew.ToMM
LAND_MIN = 3.5            # mm: outer-layer copper stays this far from a mounting-hole CENTRE (7 mm washer)
METAL = {"F1": (6.4, 6.3)}  # mm: live bare metal flat on the board, the base of one clip between its two pins (Keystone 3517): part -> width along the pins, depth
METAL_GAP = 0.3           # mm: copper of another net stays this far from it on the component side; solder mask is not insulation (errata #40, #65)
RING_MIN = 1.0            # mm2 of copper-free area inside a closed loop of traces before it counts as a ring
MU0 = 4e-7 * math.pi
# stray field assumed for the off-board loops: 1 uT at 50 Hz is a toroid at 10-15 cm; an
# EI-core transformer makes 10-50 uT there
B_REF, F_REF, A_REF = 1e-6, 50.0, 100e-4          # T, Hz, m2 (100 cm2)

# ---- the big current loops, as a walk: ("net", net, pad, pad) follows the copper,
# ("part", pad, pad) goes through a component, ("ext", pad, pad) through the off-board wiring
CHARGE = [("net", "VRAW", "BR1.1", "F1.1"), ("part", "F1.1", "F1.2"), ("net", "+33V5", "F1.2", "C_main.1"), ("part", "C_main.1", "C_main.2"), ("net", "PGND", "C_main.2", "T1.2")]
SPEAKER = [("net", "PA_OUT", "IC_PA.4", "C_out.1"), ("part", "C_out.1", "C_out.2"), ("net", "SPK_P", "C_out.2", "LS1.1"), ("ext", "LS1.1", "LS1.2"),
           ("net", "SPK_N", "LS1.2", "R_spk_rtn.1"), ("part", "R_spk_rtn.1", "R_spk_rtn.2")]
HEAVY = [
  ("charge", "reservoir charging, half-cycle 1", [("net", "AC1", "T1.1", "BR1.2"), ("part", "BR1.2", "BR1.1"), *CHARGE, ("ext", "T1.2", "T1.1")]),
  ("charge", "reservoir charging, half-cycle 2", [("net", "AC2", "T1.3", "BR1.3"), ("part", "BR1.3", "BR1.1"), *CHARGE, ("ext", "T1.2", "T1.3")]),
  ("speaker", "loudspeaker, positive half (reservoir -> IC -> speaker -> reservoir)",
   [("net", "+33V5", "C_main.1", "IC_PA.5"), ("part", "IC_PA.5", "IC_PA.4"), *SPEAKER, ("net", "PGND", "R_spk_rtn.2", "C_main.2"), ("part", "C_main.2", "C_main.1")]),
  ("speaker", "loudspeaker, negative half (C_out -> IC -> speaker)", [*SPEAKER, ("net", "PGND", "R_spk_rtn.2", "IC_PA.3"), ("part", "IC_PA.3", "IC_PA.4")]),
]
# Copper resistance allowed in each. Charging: 80 mohm is 5 % of what the transformer has itself and 0.2 W at the
# 1.6 A rms of a clipped output. Loudspeaker: 250 mohm is 3 % of 8 ohm, a quarter of a dB.
HEAVY_MOHM = {"charge": 80.0, "speaker": 250.0}
# Narrowest copper that carries a whole loop current (parallel ways count together): 0.020 mm2 is 1.3 mm of inner or 0.57 mm of
# outer copper, about 20 K warmer than the board at 1.1 A rms (IPC-2221, inner layer) without the help of the planes next to it.
# In a via the plating, 0.030 mm2: one 0.6 mm drill, or two of 0.4 mm side by side -- its thickness is the least certain number on a board.
COPPER_MIN, BARREL_MIN = 0.020, 0.030
SHORT_NECK = 0.3          # mm: a shorter piece is the last step into a pad

# ---- power ground must be a star AT the reservoir: the charging pulses (centre tap -> reservoir minus,
# or the bridge's minus with JP_BR) on copper of their own, everything else on other arms (errata #43)
STAR_SRC, STAR_HUB = ("T1.2", "JP_BR.2"), "C_main.2"
STAR_QUIET = ["IC_PA.3", "R_spk_rtn.2", "C_byp1.2", "C_byp2.2", "C_zobel.2", "D2.2", "R_bleed.2", "TP_PGND.1"]
STAR_MAX = 1.0            # mohm of charging-path copper any of them may share; a star has 0

# ---- decoupling: (what, longest leg mm, area cm2, legs). The data sheet wants the 100 nF and the Zobel "as close as possible to the LM1875 to
# reduce the effects of PCB trace resistance and inductance" (SNAS524A p. 7). Close enough is where the copper adds little to what the case has:
# its leads and bond wires are some 10 nH (estimated); two legs of 10 mm are 2.5 nH, the 114 + 20 mm of an older THT board were 17 nH.
# The Zobel's three legs of 20 mm are 7 nH, 0.3 ohm at the 5.5 MHz where the chip's gain ends, against its 10 ohm.
LOCAL = [("C_byp1", 10.0, 0.5, [("+33V5", "IC_PA.5", "C_byp1.1"), ("PGND", "C_byp1.2", "IC_PA.3")]),
         ("C_byp2", 12.0, 1.0, [("+33V5", "IC_PA.5", "C_byp2.1"), ("PGND", "C_byp2.2", "IC_PA.3")]),
         ("Zobel", 20.0, 1.0, [("PA_OUT", "IC_PA.4", "R_zobel.1"), ("ZOB", "R_zobel.2", "C_zobel.1"), ("PGND", "C_zobel.2", "IC_PA.3")])]
# The small ICs: (supply pin, ground pin or None, longest way along the rail, over the ground plane, smallest and largest capacitor that counts).
# 30 mm of track is 8 nH, 0.15 ohm at the 3 MHz where a TL07x's gain ends: a capacitor in the neighbourhood of each IC will do. The LM317's sheet
# asks for an input capacitor where the filter capacitors are not close by (SLVS044Z, C_i); the one at its output is not critical.
SUPPLY = [("IC1.8", "IC1.4", 30.0, 25.0, 100e-9, 1e-6), ("IC2.8", "IC2.4", 30.0, 25.0, 100e-9, 1e-6), ("IC3.4", "IC3.11", 30.0, 25.0, 100e-9, 1e-6),
          ("U1.3", None, 25.0, None, 100e-9, 100e-6), ("U1.2", None, 35.0, None, 100e-9, 100e-6)]

# ---- wiring mistakes: (short name, name, [(pad, pad, ohm)], what it is). CHS = the board's chassis pad
MISTAKES = [
  ("bare tab", "LM1875 tab bare on the chassis", [("IC_PA.3", "J_IN1.2", 0.010)],
   "the tab is pin 3 = power ground; with the chassis also on signal ground at the jacks it bridges the star"),
  ("metal speaker jack", "metal speaker jack on the chassis", [("LS1.2", "J_IN1.2", 0.010)],
   "the speaker's return terminal reaches signal ground a second way"),
  ("centre tap on the chassis", "transformer centre tap also to the chassis", [("T1.2", "J_IN1.2", 0.010)],
   "the charging pulses get a second way home, through the chassis and the input ground"),
  ("chassis bonded twice", "chassis bonded twice (jacks AND the chassis pad)", [("CHS", "J_IN1.2", 0.005)],
   "part of the pre-filter's ripple current takes the way over the input jack -- and it is a loop for stray fields, see the next table"),
  ("both reverb shields", "both reverb-cable shields soldered (the tank joins them)", [("REV1.2", "REV1.4", 0.040)],
   "not a mistake while R_tg is fitted: its 10 ohm keep the loop open"),
]
# ---- loops that close off the board: (short name, name, pad, pad, ohm of off-board conductor in series with a signal, that signal's
# ground pad, extra links, rule)
JACKS = "non-insulated jacks: ONE sleeve wire to the board (the panel joins the sleeves); insulated jacks: all three"
EXTERNAL = [
  ("jack sleeves", "two input-jack sleeves joined by a metal panel", "J_IN1.2", "J_IN2.2", 0.005, "J_IN1.2", [], JACKS),
  ("IN3 sleeve", "the sleeves of input jacks 1 and 3 joined by the panel", "J_IN1.2", "J_IN3.2", 0.005, "J_IN1.2", [], "as above"),
  ("tank shields", "the two reverb-tank cable shields joined at the tank (4FB2A1C: both connectors grounded)", "REV1.2", "REV1.4", 0.040, "REV1.4", [],
   "R_tg (10 ohm) in the input shield's return: solder both shields, run the two cables together"),
  ("tank shields, no R_tg", "the same with R_tg bridged by a wire", "REV1.2", "REV1.4", 0.040, "REV1.4", [("R_tg.1", "R_tg.2", 0.003)], "leave R_tg alone"),
  ("chassis twice", "chassis bonded at the input jacks and again at the chassis pad", "J_IN1.2", "CHS", 0.005, "J_IN1.2", [],
   "ONE chassis bond: the jacks if they are not insulated, otherwise the chassis pad"),
  ("DIN shell", "footswitch cable shield / DIN shell on the chassis", "FS1.4", "J_IN1.2", 0.0, None, [],
   "pads 4 to 6 of FS1 are the pedal's common; do not tie them to the shell of the socket"),
  ("volume pot case", "volume-pot case soldered to its ground lug (case on the panel)", "POT_VOL.1", "J_IN1.2", 0.0, None, [],
   "do not solder pot lugs to pot cases; the panel already holds the cases at chassis potential"),
  ("reverb pot case", "reverb-pot case soldered to its ground lug", "POT_REV.1", "J_IN1.2", 0.0, None, [], "as above"),
]

def pad_xy(board):
    return {f"{fp.GetReference()}.{p.GetNumber()}": (mm(p.GetPosition().x), mm(p.GetPosition().y)) for fp in board.GetFootprints() for p in fp.Pads()}

def hole_lands(board):
    """{hole: (distance to the two nearest board edges, {layer: nearest copper of any kind to its centre})}, mm. A hole that is not there is not in it."""
    edge = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(edge); bb = edge.BBox(); out = {}; layers = [(l, board.GetLayerID(l)) for l in STACK if board.IsLayerEnabled(board.GetLayerID(l))]
    pads = [(p, mm(p.GetPosition().x), mm(p.GetPosition().y)) for fp in board.GetFootprints() for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    for fp in board.GetFootprints():
        if not (fp.GetReference().startswith("H") and fp.GetReference()[1:].isdigit()): continue
        c = fp.GetPosition(); q = (mm(c.x), mm(c.y)); near = {}
        def copper(on, d):
            for l, i in layers:
                if on(i): near[l] = min(near.get(l, 99.0), d)
        for z in board.Zones():
            if not z.GetIsRuleArea(): copper(z.IsOnLayer, math.sqrt(z.GetFilledPolysList(z.GetLayer()).SquaredDistance(c, False)) / 1e6)
        for t in board.GetTracks():
            a, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)); copper(t.IsOnLayer, max(math.dist(q, lerp(a, e, on_seg(q, a, e))) - mm(t.GetWidth()) / 2, 0.0))
        for p, x, y in pads:
            if math.dist(q, (x, y)) < 20.0: copper(p.IsOnLayer, math.sqrt(p.GetEffectivePolygon().SquaredDistance(c, False)) / 1e6)
        out[fp.GetReference()] = (tuple(round(mm(min(a, b_)), 2) for a, b_ in ((c.x - bb.GetLeft(), bb.GetRight() - c.x), (c.y - bb.GetTop(), bb.GetBottom() - c.y))), {l: round(d, 2) for l, d in sorted(near.items())})
    return dict(sorted(out.items()))

def under_metal(board):
    """{"F1.1": (its net, [(another net, mm2 of its copper on F.Cu under the clip or within METAL_GAP of it), ...])}, one entry per clip."""
    out = {}; F, k = pcbnew.F_Cu, pcbnew
    def stadium(t):
        a, e, r = t.GetStart(), t.GetEnd(), t.GetWidth() / 2; dir_ = math.atan2(e.y - a.y, e.x - a.x); q = k.SHAPE_POLY_SET(); q.NewOutline()
        for c, turn in ((e, dir_ - math.pi / 2), (a, dir_ + math.pi / 2)):
            for i in range(17): q.Append(int(c.x + r * math.cos(turn + math.pi * i / 16)), int(c.y + r * math.sin(turn + math.pi * i / 16)))
        return q
    copper = [(z.GetNetname(), z, lambda z=z: z.GetFilledPolysList(F)) for z in board.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(F)] + [(t.GetNetname(), t, lambda t=t: stadium(t)) for t in board.GetTracks() if t.IsOnLayer(F)] \
      + [(p.GetNetname(), p, p.GetEffectivePolygon) for fp in board.GetFootprints() for p in fp.Pads() if p.IsOnLayer(F) and p.GetAttribute() != k.PAD_ATTRIB_NPTH]
    for ref, (w, d) in METAL.items():
        fp = board.FindFootprintByReference(ref); pins = {}
        for p in fp.Pads() if fp else (): pins.setdefault(p.GetNumber(), []).append(p)
        for num, (a, b) in sorted((n, q) for n, q in pins.items() if len(q) == 2):
            a, b, net = a.GetPosition(), b.GetPosition(), a.GetNetname(); r = math.hypot(b.x - a.x, b.y - a.y); ux, uy = (b.x - a.x) / r, (b.y - a.y) / r
            hw, hd = k.FromMM(w / 2 + METAL_GAP), k.FromMM(d / 2 + METAL_GAP); cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2; base = k.SHAPE_POLY_SET(); base.NewOutline(); area = {}
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)): base.Append(int(cx + s * hw * ux - t * hd * uy), int(cy + s * hw * uy + t * hd * ux))
            for other, item, shape in copper:
                if other == net or not item.GetBoundingBox().Intersects(base.BBox()): continue
                cut = k.SHAPE_POLY_SET(base); cut.BooleanIntersection(shape(), k.SHAPE_POLY_SET.PM_FAST); area[other] = area.get(other, 0.0) + cut.Area() / 1e12
            out[f"{ref}.{num}"] = (net, sorted((n, round(v, 2)) for n, v in area.items() if v > 0.005))
    return out

def heavy_loop(graphs, xy, walk):
    """One big current loop: {area cm2, copper mm, mohm, narrowest copper and thinnest via, each as (mm2 per whole current, what it is)}, or None."""
    poly, length, ohm, narrow, thin = [], 0.0, 0.0, (9.9, ""), (9.9, "none in the way")
    for kind, *step in walk:
        if kind != "net":
            if step[0] not in xy or step[1] not in xy: return None
            poly += [xy[step[0]], xy[step[1]]]; continue
        g = graphs.get(step[0]); p = g and g.path(*step[1:]); f = g and g.flow(step[1], {step[2]: 1.0})
        if not p or not f: return None
        poly += p[0]; length += p[1]; ohm += f["volt"][step[2]]
        for amps, (a, _, L, w, l) in zip(f["edge"], g.edges):
            if amps > 0.05 and L > SHORT_NECK: narrow = min(narrow, (w * THICK[l] * 1e-3 / amps, f"{w:g} mm on {l} in {step[0]} at ({g.nodes[a][1]:.0f}, {g.nodes[a][2]:.0f})"))
        for amps, k, _, _ in f["via"]:
            d = mm(g.vias[k].GetDrill())
            if amps > 0.05: thin = min(thin, (math.pi * d * PLATING * 1e3 / amps, f"{d:g} mm drill in {step[0]} at ({g.nodes[k][1]:.0f}, {g.nodes[k][2]:.0f})" + (f", {100 * amps:.0f} % of the current" if amps < 0.95 else "")))
    return dict(area_cm2=round(abs(poly_area(poly)) / 100, 1), copper_mm=round(length), copper_mohm=rnd(ohm * 1e3), narrow=(round(narrow[0], 4), narrow[1]), via=(round(thin[0], 4), thin[1]))

def star(graphs):
    """What the charging pulses share with the quiet pads of power ground, mohm: {source: (its own run, {pad: shared, None when it is not connected})}.
    The track graph decides: no grid, no merging."""
    out = {}; g = graphs.get("PGND")
    for src in STAR_SRC:
        f = g and g.flow(src, {STAR_HUB: 1.0})
        if f: hub = f["volt"][STAR_HUB]; out[src] = (rnd(hub * 1e3), {k: round((hub - f["volt"][k]) * 1e3, 2) + 0.0 if k in f["volt"] else None for k in STAR_QUIET if k in g.named})
    return out

def decoupling(graphs, xy, parts):
    """Along the copper: ([(name, [mm per leg], cm2, limits, ok)], [(pin, capacitor, rail mm, ground mm, limits, ok)]). A way that does not exist is None and not ok."""
    local, supply = [], []
    for name, leg, area, ways in LOCAL:
        ps = [graphs[n].path(a, b_) if n in graphs else None for n, a, b_ in ways]
        if any(p is None for p in ps): local.append(dict(name=name, legs=None, leg_max=leg, area_max=area, ok=False)); continue
        legs = [round(p[1], 1) for p in ps]; cm2 = round(abs(poly_area([q for p in ps for q in p[0]])) / 100, 2)
        local.append(dict(name=name, legs=legs, area_cm2=cm2, leg_max=leg, area_max=area, ok=max(legs) <= leg and cm2 <= area))
    for pin, gnd, rail_max, gnd_max, lo, hi in SUPPLY:
        ref, num = pin.split("."); rail = parts.get(ref, ("", {}))[1].get(num); best = None
        for c, (value, pins) in parts.items():
            if not c.startswith("C_") or len(pins) != 2 or not lo * 0.99 <= (number(value) or 0) <= hi * 1.01 or not pins["2"] in GROUNDS or pins["1"] != rail: continue
            p = graphs[rail].path(pin, f"{c}.1") if rail in graphs else None
            if p and (best is None or p[1] < best["rail_mm"]): best = dict(pin=pin, cap=c, value=value, rail_mm=round(p[1], 1), gnd_mm=round(math.dist(xy[gnd], xy[f"{c}.2"]), 1) if gnd else None)
        best = best or dict(pin=pin, cap=None)
        supply.append(dict(best, rail_max=rail_max, gnd_max=gnd_max, ok=best["cap"] is not None and best["rail_mm"] <= rail_max and (gnd is None or best["gnd_mm"] <= gnd_max)))
    return local, supply

def audit(path, px=ga.PX, ret=None):
    """ret: a ground_audit.Returns of the same board, when there is one already (it takes most of the time)."""
    ret = ret or ga.Returns(path, px); net = ret.net; b = net.board; xy = pad_xy(b); parts = ret.amp["std"].parts
    R = {"board": os.path.relpath(path, ROOT), "cell_mm": net.px}
    chs = R["chassis_pad"] = "J_CHS.1" if "J_CHS.1" in xy else "TP_GND_PSU.1"
    real = lambda links: [(chs if a == "CHS" else a, chs if b_ == "CHS" else b_, o) for a, b_, o in links]
    # ---- 1. closed copper loops
    nets = sorted({p.GetNetname() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() and p.GetNetname() != "GND"})
    graphs = {n: net.graphs.get(n) or NetGraph(b, n) for n in nets}; rings = []
    for n, g in graphs.items():
        for poly, es, _ in g.rings():
            free = g.hole(poly, es)
            if free >= RING_MIN: rings.append((n, round(enclosed(poly), 1), round(free, 1), tuple(round(sum(q[k] for q in poly) / len(poly)) for k in (0, 1))))
    R["rings"] = sorted(rings, key=lambda r: (-r[1], r[0])); R["nets_checked"] = len(nets)
    # ---- 2. the big current loops, and the star
    idle = ga.rectifier(ga.I_IDLE, ret.c_res); ac = math.sqrt(max(idle["rms"] ** 2 - ga.I_IDLE ** 2, 0.0)); R["idle_ac_A"] = rnd(ac)
    R["heavy"] = []
    for what, name, walk in HEAVY:
        h = heavy_loop(graphs, xy, walk); R["heavy"].append(dict(what=what, name=name, **(h or dict(missing=True))))
        if h and what == "charge": R["heavy"][-1]["field_uT_10cm"] = rnd(MU0 * ac * h["area_cm2"] * 1e-4 / (2 * math.pi * 0.1 ** 3) * 1e6)
    R["star"] = star(graphs)
    # ---- 3. decoupling   4. mounting holes
    R["local"], R["supply"] = decoupling(graphs, xy, parts); R["holes"] = hole_lands(b); R["metal"] = under_metal(b)
    # ---- 5. wiring mistakes: the same on-board currents, one extra connection
    def digest(links=()):
        d = {}
        for k in ("std", "hot"):
            h = ret.hum(k, links)
            if h is None: return None
            d[k] = dict(hum_uV=rnd(h["total"] * 1e6), ground_uV=rnd(max(h["copper"] + h["link"], h["copper_BR"] + h["link"]) * 1e6), feedback_dB=round(dB(ret.feedback(k, links)[0])))
        return d
    R["as_built"] = digest(); R["mistakes"] = []
    for short, name, links, why in MISTAKES:
        links = real(links); have = all(net.node(p) is not None for a, b_, _ in links for p in (a, b_))
        R["mistakes"].append(dict(short=short, name=name, why=why, link="; ".join(f"{a} - {b_}, {o * 1e3:g} mohm" for a, b_, o in links), **(have and digest(links) or dict(missing=True))))
    # ---- 6. loops that close off the board: volts at the speaker per ampere going round
    emf = 2 * math.pi * F_REF * B_REF * A_REF; R["emf_ref_uV"] = rnd(emf * 1e6); R["external"] = []
    for short, name, a, b_, ohm, signal, links, rule in EXTERNAL:
        a, b_ = (chs if p == "CHS" else p for p in (a, b_)); phi = ret.potentials((a, b_), real(links))
        if phi is None: R["external"].append(dict(short=short, name=name, missing=True)); continue
        z = float(phi[net.node(a)] - phi[net.node(b_)]); loop = z + 2 * max(ohm, 0.005)        # the board between the two pads, and two off-board conductors
        e = dict(short=short, name=name, a=a, b=b_, board_mohm=rnd(z * 1e3), loop_mohm=rnd(loop * 1e3), wire_mohm=ohm * 1e3, rule=rule)
        for k in ("std", "hot"):
            h = ret.circuit(k, F_REF)[0]; board = abs(h @ phi[ret.at]); wire = abs(h[ret.pads.index(signal)]) * ohm if signal in ret.pads else 0.0
            e[k] = dict(board_uV_per_mA=rnd(board * 1e3), wire_uV_per_mA=rnd(wire * 1e3), ref_uV=rnd((board + wire) * emf / loop * 1e6))
        R["external"].append(e)
    return R

def level(db): return "none" if db < -120 else f"{db:g} dB"

def report(R):
    o = [f"# Ground-loop audit -- {R['board']}\n"]
    o.append(f"Calculated from the board file, not measured. Tracks as they are, planes on a {R['cell_mm']:g} mm grid, gains from the board's own part values with all controls at maximum; "
             "\"hot\" = with the optional source-bypass capacitors C_s1 / C_s2 fitted.\n")
    o.append("## 1. Closed loops in the routed copper\n")
    o.append(f"{R['nets_checked']} routed nets checked, side-by-side contact included (signal ground is a mesh by design and is not one of them). "
             + ("**None contains a closed loop.**\n" if not R["rings"] else "**Loops:** " + ", ".join(f"`{n}` {a:g} mm2 at {at}, {f:g} mm2 of it bare" for n, a, f, at in R["rings"]) + "\n"))
    o.append("## 2. The big current loops, through the actual tracks\n")
    o.append("| loop | enclosed area | copper in the loop | its resistance (limit) | narrowest copper | thinnest via |")
    o.append("|---|---:|---:|---:|---|---|")
    for h in R["heavy"]:
        if h.get("missing"): o.append(f"| {h['name']} | **not complete** | | | | |"); continue
        o.append(f"| {h['name']} | {h['area_cm2']:g} cm2 | {h['copper_mm']} mm | {h['copper_mohm']:g} mohm ({HEAVY_MOHM[h['what']]:g}) | {h['narrow'][0]:.3f} mm2: {h['narrow'][1]} | " + (f"{h['via'][0]:.3f} mm2: {h['via'][1]}" if h["via"][0] < 9 else "none in the way") + " |")
    o.append(f"\nThe copper sections are per whole loop current; limits {COPPER_MIN:g} mm2 in a track, {BARREL_MIN:g} mm2 of plating in a via.")
    f = [h["field_uT_10cm"] for h in R["heavy"] if "field_uT_10cm" in h]
    if f: o.append(f"At idle ({R['idle_ac_A']:g} A rms of ripple current) the charging loop makes {max(f):g} uT at 10 cm. For scale: the mains transformer's own stray field there is of the order of 1 uT (toroid) to 10-50 uT (EI core).\n")
    o.append("### Power ground as a star at the reservoir\n")
    for src, (run, shared) in R["star"].items():
        o.append(f"Charging current from `{src}` to the reservoir's minus (`{STAR_HUB}`) runs over {run:g} mohm of its own. Copper it shares with the other power-ground pads (limit {STAR_MAX:g} mohm): "
                 + ", ".join(f"`{k}` " + ("**not connected**" if v is None else f"{abs(v):g}") for k, v in shared.items()) + ".\n")
    if not R["star"]: o.append("**Not measured: the centre tap or the reservoir is not connected.**\n")
    o.append("## 3. Decoupling, along the copper\n")
    o.append("Lengths are those of the track between the pads; what runs inside a pad or a via, about 1 mm each time, is not counted.\n")
    o.append("| loop at the LM1875 | copper per leg (limit) | enclosed area (limit) |")
    o.append("|---|---:|---:|")
    for d in R["local"]: o.append(f"| {d['name']} | " + (f"{' + '.join(f'{x:g}' for x in d['legs'])} mm ({d['leg_max']:g}) | {d['area_cm2']:g} cm2 ({d['area_max']:g}) |" if d["legs"] else "**no way** | |"))
    o.append("\n| supply pin | nearest capacitor | along the rail (limit) | ground pin to capacitor, over the plane (limit) |")
    o.append("|---|---|---:|---:|")
    for d in R["supply"]:
        o.append(f"| {d['pin']} | " + (f"{d['cap']} ({d['value']}) | {d['rail_mm']:g} mm ({d['rail_max']:g}) | " + (f"{d['gnd_mm']:g} mm ({d['gnd_max']:g}) |" if d["gnd_mm"] is not None else "-- |") if d["cap"] else "**none** | | |"))
    o.append("\n## 4. Copper under the mounting hardware\n")
    o.append("| hole | from the board edges | nearest copper to its centre |")
    o.append("|---|---:|---|")
    for h, (at, near) in R["holes"].items(): o.append(f"| {h} | {at[0]:g} / {at[1]:g} mm | " + ", ".join(f"{l} {v:.1f} mm" for l, v in near.items()) + " |")
    o.append(f"\nOuter layers need {LAND_MIN} mm (a 7 mm washer); the inner plane cannot be touched.\n")
    o.append(f"The clips of the fuse holder are bare metal and lie flat on the board. Copper of another net on the component side under a clip, or within {METAL_GAP:g} mm of it: "
             + "; ".join(f"`{pad}` ({net}) " + (", ".join(f"**{n} {v:g} mm2**" for n, v in bad) if bad else "none") for pad, (net, bad) in R["metal"].items()) + ".\n")
    o.append("## 5. Wiring mistakes, simulated\n")
    o.append("One off-board connection added to the board as built; same supply ripple, same speaker current.\n")
    o.append("| | hum at the speaker, idle (standard / hot) | speaker current fed back through the grounds (standard / hot) |")
    o.append("|---|---:|---:|")
    row = lambda name, d: o.append(f"| {name} | {volts(d['std']['hum_uV'])} / {volts(d['hot']['hum_uV'])} | {level(d['std']['feedback_dB'])} / {level(d['hot']['feedback_dB'])} |")
    if R["as_built"]: row("**as built**", R["as_built"])
    for m in R["mistakes"]:
        if m.get("missing"): o.append(f"| {m['name']} | not on this board | |")
        else: row(f"{m['name']} ({m['link']})", m)
    o.append("\n0 dB is oscillation. Within about 10 % and 1 dB of what a finer grid gives; the wiring's own resistance is assumed, and the real one decides.\n")
    for m in R["mistakes"]: o.append(f"- *{m['name']}:* {m['why']}.")
    o.append("\n## 6. Loops that close off the board\n")
    o.append(f"A stray field drives a current round any closed ground loop. Reference field: {B_REF * 1e6:g} uT at {F_REF:g} Hz through "
             f"{A_REF * 1e4:g} cm2 of loop = {R['emf_ref_uV']:g} uV (a toroid at 10-15 cm; an EI core is 10-50 times that).\n")
    o.append("| loop, IF it is closed | pads, resistance on the board | whole loop | per mA, through the board's copper (hot) | per mA, in the off-board conductor that carries signal (hot) | at the speaker for the reference field (hot) | keep it open by |")
    o.append("|---|---|---:|---:|---:|---:|---|")
    for e in R["external"]:
        if e.get("missing"): o.append(f"| {e['name']} | n/a | | | | | |"); continue
        s, h = e["std"], e["hot"]
        o.append(f"| {e['name']} | {e['a']} - {e['b']}, {e['board_mohm']:g} mohm | {e['loop_mohm']:g} mohm | {volts(s['board_uV_per_mA'])} ({volts(h['board_uV_per_mA'])}) | "
                 + (f"{volts(s['wire_uV_per_mA'])} ({volts(h['wire_uV_per_mA'])}), {e['wire_mohm']:g} mohm" if e["wire_mohm"] else "--") + f" | **{volts(s['ref_uV'])}** ({volts(h['ref_uV'])}) | {e['rule']} |")
    return "\n".join(o) + "\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", required=True); ap.add_argument("--md"); ap.add_argument("--json"); ap.add_argument("--px", type=float, default=ga.PX)
    a = ap.parse_args()
    R = audit(a.board, a.px); txt = report(R)
    if a.md: open(a.md, "w").write(txt)
    if a.json: json.dump(R, open(a.json, "w"), indent=1)
    print(txt)

if __name__ == "__main__":
    main()
