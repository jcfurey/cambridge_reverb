#!/usr/bin/env python3
"""Crosstalk audit of a routed board: the capacitance between every two nets whose copper runs
near each other, and what it does in the circuit -- above all whether an output beside an input
closes a feedback loop.

    python3 kicad/gen/crosstalk_audit.py [--board kicad/smd/cambridge_reverb_smd.kicad_pcb] [--md out.md]

Capacitance: every trace, pad and via of a net is walked in steps of 0.2 mm; at each step the nearest
copper of the other net on the same layer counts, with the field solution for two strips at that edge
distance (table C12). Both ways round, the larger one, plus 30 % for the laminate's tolerance and the model: a worst case, not
an estimate of the middle. The ground pour between two F.Cu traces is ignored, which is on the safe side too.
Between the two signal layers there is nothing: In1 is a plane.

Effect: the circuit comes from the board's own part values (ac_model.py). A capacitance C between two nodes closes a loop with
the gain 2 pi f C |Z|, Z = the impedance between the two nodes with everything connected; the amplifiers' gain
is in it when one node drives the other. Below 0 dB nothing can oscillate through it, whatever the phase; at -20 dB it changes
no level by more than 1 dB. Every pair is judged at its worst frequency (100 Hz to 500 kHz) and control setting, without and with
C_s1 / C_s2 (they multiply the preamp's gain by 15). The mains, the tremolo oscillator and the signal that passes
the springs of the reverb tank do not come round in a loop: they are followed to the loudspeaker, or to the reverb pot.

Not in it: the wiring off the board and the bodies of the parts.
"""
import sys, os, math, argparse, collections, itertools
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from ac_model import Amp, GROUNDS, TANK
from ground_audit import rnd, dB, volts

mm = pcbnew.ToMM
STEP, REACH, WORST = 0.2, 8.0, 1.3          # mm, mm, factor
H = 0.2104                                  # mm, prepreg between a signal layer and its plane
# pF per metre between two strips on one layer, by the distance of their edges (mm) and their effective width sqrt((w1 + H)(w2 + H)),
# solved for widths of 0.3 / 0.3, 0.5 / 0.5, 1.5 / 0.5 and 1.5 / 1.5 mm. In2 has ground on both sides and decays exponentially, F.Cu as 1 / distance^2.
GAPS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0)
WIDTHS = (0.51, 0.71, 1.10, 1.71)
C12 = {"F.Cu": ((9.85, 5.75, 3.59, 2.38, 1.67, 0.938, 0.607, 0.285, 0.168, 0.080), (10.8, 6.55, 4.27, 2.95, 2.15, 1.30, 0.885, 0.448, 0.276, 0.137),
                (11.7, 7.41, 5.03, 3.64, 2.77, 1.81, 1.31, 0.729, 0.477, 0.254), (13.2, 8.75, 6.25, 4.75, 3.78, 2.65, 2.02, 1.23, 0.847, 0.482)),
       "In2.Cu": ((27.5, 18.3, 12.8, 9.22, 6.78, 3.83, 2.24, 0.627, 0.183, 0.016), (30.0, 20.3, 14.4, 10.5, 7.81, 4.47, 2.63, 0.744, 0.217, 0.019),
                  (31.3, 21.4, 15.3, 11.2, 8.37, 4.82, 2.85, 0.810, 0.237, 0.021), (32.8, 22.6, 16.3, 12.0, 8.99, 5.21, 3.09, 0.883, 0.259, 0.023))}
FREQS = (100.0, 1e3, 2e3, 3e3, 4.2e3, 5.2e3, 7e3, 1e4, 1.5e4, 2e4, 2.6e4, 5e4, 1e5, 2e5, 5e5)      # 4 to 5 kHz: the guitar's pickup resonates; 26 kHz: the tank's coil with C_rf2
LOOSE = ("BR_NEG",)                         # hangs in the air as long as neither the bridge nor its link is fitted
# ---- who is loud, who is sensitive
OUTPUT = ("PA_OUT", "SPK_P", "ZOB")                                                   # 10 V rms
PREAMP = ("GUITAR_IN", "RF1", "Q1G", "Q1S", "Q1D", "Q2G", "Q2S", "Q2D", "PREAMP_OUT", "BUFIN", "BUF", "JA", "JB", "JWB", "JTA", "JTB", "JWT", "JOUT", "MKN", "MK_OUT", "MID", "MIDSW",
          "VOLTOP", "TONE_OUT", "TANK_OUT", "RF2", "QRG", "QRS", "QRD")
