"""The gate's checks of the finished copper: grounding, ground loops, offsets, RF rules, crosstalk.
The measuring is done by ground_audit.py, loop_audit.py, offset_audit.py, rf_audit.py and
crosstalk_audit.py, from the board file alone; this file holds the limits that are not in them and
writes their reports (kicad/reports/). Called by verify.py:  run(rep, ctx)  (see gate.py).

Every row gives what the board file or the calculation says and the limit it is tested against; nothing here was
measured on a real board. Where a data sheet or a manufacturer gives a limit it is that one. The others come from
what the amplifier can stand (the reason is beside the number) and are kept near what the two boards of December
2026 have, most of them 1.2 to 4 times away, so that a change for the worse shows."""
import json, math, os
from gate import ROOT

# ---- hum and feedback (calculated, at the loudspeaker)
COPPER_HUM = 80.0       # uV from the currents in the ground copper, with R_gnd at the worst value a 0R link can have
TOTAL_HUM = 150.0       # uV, all supply hum at idle with typical ICs: 95 dB under full power
FEEDBACK = -80.0        # dB round the loop loudspeaker current -> ground copper -> input
SPEAKER_LINK = 60.0     # mohm between the loudspeaker's minus and signal ground
# ---- loops
CHARGE_FIELD = 0.05     # uT at 10 cm from the charging loop at idle: a twentieth of what a good transformer makes there
SPEAKER_AREA = 25.0     # cm2: into 5 cm2 of input wiring 10 cm away that is 4 uV per ampere at 5 kHz, and the loudspeaker's own leads make as much
TANK_LOOP = 20.0        # uV for the reference field round the reverb cable's shields
HOLE_AT, HOLES = 5.0, 4 # mm from both board edges
# ---- supplies
RAIL_DROP = 10.0        # mV anywhere on the +17 V rail
PA_SUPPLY = 80.0        # mohm of copper from the reservoir to the LM1875, each way
# ---- planes: longest opening (mm) and how many over 5 mm. The longest are the rows of pins of FS1 and REV1
OPENINGS = {"In1.Cu": (12.0, 6), "B.Cu": (16.0, 16)}
STITCH = (18.0, 5.0)    # mm from any point to the nearest ground via, at most and on average. 18 mm in FR4 are a quarter wave at 2 GHz;
                        # where the largest gap falls is up to the router (12.5 to 15.5 mm on the boards so far)

def files(R, module, name, profile, data=True):
    """The audit's report (and its numbers) go to kicad/reports/."""
    base = os.path.join(ROOT, "kicad", "reports", f"{name}-{profile}")
    if data:
        with open(base + ".json", "w") as f: json.dump(R, f, indent=1)
    with open(base + ".md", "w") as f: f.write(module.report(R).rstrip("\n") + "\n")

def returns(ctx):
    """The resistance network of the ground copper, solved once for check_ground and check_loops."""
    import ground_audit; key = (ctx.pcb, os.stat(ctx.pcb).st_mtime_ns)
    if getattr(ctx, "returns", (None,))[0] != key: ctx.returns = (key, ground_audit.Returns(ctx.pcb))
    return ctx.returns[1]

def worst(rows, key): return max((r[key] for r in rows), default=math.nan)
def least(rows, key): return min((r[key] for r in rows), default=(math.nan, "nothing found"))
def dB(v): return "none" if v < -120 else f"{v:.0f} dB"

