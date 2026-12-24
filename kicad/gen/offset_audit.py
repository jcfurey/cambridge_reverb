#!/usr/bin/env python3
"""Offset audit: things that are a little off from where they should be -- in millimetres
and in millivolts.

  1. Track ends: does every trace land on the CENTRE of its pad or via, and on the centre
     line of the trace it joins? (tidy_tracks.py fixes them; this measures what is left.)
  2. Placement file: is every assembled part's footprint origin -- the point the
     pick-and-place file reports -- the centre of its pads? And which rotation offset does
     the CPL apply per package?
  3. DC paths: a net that reaches a defined DC level only through capacitors has none of
     its own. It drifts, and the first switch, plug or meter probe that pins it sends the
     difference through the amplifier as a click (errata #38, #39). Read from the finished
     board, part by part. Nets that depend on something plugged in -- the tank, the
     loudspeaker -- are listed apart: the output capacitor used to be one of them (errata #50).
  4. Voltage drops along the supply traces at the DC operating point: what each consumer
     actually gets, and the resistance a signal current sees in each rail.

    python3 kicad/gen/offset_audit.py smd|tht [--md out.md] [--json out.json]
"""
import sys, os, json, math, argparse, collections
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import tidy_tracks
from ac_model import kind, number, parts
from ground_audit import rnd
from track_graph import NetGraph

mm = pcbnew.ToMM
PROF = {"tht": os.path.join(ROOT, "kicad", "cambridge_reverb.kicad_pcb"), "smd": os.path.join(ROOT, "kicad", "smd", "cambridge_reverb_smd.kicad_pcb")}

# ---- 3. DC conduction through each kind of part (ac_model.kind): groups of pins that are joined for DC. Not in the table, and so
# joining nothing: capacitors, open switches and pedals, jacks with nothing plugged in, clamp, zener and ESD diodes (they only leak),
# unfitted options, op-amp inputs, a JFET's gate, a transistor's base, a JFET that works as a switch (Q_mute: open while the amplifier plays).
DC_GROUPS = {
    "R": ["12"], "coil": ["12"], "fuse": ["12"], "ground link": ["12"], "LED": ["12"], "pot": ["123"], "transformer": ["123"], "bridge": ["1234"],
    "JFET": ["12"],                 # channel, drain - source
    "NPN": ["13"],                  # emitter - collector
    "vactrol": ["12", "34"],        # LED; LDR (50 Mohm when dark, but a path)
    "speaker": ["12"], "tank": ["12", "34"],
}
PLUGGED = {"speaker": "the loudspeaker", "tank": "the reverb tank"}       # a path only while it is connected
PLUGGED_OK = {"TANK_IN", "TKDRV", "TANK_OUT"}                             # the tank's own two coils: nothing on the board to pin these to
# pins that SET a DC level: op-amp / regulator / power-amp outputs
DC_DRIVERS = {"opamp": ("1", "7", "8", "14"), "LM317": ("2",), "LM1875": ("4",)}

# ---- 4. DC loads per rail: (rail, source pad, [(consumer pad, mA or (volts, resistors in the way), what)]). Typical data-sheet and simulated currents
V_MAIN, V_FILT, V_REG = 33.1, 30.7, 17.0
RAILS = [
    ("+33V5", "C_main.1", [("IC_PA.5", 640.0, "LM1875 at full sine power (70 mA idle, 2 A peaks)"), ("F2.1", 26.0, "17 V rail with its dividers"),
                           ("R_bleed.1", (V_MAIN, "R_bleed"), "bleeder")]),
    ("+33V5_F", "F2.2", [("R_27V.1", 26.0, "regulator pre-filter")]),
    ("PGND", "C_main.2", [("IC_PA.3", 640.0, "LM1875 return"), ("R_spk_rtn.2", 27.0, "signal-ground return through the star"), ("R_bleed.2", (V_MAIN, "R_bleed"), "bleeder return")]),
    ("VREG_IN", "R_27V.2", [("U1.3", 26.0, "LM317 input"), ("R_bias1.1", (V_FILT, "R_bias1", "R_bias2"), "LM1875 bias divider")]),
    ("+17V", "U1.2", [("IC1.8", 2.8, "reverb driver / mixer TL072"), ("IC2.8", 2.8, "LFO / output buffer TL072"), ("IC3.4", 5.6, "tone TL074"),
                      ("R_c.1", 4.0, "vactrol LED (average with the tremolo on)"), ("R_pre.1", 1.5, "JFET rail"), ("R_reg1.1", (1.25, "R_reg1"), "LM317 divider"),
                      ("R_vbr1.1", (V_REG, "R_vbr1", "R_vbr2"), "VBIAS_R divider"), ("R_vbt1.1", (V_REG, "R_vbt1", "R_vbt2"), "VBIAS_T divider"),
                      ("R_vb31.1", (V_REG, "R_vb31", "R_vb32"), "VBIAS_3 divider"), ("R_b1.1", (V_REG, "R_b1", "R_b2"), "LED driver bias")]),
    ("+17V_PRE", "R_pre.2", [("R_d1.1", 0.5, "Q1"), ("R_d2.1", 0.5, "Q2"), ("R_rec1.1", 0.5, "Q_rec (reverb recovery)")]),
]