DRIVE = ("R_DRVO", "TKDRV", "TANK_IN")                                                # up to 5 V rms
RETURN = ("TANK_OUT", "RF2", "QRG", "QRS", "QRD", "FS_REV", "WET")                    # millivolts
TANK_OHM = 3.25             # V induced in the tank's output coil per A in its input coil: 6.5 mV at the rated 2 mA, the usual order (assumed: no sheet gives it)
TANK_HZ = (1e3, 3e3, 5e3)   # the springs pass nothing above
MAINS = {"AC1": 25.0, "AC2": 25.0, "VRAW": 0.4, "+33V5": 0.4, "+33V5_F": 0.4}         # V rms: the secondary, and the ripple when the amplifier clips
LFO = ("LFO_OUT", "LFO_N", "LFO_P", "WN1", "SPD_A", "SPD_B", "DPT_W", "DPT_B", "QC", "QE", "VLED")
MAINS_HZ, LFO_V, LFO_HZ = 120.0, 1.8, 10.0  # LFO_V: 2.2 to 2.5 V peak at LFO_OUT, simulated (spice/tran_tremolo_lfo.cir, fastest setting); the others swing less
# ---- limits (layout_checks.py). LFO_MAX: a fifth of what the tremolo circuit itself lets through to the loudspeaker (4.3 mV peak to peak, spice/tran_tremolo_thump.cir).
# INV_MAX: at high frequencies the capacitances of the LM1875's pin 2 set its gain, and it is stable from 10 up (data sheet): 0.2 pF to its output
# against the 2 to 3 pF of copper to ground leaves more than that
LOOP_MAX, OUT_MAX, TANK_MAX = -10.0, -20.0, -12.0       # dB
MAINS_MAX, LFO_MAX, INV_MAX = 10.0, 300.0, 0.2          # uV, uV, pF

def c12(layer, gap, width):
    """pF/m for arrays of edge distance and effective width."""
    t = np.log(np.array(C12[layer])); g = np.clip(gap, GAPS[0], GAPS[-1])
    cols = np.array([np.interp(g, GAPS, row) for row in t]); k = np.clip(np.searchsorted(WIDTHS, width) - 1, 0, len(WIDTHS) - 2); w = np.array(WIDTHS)
    u = np.clip((width - w[k]) / (w[k + 1] - w[k]), 0.0, 1.0); i = np.arange(len(g)); c = np.exp(cols[k, i] * (1 - u) + cols[k + 1, i] * u)
    return np.where(gap > GAPS[-1], c * (GAPS[-1] / np.maximum(gap, 1e-9)) ** 2 if layer == "F.Cu" else 0.0, c)

def copper(board):
    """{layer: {net: [(x1, y1, x2, y2, width, length)]}} of the two signal layers: traces, vias and pads as strips."""
    out = {l: collections.defaultdict(list) for l in C12 if board.GetLayerID(l) >= 0}
    for t in board.GetTracks():
        net = t.GetNetname(); w = mm(t.GetWidth())
        if t.GetClass() == "PCB_VIA":
            x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
            for l in out: out[l][net].append((x, y, x, y, w, w))
        elif board.GetLayerName(t.GetLayer()) in out:
            a, e = t.GetStart(), t.GetEnd(); out[board.GetLayerName(t.GetLayer())][net].append((mm(a.x), mm(a.y), mm(e.x), mm(e.y), w, mm(t.GetLength())))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            net = p.GetNetname(); x, y = mm(p.GetPosition().x), mm(p.GetPosition().y); sx, sy = mm(p.GetSize().x), mm(p.GetSize().y)
            if not net: continue
            a = math.radians(-p.GetOrientationDegrees()) + (math.pi / 2 if sy > sx else 0.0); r = abs(sx - sy) / 2; dx, dy = r * math.cos(a), r * math.sin(a)
            if p.IsOnLayer(pcbnew.F_Cu): out["F.Cu"][net].append((x - dx, y - dy, x + dx, y + dy, min(sx, sy), max(sx, sy)))
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and "In2.Cu" in out: d = mm(p.GetDrillSize().x); out["In2.Cu"][net].append((x, y, x, y, d, d))
    return out