def check_ground(rep, ctx):
    """The star ground (errata #32), what is left of the hum, and the LM1875's feedback (errata #35)."""
    import ground_audit
    from ac_model import number
    from ground_audit import volts
    A = lambda ok, text: rep.add("grounding", ok, text); net, val = {}, {}
    for fp in ctx.board.GetFootprints():
        val[fp.GetReference()] = number(fp.GetValue())
        for p in fp.Pads(): net.setdefault(fp.GetReference(), {})[p.GetNumber()] = p.GetNetname()
    ends = lambda r: set(net.get(r, {}).values()); links = {"R_gnd": {"SPK_N", "GND"}, "R_spk_rtn": {"SPK_N", "PGND"}}
    across = sorted(r for r in net if len(ends(r) & {"GND", "PGND", "SPK_N"}) > 1)
    A(across == sorted(links) and all(ends(r) == e for r, e in links.items()), f"signal ground, power ground and the loudspeaker's return are three nets; joined by {', '.join(f'{r} ({chr(32).join(sorted(ends(r)))})' for r in across) or 'nothing'}"
      " (wanted: R_gnd between GND and SPK_N, R_spk_rtn between PGND and SPK_N, no other part)")
    want = ["T1.2", "C_main.2", "IC_PA.3", "C_byp1.2", "C_byp2.2", "C_zobel.2", "D2.2", "C103.2", "C104.2", "R_bleed.2", "JP_BR.2"] + (["TP_PGND.1"] if ctx.profile == "smd" else [])
    wrong = [f"{p} is on {net.get(p.split('.')[0], {}).get(p.split('.')[1])}" for p in want if net.get(p.split(".")[0], {}).get(p.split(".")[1]) != "PGND"]
    A(not wrong, f"{len(want)} heavy returns on power ground: centre tap, reservoir and its bleeder, LM1875 pin 3 with its decoupling, Zobel and clamp" if not wrong else "not on power ground: " + ", ".join(wrong))
    zones = sorted({z.GetNetname() for z in ctx.board.Zones() if not z.GetIsRuleArea()})
    A(zones == ["GND"], f"the planes and the pour are signal ground and nothing else (zones on: {', '.join(zones) or 'none'})")
    tank = net.get("REV1", {}); rtg = val.get("R_tg") or 0.0; on = {r for r in net if "TANK_G" in ends(r)}
    A(tank.get("2") == "TANK_G" and tank.get("4") == "GND" and on == {"REV1", "R_tg"} and ends("R_tg") == {"TANK_G", "GND"} and 4.7 <= rtg <= 47,
      f"reverb tank: the input cable's shield is on {tank.get('2')}, which goes to ground through R_tg, {rtg:g} ohm (4.7 to 47), and nothing else; the output cable's shield is on {tank.get('4')}")
    fb = sorted(r for r in net if ends(r) == {"PA_INV", "PA_OUT"}); gain = 1 + val["R_fb"] / val["R_gain"] if val.get("R_fb") and val.get("R_gain") else 0.0
    A(fb == ["R_fb"] and gain >= 10 and ends("R_lp") == {"PA_LP", "PA_BIAS"} and ends("C_lp") == {"PA_BIAS", "GND"},
      f"LM1875: across its feedback path {' and '.join(fb) or 'nothing'} (only R_fb may be), gain {gain:.3g} at every frequency (stable from 10 up); the treble is cut by R_lp / C_lp at its + input")
    R = ground_audit.audit(ctx.pcb, ret=returns(ctx)); files(R, ground_audit, "ground", ctx.profile)
    A(not R["unknown_parts"], f"the circuit model behind these numbers knows every part of the board" if not R["unknown_parts"] else f"parts the circuit model does not know: {', '.join(R['unknown_parts'])}")
    h = R["hum"]; ok = set(h) == {"std", "hot"} and not any(l.get("missing") for l in R["loops"].values() if l["what"] and "JP_BR" not in l["what"])
    if ok:
        s, q = h["std"], h["hot"]; link = [max(a, b) for a, b in zip(s["link_uV"], q["link_uV"])]; copper = max(s["pulses_uV"], q["pulses_uV"]) + max(link); lo, mid, hi = (f"{r * 1e3:g}" for r in ground_audit.R_GND_RANGE)
        A(copper <= COPPER_HUM, f"hum from currents in the ground copper, at the loudspeaker: charging pulses {volts(max(s['pulses_uV'], q['pulses_uV']))}, ripple through planes and R_gnd {' / '.join(volts(v) for v in link)} "
          f"when that 0R link has {lo} / {mid} / {hi} mohm (limit {COPPER_HUM:g} uV together, C_s1 / C_s2 fitted or not)")
        A(max(s["worst_uV"], q["worst_uV"]) <= TOTAL_HUM, f"all supply hum at idle: {volts(s['worst_uV'])}, with C_s1 / C_s2 {volts(q['worst_uV'])} (limit {TOTAL_HUM:g} uV), {-s['dB_re_full_power']} dB under full power; the largest part is {s['dominant']}. "
          f"With an LM1875 that only just meets its tested supply rejection: {volts(q['limit_chip_uV'])}")
    else:
        for what in ("ground copper", "all supply hum"): A(False, f"{what}: not calculated, a way of the charging or ripple current is missing on the board")
    F = R["feedback"]; ser = [l["series_mohm"] for n, l in R["loops"].items() if n.startswith("speaker") and l.get("series_mohm") is not None]; what = "loudspeaker current fed back through the ground copper"
    if not F or len(ser) != 2: A(False, f"{what}: not calculated, a way of the charging, ripple or loudspeaker current is missing on the board")
    else:
        g = max(x["planes_dB"] for x in F.values())
        A(g <= FEEDBACK and max(ser) <= SPEAKER_LINK, f"{what}: loop gain {dB(g)} (limit {FEEDBACK:g} dB); {max(ser):g} mohm between the loudspeaker's minus and signal ground (limit {SPEAKER_LINK:g})")