def track_ends(board):
    return tidy_tracks.summary(tidy_tracks.survey(board))

def placement_offsets(board):
    """Footprint origin against the centre of its pads, for every assembled SMD part."""
    import fab_jlcpcb
    rows = []; rot = collections.Counter()
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if not (fp.GetAttributes() & pcbnew.FP_SMD) or ref.startswith("FID"): continue
        # bounding box of the pads' copper, not of their centres (SOT-23: three pads, two rows)
        bb = [p.GetBoundingBox() for p in fp.Pads()]
        lo_x, hi_x = min(mm(q.GetLeft()) for q in bb), max(mm(q.GetRight()) for q in bb); lo_y, hi_y = min(mm(q.GetTop()) for q in bb), max(mm(q.GetBottom()) for q in bb)
        off = math.hypot((lo_x + hi_x) / 2 - mm(fp.GetPosition().x), (lo_y + hi_y) / 2 - mm(fp.GetPosition().y))
        pkg = fp.GetFPIDAsString().split(":")[-1]
        rows.append((ref, pkg, round(off, 4), fp.GetOrientationDegrees() % 90))
        rot[(pkg, fab_jlcpcb.rotation_fix(pkg))] += 1
    rows.sort()
    return dict(parts=len(rows), max_offset_mm=max((r[2] for r in rows), default=0.0),
                off_centre=[r for r in rows if r[2] > 0.005], off_axis=[r[0] for r in rows if abs(r[3]) > 0.01 and abs(r[3] - 90) > 0.01],
                rotation_offsets=sorted((pkg, deg, n) for (pkg, deg), n in rot.items()))

def dc_paths(P):
    """Nets with no DC path to ground or to a driven node. P: parts(board)."""
    nets = {n for _, pins in P.values() for n in pins.values()}; driven = {"GND"}; joins = []       # joins: (net, net, kind of the part)
    for ref, (value, pins) in P.items():
        k = kind(ref, value)
        if "(opt)" in value: continue
        driven |= {pins[p] for p in DC_DRIVERS.get(k, ()) if p in pins}
        for grp in DC_GROUPS.get(k, ()):
            ns = [pins[p] for p in grp if p in pins]; joins += [(a, b_, k) for a, b_ in zip(ns, ns[1:])]
    def reach(without=()):
        adj = collections.defaultdict(set)
        for a, b_, k in joins:
            if k not in without: adj[a].add(b_); adj[b_].add(a)
        seen = set(driven); st = list(driven)
        while st:
            for v in adj[st.pop()]:
                if v not in seen: seen.add(v); st.append(v)
        return seen
    full = reach(); plugged = {what: sorted(full - reach((k,))) for k, what in PLUGGED.items()}
    return dict(nets=len(nets), floating=sorted(nets - full), plugged=plugged, unexplained=sorted(nets - full) + sorted({n for ns in plugged.values() for n in ns} - PLUGGED_OK))