def coupling(board):
    """{(net, net): {layer: pF}, worst case} for every two nets with copper within REACH of each other."""
    out = collections.defaultdict(dict)
    for layer, nets in copper(board).items():
        nets = {n: np.array(v) for n, v in sorted(nets.items()) if n and n not in GROUNDS}; walk, box = {}, {}
        for n, e in nets.items():
            k = np.maximum(1, np.ceil(e[:, 5] / STEP).astype(int)); i = np.repeat(np.arange(len(e)), k); u = np.concatenate([(np.arange(m) + 0.5) / m for m in k])
            walk[n] = (e[i, 0] + u * (e[i, 2] - e[i, 0]), e[i, 1] + u * (e[i, 3] - e[i, 1]), e[i, 4], e[i, 5] / k[i])
            box[n] = (min(e[:, 0].min(), e[:, 2].min()), min(e[:, 1].min(), e[:, 3].min()), max(e[:, 0].max(), e[:, 2].max()), max(e[:, 1].max(), e[:, 3].max()))
        def seen_from(a, b):
            """pF of net b's copper as seen along net a"""
            x, y, w, ds = walk[a]; q = box[b]; near = (x > q[0] - REACH - 2) & (x < q[2] + REACH + 2) & (y > q[1] - REACH - 2) & (y < q[3] + REACH + 2)
            if not near.any(): return 0.0
            x, y, w, ds = x[near, None], y[near, None], w[near], ds[near]; e = nets[b].T
            dx, dy = e[2] - e[0], e[3] - e[1]; L2 = np.maximum(dx * dx + dy * dy, 1e-12); u = np.clip(((x - e[0]) * dx + (y - e[1]) * dy) / L2, 0.0, 1.0)
            gap = np.hypot(x - e[0] - u * dx, y - e[1] - u * dy) - e[4] / 2; j = gap.argmin(axis=1); gap = gap[np.arange(len(j)), j] - w / 2; ok = gap < REACH
            return float((c12(layer, gap, np.sqrt((w + H) * (e[4][j] + H))) * ds)[ok].sum() * 1e-3)
        for a, b in itertools.combinations(nets, 2):
            c = max(seen_from(a, b), seen_from(b, a)) * WORST
            if c > 1e-7: out[(a, b)][layer] = c
    return dict(out)

def settings():
    """Control settings that are tried: (label, arguments of Amp.at)."""
    for vol, (bass, treb), mid, pedal in itertools.product((1.0, 0.5), ((1.0, 1.0), (0.0, 1.0), (1.0, 0.0), (0.5, 0.5)), (False, True), ("", "FS_MRB")):
        yield f"volume and reverb {vol:g}, bass {bass:g}, treble {treb:g}" + (", mid cut" if mid else "") + (", MRB" if pedal else ""), \
              dict(POT_VOL=vol, POT_REV=vol, POT_BASS=bass, POT_TREB=treb, mid=mid, pedal=pedal)

def audit(path, board=None):
    b = board or pcbnew.LoadBoard(path); C = {p: q for p, q in coupling(b).items() if not set(p) & set(LOOSE)}; amps = {k: Amp(b, k == "hot") for k in ("std", "hot")}; n = amps["std"].n
    pairs = [p for p in C if p[0] in n and p[1] in n]; c = np.array([sum(C[p].values()) for p in pairs]) * 1e-12
    i, j = np.array([n[p[0]] for p in pairs], int), np.array([n[p[1]] for p in pairs], int); T = {k: np.zeros(len(pairs)) for k in amps}; at = {k: [(0, "")] * len(pairs) for k in amps}
    near = lambda a, group: [(v, q) for v in group for q in [C.get((a, v)) or C.get((v, a))] if q]          # what one net has beside it out of a group
    inj = {"mains": (MAINS, MAINS_HZ), "lfo": ({a: LFO_V for a in LFO}, LFO_HZ)}; listen = [v for v in n if v not in MAINS and v not in LFO]; far = {k: (0.0, None) for k in ("tank", *inj)}
    out = "WET" if "WET" in n else "FS_REV"; tank_there = {"TANK_IN", "TANK_OUT", "R_DRVO", out} <= set(n)
    for k, amp in amps.items():
        for label, how in settings():
            for f in FREQS:
                Z = amp.at(f, **how).Z; t = 2 * math.pi * f * c * np.abs(Z[i, i] + Z[j, j] - Z[i, j] - Z[j, i])
                for m in np.nonzero(t > T[k])[0]: T[k][m] = t[m]; at[k][m] = (f, label)
            parts = []
            for f in TANK_HZ if tank_there else ():     # what the springs deliver at the reverb pot, and what gets there past them; both per volt of the driver
                s = amp.at(f, **how); w = 2j * math.pi * f; coil = lambda pin: TANK[pin][0] + w * TANK[pin][1]
                wet = abs(s.gain("TANK_IN", "R_DRVO") / coil("1") * TANK_OHM / coil("3") * s.z(out, "TANK_OUT"))
                parts.append(("tank", {(a, v): abs(w * sum(q.values()) * 1e-12 * s.gain(a, "R_DRVO") * s.z(out, v)) / wet for a in DRIVE if a in n for v, q in near(a, RETURN) if v in n}))
            for key, (group, f) in inj.items():
                s = amp.at(f, **how); parts.append((key, {(a, v): 2 * math.pi * f * sum(q.values()) * 1e-12 * u * abs(s.z("SPK_P", v)) * 1e6 for a, u in group.items() for v, q in near(a, listen)}))
            for key, d in parts:
                if sum(d.values()) > far[key][0]: far[key] = (sum(d.values()), max(d, key=d.get))
    rows = sorted((dict(a=p[0], b=p[1], pF=round(float(c[m]) * 1e12, 4), layers={l: round(v, 4) for l, v in C[p].items()}, **{k: dict(dB=round(dB(T[k][m]), 1), Hz=at[k][m][0], setting=at[k][m][1]) for k in amps})
                   for m, p in enumerate(pairs) if T["hot"][m] > 1e-4), key=lambda r: (-r["hot"]["dB"], r["a"], r["b"]))
    fed = [r for r in rows if (r["a"] in OUTPUT and r["b"] in PREAMP) or (r["b"] in OUTPUT and r["a"] in PREAMP)]
    worst = {k: max(rows, key=lambda r: r[k]["dB"]) if rows else None for k in amps}
    return dict(board=os.path.relpath(path, ROOT), pairs=len(pairs), rows=rows, worst=worst, output=fed[0] if fed else None, tank_dB=round(dB(far["tank"][0]), 1), tank_there=tank_there, mains_uV=rnd(far["mains"][0]), lfo_uV=rnd(far["lfo"][0]),
                largest={k: v[1] for k, v in far.items()}, inv_pF=round(sum(sum(q.values()) for a in OUTPUT for v, q in near(a, ("PA_INV",))), 3), unknown=amps["std"].unknown)