def check_loops(rep, ctx):
    """Current loops (errata #30, #40, #41, #43, #49): on the board, through the hardware, through the wiring."""
    import loop_audit as la
    from ground_audit import volts
    R = la.audit(ctx.pcb, ret=returns(ctx)); files(R, la, "loops", ctx.profile); A = lambda ok, text: rep.add("ground loops", ok, text)
    A(not R["rings"], f"no closed loop in the routed copper of the {R['nets_checked']} routed nets, tracks that touch side by side included (counted from {la.RING_MIN:g} mm2 of bare area)" if not R["rings"]
      else "closed copper loops: " + ", ".join(f"{n} {a:g} mm2 at {at}" for n, a, _, at in R["rings"][:6]))
    H = R["holes"]; outer = min((near.get(l, 99.0) for _, near in H.values() for l in ("F.Cu", "B.Cu")), default=0.0); off = [h for h, (at, _) in H.items() if max(abs(x - HOLE_AT) for x in at) > 0.1]
    A(len(H) == HOLES and not off and outer >= la.LAND_MIN, f"{len(H)} mounting holes (there must be {HOLES}), {HOLE_AT:g} mm from two board edges" + (f" (not so: {', '.join(off)})" if off else "")
      + f"; nearest copper on the outer layers {outer:g} mm from their centres (limit {la.LAND_MIN:g}: clear of a 7 mm washer, no chassis bond through the solder mask)")
    M = R["metal"]; n = 2 * len(la.METAL)
    A(len(M) == n and not any(bad for _, bad in M.values()), f"{len(M)} fuse clips (there must be {n}), bare metal flat on the board: copper of another net under them or within {la.METAL_GAP:g} mm, component side: "
      + "; ".join(f"{pad} ({net}) " + (", ".join(f"{o} {v:g} mm2" for o, v in bad) or "none") for pad, (net, bad) in M.items()))
    hv = {k: [h for h in R["heavy"] if h["what"] == k] for k in la.HEAVY_MOHM}; done = {k: v and not any(h.get("missing") for h in v) for k, v in hv.items()}
    for k, what in (("charge", "reservoir charging"), ("speaker", "loudspeaker current")):
        rows, limit = hv[k], la.HEAVY_MOHM[k]
        if not done[k]: A(False, f"{what}: the way through the copper is not complete"); continue
        mohm, cm2 = " and ".join(f"{h['copper_mohm']:g}" for h in rows), worst(rows, "area_cm2"); field = worst(rows, "field_uT_10cm") if k == "charge" else 0.0
        A(worst(rows, "copper_mohm") <= limit and (field <= CHARGE_FIELD if k == "charge" else cm2 <= SPEAKER_AREA), f"{what}, round its whole way: {mohm} mohm of copper in the two half-waves (limit {limit:g}), {cm2:g} cm2 enclosed "
          + (f"= {field:g} uT at 10 cm at idle (limit {CHARGE_FIELD:g})" if k == "charge" else f"(limit {SPEAKER_AREA:g})"))
    rows = [h for v in hv.values() for h in v if not h.get("missing")]; cu, via = least(rows, "narrow"), least(rows, "via")
    A(all(done.values()) and cu[0] >= la.COPPER_MIN and via[0] >= la.BARREL_MIN, f"narrowest copper on those ways: {cu[0]:.3f} mm2 (limit {la.COPPER_MIN:g}), {cu[1]}; thinnest via "
      + (f"{via[0]:.3f} mm2 of plating (limit {la.BARREL_MIN:g}), {via[1]}" if via[0] < 9 else "none on them") + "; both per whole loop current")
    st = R["star"]; most = {src: max(((v, k) for k, v in shared.items() if v is not None), key=lambda q: q[0], default=(math.nan, "")) for src, (_, shared) in st.items()}; cut = sorted({k for _, shared in st.values() for k, v in shared.items() if v is None})
    A(set(st) == set(la.STAR_SRC) and not cut and all(v <= la.STAR_MAX for v, _ in most.values()), "power ground is a star at the reservoir: " + ("; ".join(f"the charging pulses from {src} run over {st[src][0]:g} mohm, " + (f"{v:g} mohm of it also under {k}"
      if v > 0 else "none of it under another power-ground pad") for src, (v, k) in most.items()) or "no way for the charging pulses found") + f" (limit {la.STAR_MAX:g} mohm shared)" + (f"; not connected at all: {', '.join(cut)}" if cut else ""))
    A(all(d["ok"] for d in R["local"]), "LM1875, along the copper from pad to pad: " + "; ".join(f"{d['name']} " + (f"{' + '.join(f'{x:g}' for x in d['legs'])} mm (limit {d['leg_max']:g} each), {d['area_cm2']:g} cm2 ({d['area_max']:g})" if d["legs"] else "NOT CONNECTED") for d in R["local"]))
    A(all(d["ok"] for d in R["supply"]), "supply pins, nearest capacitor along the rail / over the ground plane: " + "; ".join(f"{d['pin']} " + (f"{d['cap']} {d['rail_mm']:g} mm (limit {d['rail_max']:g})" + (f" / {d['gnd_mm']:g} mm ({d['gnd_max']:g})" if d["gnd_mm"] is not None else "")
      if d["cap"] else "NONE") for d in R["supply"]))
    ab, bad = R["as_built"], [m for m in R["mistakes"] if m["short"] in ("bare tab", "metal speaker jack", "centre tap on the chassis")]; good = ab is not None and len(bad) == 3 and not any(m.get("missing") for m in R["mistakes"])
    A(good and ab["hot"]["feedback_dB"] <= FEEDBACK and all(ab["hot"]["hum_uV"] < m["hot"]["hum_uV"] and m["hot"]["feedback_dB"] > -60 for m in bad), "wiring mistakes, simulated with C_s1 / C_s2 fitted; the first three must come out worse than the board as built, or the model is wrong (hum at the loudspeaker / loop gain): "
      + ("; ".join(f"{m['short']} {volts(m['hot']['hum_uV'])} / {dB(m['hot']['feedback_dB'])}" for m in R["mistakes"]) + f"; as built {volts(ab['hot']['hum_uV'])} / {dB(ab['hot']['feedback_dB'])}" if good else "a pad they need is missing"))
    ext = {e["short"]: e for e in R["external"] if not e.get("missing")}; t, j = ext.get("tank shields"), ext.get("jack sleeves")
    A(t is not None and max(t["std"]["ref_uV"], t["hot"]["ref_uV"]) <= TANK_LOOP, f"reverb cable shields joined at the tank: {t['loop_mohm'] / 1e3:g} ohm round the loop, {volts(t['hot']['ref_uV'])} at the loudspeaker for the reference field (limit {TANK_LOOP:g} uV)" if t else "reverb cable shields: the loop was not found")
    A(j is not None and j["loop_mohm"] < 100, f"input-jack sleeves, joined by a metal panel AND wired twice: {volts(j['std']['ref_uV'])}, with C_s1 / C_s2 {volts(j['hot']['ref_uV'])} for the reference field (no limit: it is why docs/03 allows one sleeve wire there)" if j else "input-jack sleeves: the loop was not found")