def rail_drops(board, P):
    """Each supply net's routed copper as a resistor network at its DC loads."""
    def load(ma):
        if not isinstance(ma, tuple): return ma
        ohms = [number(P[r][0]) for r in ma[1:] if r in P]
        return ma[0] / sum(ohms) * 1e3 if len(ohms) == len(ma) - 1 and all(ohms) else None
    out = []
    for rail, src, loads in RAILS:
        g = NetGraph(board, rail) if board.FindNet(rail) else None; rows = []
        amps = {pad: (load(ma) or 0.0) * 1e-3 for pad, ma, _ in loads if g and g.flow(src, {pad: 1.0})}
        all_on = g.flow(src, amps) if amps else None
        for pad, ma, what in loads:
            r = dict(pad=pad, what=what, mA=rnd(load(ma) or 0.0))
            if pad in amps and amps[pad] > 0: r.update(mohm=rnd(g.flow(src, {pad: 1.0})["volt"][pad] * 1e3), mV=rnd(all_on["volt"][pad] * 1e3))
            else: r["missing"] = True
            rows.append(r)
        out.append(dict(rail=rail, source=src, loads=rows))
    return out

def audit(profile, path=None, board=None):
    path = path or PROF[profile]; b = board or pcbnew.LoadBoard(path); P = parts(b)
    return dict(board=os.path.relpath(path, ROOT), profile=profile, track_ends=track_ends(b), placement=placement_offsets(b), dc=dc_paths(P), rails=rail_drops(b, P))

def report(R):
    o = [f"# Offset audit -- {R['board']}\n", "## 1. Track ends\n"]
    te = R["track_ends"]
    o.append("| lands on | ends | off-centre | largest offset | touching with the end cap only |")
    o.append("|---|---:|---:|---:|---:|")
    for k, label in (("pad", "a pad"), ("via", "a via"), ("track", "another track")):
        t = te[k]; o.append(f"| {label} | {t['ends']} | **{t['off_centre']}** | {t['max_off']:g} mm | {t['graze']} |")
    o.append(f"\nFree ends (land on nothing): {te['free_ends']}.\n")
    p = R["placement"]
    o.append("## 2. Placement file\n")
    o.append(f"{p['parts']} SMD footprints: largest distance between a footprint's origin (what the pick-and-place file reports) and the centre of its pads "
             f"**{p['max_offset_mm']:g} mm**; off-centre: {p['off_centre'] or 'none'}; parts not at a multiple of 90 degrees: {p['off_axis'] or 'none'}.\n")
    if p["rotation_offsets"]:
        o.append("Rotation added to KiCad's angle for JLCPCB's library, per package: " + ", ".join(f"{pkg} {deg:+g} deg ({n})" for pkg, deg, n in p["rotation_offsets"])
                 + ". These are the commonly used offsets, not a guarantee: JLCPCB's placement preview is the check.\n")
    d = R["dc"]
    o.append("## 3. DC paths\n")
    o.append(f"{d['nets']} nets, read from the board. Without a DC path: " + (", ".join(f"**`{n}`**" for n in d["floating"]) if d["floating"] else "none") + ".\n")
    for what, ns in d["plugged"].items():
        o.append(f"Defined only while {what} is connected: " + (", ".join(f"`{n}`" if n in PLUGGED_OK else f"**`{n}`**" for n in ns) or "none") + ".\n")
    o.append("## 4. Voltage drop along the supply traces (DC operating point)\n")
    o.append("| rail | from | to | load | trace resistance | drop with every load on |")
    o.append("|---|---|---|---:|---:|---:|")
    for r in R["rails"]:
        for l in r["loads"]:
            o.append(f"| `{r['rail']}` | {r['source']} | {l['pad']} ({l['what']}) | " + ("**not found** | | |" if l.get("missing") else f"{l['mA']:g} mA | {l['mohm']:g} mohm | {l['mV']:g} mV |"))
    return "\n".join(o) + "\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("profile", choices=("smd", "tht")); ap.add_argument("--board"); ap.add_argument("--md"); ap.add_argument("--json")
    a = ap.parse_args()
    R = audit(a.profile, a.board); txt = report(R)
    if a.md: open(a.md, "w").write(txt)
    if a.json: json.dump(R, open(a.json, "w"), indent=1)
    print(txt)

if __name__ == "__main__":
    main()