name = lambda r: f"`{r['a']}` - `{r['b']}`"
hz = lambda f: f"{f / 1e3:g} kHz" if f >= 1e3 else f"{f:g} Hz"

def report(R, top=15):
    o = [f"# Crosstalk audit -- {R['board']}\n"]
    o.append(f"{R['pairs']} pairs of nets have copper within {REACH:g} mm of each other on the same layer. The capacitances are worst cases (field solution + {WORST - 1:.0%}); what each does is "
             "calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.\n")
    o.append(f"## The {min(top, len(R['rows']))} pairs that matter most\n")
    o.append("| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |")
    o.append("|---|---:|---:|---:|---:|---:|---|")
    for r in R["rows"][:top]:
        o.append(f"| {name(r)} | {r['layers'].get('F.Cu', 0.0):.3f} pF | {r['layers'].get('In2.Cu', 0.0):.3f} pF | {r['std']['dB']:.0f} dB | {r['hot']['dB']:.0f} dB | {hz(r['hot']['Hz'])} | {r['hot']['setting']} |")
    pair = lambda k: "`{}` - `{}`".format(*R["largest"][k]) if R["largest"][k] else "none near each other"
    out, row = R["output"], lambda what, which, got, limit: o.append(f"| {what} | {which} | {got} | {limit} |")
    o.append("\n## By purpose\n")
    o.append("| | largest share | result | limit |")
    o.append("|---|---|---:|---:|")
    row("LM1875's output and loudspeaker beside the preamp: loop gain", name(out) if out else "none near each other", f"{out['hot']['dB']:.0f} dB" if out else "-", f"{OUT_MAX:g} dB")
    if R["tank_there"]: row("reverb: what goes past the springs, against what they deliver", pair("tank"), f"{R['tank_dB']:.0f} dB" if R["largest"]["tank"] else "-", f"{TANK_MAX:g} dB")
    row("transformer secondary and supply ripple, at the loudspeaker", pair("mains"), volts(R["mains_uV"]), volts(MAINS_MAX))
    row(f"tremolo oscillator ({LFO_V:g} V rms, {LFO_HZ:g} Hz), at the loudspeaker", pair("lfo"), volts(R["lfo_uV"]), volts(LFO_MAX))
    row("LM1875's pin 2 to its output", "`PA_INV`", f"{R['inv_pF']:.2f} pF", f"{INV_MAX:g} pF")
    o.append("")
    for k, what in (("std", "as assembled"), ("hot", "with C_s1 / C_s2")):
        r = R["worst"][k]; o.append(f"Worst loop {what}: {name(r)}, {r['pF']:.2f} pF, {r[k]['dB']:.0f} dB at {hz(r[k]['Hz'])} (limit {LOOP_MAX:g} dB)." if r else f"Worst loop {what}: none.")
    return "\n".join(o)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", default=os.path.join(HERE, "..", "smd", "cambridge_reverb_smd.kicad_pcb"))
    ap.add_argument("--md", default=None, help="write the report here")
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    md = report(audit(a.board), a.top)
    print(md)
    if a.md: open(a.md, "w").write(md + "\n")