def check_offsets(rep, ctx):
    """Offsets (errata #37 to #39, #50): millimetres and millivolts."""
    import offset_audit
    R = offset_audit.audit(ctx.profile, ctx.pcb, ctx.board); files(R, offset_audit, "offsets", ctx.profile); A = lambda ok, text: rep.add("offsets", ok, text); te = R["track_ends"]; p, v, t = te["pad"], te["via"], te["track"]
    A(p["off_centre"] == 0 and v["off_centre"] == 0 and p["ends"] > 0, f"all {p['ends']} track ends on pads and {v['ends']} on vias are on the centre" if p["off_centre"] == 0 and v["off_centre"] == 0 else
      f"off centre: {p['off_centre']} track ends on pads (at most {p['max_off']} mm, {p['worst'][:3]}), {v['off_centre']} on vias (at most {v['max_off']} mm)")
    A(t["off_centre"] == 0, f"all {t['ends']} joints between tracks are on the centre line" if t["off_centre"] == 0 else f"{t['off_centre']} joints off the centre line, at most {t['max_off']} mm")
    q = R["placement"]
    if ctx.profile == "smd": A(q["parts"] > 0 and q["max_offset_mm"] <= 0.01 and not q["off_axis"], f"placement file: the origin of all {q['parts']} SMD footprints is the centre of their pads within {q['max_offset_mm']:g} mm (limit 0.01)" + (", each at a multiple of 90 degrees" if not q["off_axis"] else f"; not at a multiple of 90 degrees: {', '.join(q['off_axis'][:8])}"))
    d = R["dc"]; ext = [n for ns in d["plugged"].values() for n in ns]
    A(not d["unexplained"], f"{d['nets']} nets have a DC path on the board" + (f", {len(ext)} of them ({', '.join(ext)}) only through what is plugged in: they belong to the tank's own coils" if ext else "") if not d["unexplained"]
      else f"no DC path on the board: {', '.join(d['unexplained'])}")
    loads = {r["rail"]: r["loads"] for r in R["rails"]}; lost = [l["pad"] for ls in loads.values() for l in ls if l.get("missing")]
    v17 = max(((l["mV"], l["pad"]) for l in loads["+17V"] if not l.get("missing")), default=(math.nan, "-")); pa = [l["mohm"] for r in ("+33V5", "PGND") for l in loads[r] if l["pad"].startswith("IC_PA") and not l.get("missing")]
    A(not lost and v17[0] <= RAIL_DROP and len(pa) == 2 and max(pa) <= PA_SUPPLY, f"voltage lost in the supply traces: +17 V {v17[0]:g} mV at {v17[1]} (limit {RAIL_DROP:g}); reservoir to LM1875 {' and back '.join(f'{x:g}' for x in pa)} mohm (limit {PA_SUPPLY:g})" + (f"; not connected: {', '.join(lost)}" if lost else ""))

def check_rf(rep, ctx):
    """Stack, planes, stitching and stray capacitance (errata #24, #31, #55)."""
    import rf_audit as rf
    pcbnew, b = ctx.pcbnew, ctx.board; R = rf.audit(ctx.pcb, b); files(R, rf, "rf", ctx.profile, data=False); A = lambda ok, text: rep.add("RF rules", ok, text)
    roles = [(l, role) for l, role, _ in R["stack"]]
    A(roles == [("F.Cu", "signal"), ("In1.Cu", "GND plane"), ("In2.Cu", "signal"), ("B.Cu", "GND plane")] and R["tracks_on_planes"] == 0, "stack " + " / ".join(f"{l} {r}" for l, r in roles) + f", {R['tracks_on_planes']} tracks on the planes")
    for name, (longest, count) in OPENINGS.items():
        d = R["planes"].get(name, dict(pieces=0, longest=[], over5=99, coverage=0.0)); q = d["longest"][0] if d["longest"] else (0.0, 0.0, "-")
        A(d["pieces"] == 1 and q[0] <= longest and d["over5"] <= count, f"{name} plane: {d['pieces']} piece (limit 1), {d['coverage']} % copper; longest opening {q[0]:g} mm at {q[2]} (limit {longest:g}), {d['over5']} over 5 mm (limit {count})")
    e = min(R["edge"].values()); A(e >= rf.EDGE_MIN - rf.DRC_EPS, f"copper to the board edge: {', '.join(f'{l} {v:g}' for l, v in R['edge'].items())} mm (limit {rf.EDGE_MIN:g})")
    g = R.get("pour_gap", {}); a, z = g.get("any") or (0.0, "-"), g.get("hiz") or (0.0, "-")
    A(a[0] >= rf.POUR_MIN - rf.DRC_EPS and z[0] >= rf.POUR_HIZ_MIN - rf.DRC_EPS, f"top pour to the nearest trace {a[0]:.2f} mm (limit {rf.POUR_MIN:g}), to the nearest trace of class HiZ {z[0]:.2f} mm (limit {rf.POUR_HIZ_MIN:g})")
    f = R["fence"]; A(f["vias"] >= 60 and f["median"] <= 5.5 and f["largest"] <= 30, f"perimeter fence: {f['vias']} ground vias (at least 60), median pitch {f['median']:g} mm (limit 5.5), largest gap {f['largest']:g} mm (limit 30: the corners and the wiring pads)")
    s = R["stitch"]; A(s["furthest"] <= STITCH[0] and s["mean"] <= STITCH[1], f"stitching: {s['gnd_vias']} ground vias, no point further than {s['furthest']:g} mm from one (limit {STITCH[0]:g}), {s['mean']:g} mm on average (limit {STITCH[1]:g})")
    q = R["smd_gnd"]; A(not q["lonely"] and (q["pads"] > 0 or ctx.profile == "tht"), (f"{q['pads']} SMD ground pads, each with a ground via within 3.5 mm" if q["pads"] else "no SMD ground pads on this board") if not q["lonely"] else f"SMD ground pads without a ground via within 3.5 mm: {', '.join(q['lonely'])}")
    st, rows = R["stray"], R["parasitics"]; one = max(rows, key=lambda r: abs(r["dB"])) if rows else dict(net="-", dB=math.nan, Hz=0)
    A(abs(st["dB"]) <= rf.TOTAL_MAX and abs(one["dB"]) <= rf.EFFECT_MAX, f"capacitance of all traces, pads and vias to ground: {st['dB']:.1f} dB at {st['Hz'] / 1e3:g} kHz from {st['path'] or '-'} at the worst control setting (limit {rf.TOTAL_MAX:g}); the largest part is {one['net']}, "
      f"{one['dB']:.1f} dB at {one['Hz'] / 1e3:g} kHz (limit {rf.EFFECT_MAX:g} for one net)")
    fb = R["feedback"]; pa, m = fb.get("PA_INV"), fb.get("SUMJ")
    A(pa is not None and pa["degrees"] <= rf.PHASE_MAX, f"LM1875 pin 2: {pa['pF']:.1f} pF of copper cost {pa['degrees']:.1f} degrees of phase margin (limit {rf.PHASE_MAX:g})" if pa else "LM1875 pin 2: no feedback divider found")
    A(m is not None and m["there"] and m["have_pF"] >= 2 * m["need_pF"], f"reverb mixer: {m['pF']:.1f} pF of copper at its summing point need {m['need_pF']:.1f} pF across R_mixfb, C_mixfb " + (f"has {m['have_pF']:g} pF (at least twice that)" if m["there"] else "is not there") if m else "reverb mixer: not found")
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]; blind = sum(1 for v in vias if v.GetViaType() != pcbnew.VIATYPE_THROUGH or v.TopLayer() != pcbnew.F_Cu or v.BottomLayer() != pcbnew.B_Cu)
    A(vias and blind == 0, f"{len(vias)} vias, {blind} of them blind or buried (limit 0: the standard 4-layer process)")
    kept = sum(1 for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and not p.GetRemoveUnconnected())
    A(kept == 0, f"{kept} through-hole pads keep unused copper on the inner layers (limit 0: the openings of the planes follow the holes)")

def check_crosstalk(rep, ctx):
    """Capacitance between traces, and what it does in the circuit."""
    import crosstalk_audit as xt
    from ground_audit import volts
    R = xt.audit(ctx.pcb, ctx.board); files(R, xt, "crosstalk", ctx.profile, data=False); A = lambda ok, text: rep.add("crosstalk", ok, text); w = R["worst"]
    pair = lambda k: "{} - {}".format(*R["largest"][k]) if R["largest"][k] else "none near each other"; nm = lambda r: f"{r['a']} - {r['b']}"
    for k, what in (("std", "as assembled"), ("hot", "with C_s1 / C_s2")):
        r = w[k]; A(r is not None and r[k]["dB"] <= xt.LOOP_MAX, f"{R['pairs']} pairs of nets, {what}: largest loop gain through the capacitance between two traces {r[k]['dB']:.0f} dB, {nm(r)}, {r['pF']:.2f} pF, {xt.hz(r[k]['Hz'])} (limit {xt.LOOP_MAX:g} dB)" if r else f"{what}: no pair of nets found")
    o = R["output"]; A(o is None or o["hot"]["dB"] <= xt.OUT_MAX, "LM1875's output and the loudspeaker beside the preamp: " + (f"loop gain {o['hot']['dB']:.0f} dB, {nm(o)}, {o['pF']:.3f} pF" if o else f"no copper within {xt.REACH:g} mm of each other") + f" (limit {xt.OUT_MAX:g} dB)")
    A(R["tank_there"] and R["tank_dB"] <= xt.TANK_MAX, "reverb: what passes the springs from drive to return is " + (f"{R['tank_dB']:.0f} dB of what they deliver, most of it {pair('tank')}" if R["largest"]["tank"] else "nothing") + f" (limit {xt.TANK_MAX:g} dB)" if R["tank_there"] else "reverb: the tank or its driver was not found")
    A(R["mains_uV"] <= xt.MAINS_MAX, f"transformer secondary and supply ripple into the signal traces: {volts(R['mains_uV'])} at the loudspeaker, most of it {pair('mains')} (limit {volts(xt.MAINS_MAX)})")
    A(R["lfo_uV"] <= xt.LFO_MAX, f"tremolo oscillator into the signal traces: {volts(R['lfo_uV'])} at the loudspeaker, most of it {pair('lfo')} (limit {volts(xt.LFO_MAX)})")
    A(R["inv_pF"] <= xt.INV_MAX, f"LM1875's output beside its pin 2: {R['inv_pF']:.2f} pF (limit {xt.INV_MAX:g})")

def run(rep, ctx):
    for check in (check_ground, check_loops, check_offsets, check_rf, check_crosstalk): check(rep, ctx)
