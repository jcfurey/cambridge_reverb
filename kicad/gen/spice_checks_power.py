"""Limits for the simulations of the power side and of the whole amplifier. Called by spice_checks.py:  run(rep, ctx)  (see gate.py).

WHOLE AMP   spice/results/full_amp.txt, which spice/full_amp.py calculates from the schematic. That takes minutes, so the gate does not
            repeat it: it compares the fingerprints in the file with the schematic and with the tool as they are now. After a change of
            either, the file has to be made anew (python3 spice/full_amp.py), and then these limits say whether the amplifier still works.
SPICE       the decks of the power amplifier: gain, stability, hum, noise, output, heat, and the two class-A illustrations.

Where a data sheet or the rating of a part gives a limit, that is the limit and the row says so. The others lie close to the simulated value:
they are there to notice a change, not to judge it. A number that is missing is NaN and fails.
"""
import os, re, sys
from gate import ROOT, result, num
sys.path.insert(0, os.path.join(ROOT, "spice"))

MAINS = (108, 120, 132)                     # V: 120 V and 10 % either way
CAPS = ("C_gain", "C_foot", "C_bref", "C_det", "C_out")     # electrolytics that every switching on and off moves

def rows(rep, group):
    def row(what, unit, *triples):                                                     # (value, lowest, highest) ...
        span = [f"{lo:g} to {hi:g}" for _, lo, hi in triples]; span = span[:1] if len(set(span)) == 1 else span
        rep.add(group, all(lo <= x <= hi for x, lo, hi in triples), f"{what}: {' / '.join(f'{x:g}' for x, _, _ in triples)} {unit} (limits {' / '.join(span)})")
    return row

def each(values, lo, hi): return [(x, lo, hi) for x in values]

def whole_amplifier(rep, ctx, text):
    row = rows(rep, "WHOLE AMP"); a = lambda name: num(text, rf"^{re.escape(name)} = ([-\d.]+)(?: |$)"); at = lambda key: [a(key.format(m)) for m in MAINS]
    # ---- is the file about this circuit?
    said = {k: (re.search(rf"^{re.escape(k)} = (\S+)$", text, re.M) or ["", "missing"])[1] for k in ("netlist." + ctx.profile, "tool", "numbers")}
    try:
        import full_amp; now = {"netlist." + ctx.profile: full_amp.circuit_id(ctx.pins, ctx.vals), "tool": full_amp.tool_id(), "numbers": full_amp.numbers_id(text.splitlines())}
    except ImportError as e: now = {}; rep.add("WHOLE AMP", False, f"spice/full_amp.py cannot be loaded: {e}")
    old = [k for k in now if said[k] != now[k]]
    rep.add("WHOLE AMP", bool(now) and not old, f"spice/results/full_amp.txt was calculated from this schematic ({said['netlist.' + ctx.profile]}) with this tool ({said['tool']}), and no number in it was changed since" if not old
            else "spice/results/full_amp.txt is not of this " + " and ".join({"tool": "full_amp.py or its models", "numbers": "run (numbers changed by hand)"}.get(k, "schematic") for k in old) + f" ({', '.join(f'{said[k]}, now {now[k]}' for k in old)}): run python3 spice/full_amp.py")
    # ---- supply, 108 / 120 / 132 V mains
    V = lambda net, m=120: a(f"dc.{m}V.{net}")
    row("+33V5 at 108 / 120 / 132 V mains", "V", *zip(at("dc.{}V.+33V5"), (28, 31.5, 35), (31.5, 35, 38.5)))
    row("+17V", "V", *each(at("dc.{}V.+17V"), 16.4, 17.7))                              # LM317 1.20 to 1.30 V, resistors 1 % (errata #34)
    row("voltage across the LM317 (it needs 1.6 V, data sheet)", "V", *each([V("VREG_IN", m) - V("+17V", m) for m in MAINS], 3, 40))
    row("... with IC1, IC2, IC3 and IC_PA not fitted, 132 V: +33V5 / VREG_IN (capacitors for 50 V)", "V", *each([a("dc.ics_out_132V.+33V5"), a("dc.ics_out_132V.VREG_IN")], 30, 45))
    row("F2 at idle (MF-R010, holds 60 mA at 60 C)", "mA", *each(at("idle.{}V.F2"), 15, 60)); row("F1 at idle", "A rms", *each(at("idle.{}V.F1_rms"), 0.1, 0.5))
    row("ripple of +33V5 at idle", "V rms", *each(at("idle.{}V.ripple_+33V5_rms"), 0.01, 0.06))
    # ---- voltages at rest
    row("mid-rails VBIAS_3 / VBIAS_R / VBIAS_T", "V", *each([V("VBIAS_3"), V("VBIAS_R"), V("VBIAS_T")], 8.3, 8.7))
    outs = sorted({n for (r, p), n in ctx.pins.items() if re.fullmatch(r"IC\d", r) and ctx.pinname[(r, p)].startswith("OUT")}); v = [V(n) for n in outs]
    rep.add("WHOLE AMP", len(outs) >= 8 and all(8.3 <= x <= 8.8 for x in v), f"outputs of the {len(outs)} op-amps at rest: " + ", ".join(f"{n} {x:g}" for n, x in zip(outs, v)) + " V (limits 8.3 to 8.8)")
    row("drains of the JFETs, Q1D / Q2D / QRD", "V", *each([V("Q1D"), V("Q2D"), V("QRD")], 11, 13))
    row("PA_OUT against half of +33V5 (more on one side is less clean power)", "V", *each([V("PA_OUT", m) - V("+33V5", m) / 2 for m in MAINS], -1, 1))
    row("the mute is open: MUTE_G below PA_BIAS (a J113 needs 3 V at most, data sheet; the loudest signal takes 9 V)", "V", *each([V("PA_BIAS", m) - V("MUTE_G", m) for m in MAINS], 12.5, 20))
    row("the mains detector keeps off the bias: AC_OK, at its lowest, above PA_BREF", "V", *each(at("idle.{}V.AC_OK_above_PA_BREF"), 3, 10))
    dry = ("GUITAR_IN", "TONE_OUT", "TANK_IN", "SPK_P"); row("no DC at " + " / ".join(dry), "V", *each([V(n) for n in dry], -0.02, 0.02))
    row("LM1875 supply current at rest (70 typical, 100 maximum, data sheet)", "mA", *each(at("idle.{}V.LM1875_current"), 50, 100))
    # ---- signal
    row("gain, input jack to loudspeaker / to PREAMP_OUT / PA_IN to loudspeaker", "times", (a("sig.gain_jack_to_loudspeaker"), 155, 190), (a("sig.gain_jack_to_PREAMP_OUT"), 10, 12), (a("sig.gain_PA_IN_to_loudspeaker"), 19, 22))
    nets = {"Q1D": 33.5, "Q2D": 108, "TONE_OUT": 107, "BLEND": 193, "TREM_OUT": 176, "PA_IN": 88, "TANK_IN": 996}
    row("10 mV at the jack, 1 kHz, gives at " + " / ".join(nets), "mV", *[(a("sig." + n), round(0.85 * x, 1), round(1.15 * x, 1)) for n, x in nets.items()])
    row("response against 1 kHz at 40 / 160 / 5000 / 10000 Hz", "dB", *[(a(f"sig.response_{f}Hz"), lo, hi) for f, lo, hi in ((40, -1.5, 0.5), (160, -1, 0.5), (5000, -2.5, -1), (10000, -6.5, -4))])
    row("tremolo: level with DEPTH at 0 / LFO_OUT lowest / highest / rate with SPEED at half", "dB, V, V, Hz", (a("sig.tremolo_on_DEPTH_0"), -2, 0), (a("lfo.LFO_OUT.min"), 5, 7), (a("lfo.LFO_OUT.max"), 10, 12), (a("lfo.frequency_SPEED_half"), 0.9, 1.3))
    row("noise at the loudspeaker, VOLUME full / full with REVERB full / 0", "mV rms", *[(a("noise." + n), 0.05, hi) for n, hi in (("VOLUME_full", 0.8), ("VOLUME_full_REVERB_full", 1.1), ("VOLUME_0", 0.35))])
    row("hum at the loudspeaker at idle, from the ripple of +33V5, typical LM1875", "mV rms", (a("hum.idle"), 0.001, 0.1))
    # ---- the MRB button (errata #67)
    both = ("smd", "tht"); row("MRB button pressed against open, SMD / THT board: louder by", "dB", *each([a(f"mrb.{b}.boost") for b in both], 12.5, 14.5)); row("... at", "Hz", *each([a(f"mrb.{b}.boost_at") for b in both], 580, 640))
    row("... at the frequency where it does least, 20 Hz to 20 kHz (nothing gets quieter)", "dB", *each([a(f"mrb.{b}.lowest") for b in both], -0.1, 0.5)); row("... hiss with VOLUME full", "mV rms", (a("noise.VOLUME_full_MRB"), 0.05, 1))
    row("... click at the loudspeaker when it is pressed / let go, J113 typical / of 0.5 V / of 3 V", "mV", *each([a(f"mrb.click.{j}.{w}") for j in ("typ", "low", "high") for w in ("press", "release")], -10, 10))
    row("... pressed: gate of Q_mrb below its channel (a J113 needs 3 V at most, data sheet)", "V", (a("mrb.pressed.PA_IN") - a("mrb.pressed.MRB_G"), 5, 9)); row("... open: the same", "V", *each([V("PA_IN", m) - V("MRB_G", m) for m in MAINS], -0.1, 0.1))
    # ---- op-amp input range (errata #46). TL07x: from 4 V above its V- pin to 4 V below its V+ pin is guaranteed (17 V: 4 to 13 V)
    row("op-amp inputs with 1 V peak of guitar, every pot full: lowest / highest (guaranteed range of a TL07x)", "V", *each([a("range.lowest"), a("range.highest")], 4, 13))
    # ---- power
    row("output into 8 ohm at 1 % distortion, sustained", "W", *zip(at("power.{}V.sustained"), (6.3, 8.3, 10.3), (9, 11, 13.5)))
    row("... in the first 20 ms of a note", "W", *zip(at("power.{}V.first_20ms"), (7.5, 9.5, 12), (10.5, 12.5, 15.5)))
    row("F1 with the amplifier overdriven into a loudspeaker (T1.6A carries 2.4 A for an hour)", "A rms", *each(at("power.{}V.F1_rms_overdriven_loudspeaker"), 0.8, 1.7))
    row("heat in the LM1875 at the worst sine level, with a loudspeaker (the heatsink is chosen for 10 W)", "W", *each(at("power.{}V.LM1875_dissipation_worst_loudspeaker"), 3, 10.5))
    row("into 4 ohm, the original loudspeaker: output at 1 % distortion, sustained", "W", *zip(at("power4.{}V.sustained"), (9, 11.5, 14.5), (12, 15.5, 19)))
    row("... overdriven: F1 (T1.6A carries 2.4 A for an hour)", "A rms", *each(at("power4.{}V.F1_rms_overdriven_loudspeaker"), 1.4, 2.4))
    row("... overdriven: highest current of the LM1875 (it limits itself at 4 A, 3 A at least, data sheet)", "A", *each(at("power4.{}V.LM1875_peak_current"), 2, 4))
    row("... heat in the LM1875 at the worst sine level", "W", *each(at("power4.{}V.LM1875_dissipation_worst_loudspeaker"), 5, 17))
    row("a very loud note, 4 ohm, 108 / 120 V: its power against no mute at all (the mute has to stay out of the way)", "times", *each([a(f"power4.{m}V.loud_note") / a(f"power4.{m}V.loud_note_without_mute") for m in (108, 120)], 0.98, 1.02))
    row("... with the mute that lets go last, a J113 of 3 V and Q_unmute at 0 C (a zener diode in the place of Q_unmute took 40 %)", "times", *each([a(f"power4.{m}V.loud_note_mute_late") / a(f"power4.{m}V.loud_note_without_mute") for m in (108, 120)], 0.8, 1.02))
    row("... and a quiet note right behind it has its level after, both cases", "ms", *each([a(f"power4.{m}V.quiet_note_back_after{w}") for m in (108, 120) for w in ("", "_mute_late")], 0, 30))
    # ---- loudspeaker when switching (errata #50, #66). 1 V for a moment is a soft thump, a loud note has 9 V
    row("highest voltage at the loudspeaker: when the mains comes on from cold / after a cut of 0.05 to 30 s / the same with a loud note until the cut / when the mains goes", "V", *each([a("switch.typical." + n) for n in ("cold", "cut", "note", "off")], 0, 2.5))
    row("... the worst of all variants of parts, mains and loudspeaker", "V", *each([a("switch.worst." + n) for n in ("cold", "cut", "note", "off")], 0, 4))
    row("... after 3 s without mains if something were missing: the mute / the mains detector / the foot of the feedback on its reference / all three (why they are there)", "V",
        *[(abs(a(f"switch.without_{n}.cut3s.peak")), lo, 40) for n, lo in (("mute", 12), ("detector", 2), ("foot", 6), ("all_three", 12))])
    row("... if the mute let go as soon as there is any bias (R_unmute 330k): from cold / after 2.4 s without mains", "V", *[(abs(a(f"switch.without_delay.{n}.peak")), 12, 40) for n in ("cold", "cut2.4s")])
    row("lowest voltage across " + " / ".join(CAPS) + " in all those runs (aluminium electrolytics stand 1 V the wrong way round for a moment)", "V", *each([a("switch.lowest_across." + r) for r in CAPS], -1, 40))
    row("SPK_P 10 s after switching on without a loudspeaker (R_spk_bl)", "V", (a("switch.no_loudspeaker.SPK_after_10s"), 0, 1))
    # ---- faults (errata #51)
    for n in ("VREG_IN", "+17V"):
        row(f"{n} shorted to ground: current through F2 (trips at 0.2 A, data sheet)", "A", *each(at(f"fault.{n}_short.{{}}V.F2"), 0.2, 0.5)); row("... F2 opens after", "s", *each(at(f"fault.{n}_short.{{}}V.F2_trips_after"), 1, 40))
    row("C_zobel shorted: heat in R_zobel, which opens like a fuse (NFR25H: from 8 W on, data sheet)", "W", *each(at("fault.C_zobel_short.{}V.R_zobel"), 8, 25))
    row("C_out shorted: DC at the loudspeaker (F1 opens late: errata #51)", "V", *each(at("fault.C_out_short.{}V.loudspeaker"), 8, 15)); row("ADJ of the LM317 open: +17V becomes (the TL07x stand 36 V)", "V", *each(at("fault.ADJ_open.{}V.+17V"), 20, 36))
    row("C_det / D_det shorted: heat in R_det1, a quarter-watt part (120 V mains; the amplifier is silent then)", "W", (a("fault.C_det_short.120V.R_det1"), 0.1, 0.4), (a("fault.D_det_short.120V.R_det1"), 0.2, 0.7))
    row("... PA_OUT then (muted, and the bias held down)", "V", *each([a("fault.C_det_short.120V.PA_OUT"), a("fault.D_det_short.120V.PA_OUT")], 0, 3))
    row("R_spk_rtn missing: +33V5 against GND (looks dead) / PGND against GND", "V", (a("fault.R_spk_rtn_missing.120V.+33V5"), -2, 2), (a("fault.R_spk_rtn_missing.120V.PGND"), -40, -28))
    # ---- the two boards, and how far to trust the LM1875 model
    row("SMD and THT board, largest difference of a voltage / of a level / nets compared", "mV, dB, nets", (a("boards.dc_largest_difference"), 0, 5), (a("boards.signal_largest_difference"), 0, 0.1), (a("boards.nets_compared"), 88, 200))
    for what, unit, key, lo, hi in (("idle current at +-10 / 15 / 20 / 25 / 30 V", "times the data sheet's", "idle_{}V", 0.9, 1.1), ("output at +-10 / 15 / 20 V", "times the data sheet's", "power_{}V", 0.85, 1.15)):
        vs = (10, 15, 20, 25, 30) if "idle" in key else (10, 15, 20); r = [a("model.LM1875." + key.format(v)) / a("model.LM1875." + key.format(v) + ".sheet") for v in vs]
        row(f"LM1875 model, {what}", unit, *each([round(x, 2) for x in r], lo, hi))
    row("... open-loop gain / slew rate (data sheet 90 dB, 8 V/us)", "dB, V/us", (a("model.LM1875.open_loop_gain"), 85, 95), (a("model.LM1875.slew_rate"), 6, 13))

def decks(rep, result):
    row = rows(rep, "SPICE")
    t = result("ac_power_amp_lm1875.txt"); at = lambda load, what: num(t, rf"^load={load} \|.*{what}([-\d.]+)")
    row("power amplifier: gain at 1 kHz", "dB", (at("8ohm", "1 kHz="), 25.7, 26.7))
    row("... low corner at a loudspeaker of 8 ohm / of 4 ohm / into 8 ohm / with electrolytics 20 % low", "Hz", (at("speaker", "SPK_P="), 16, 22), (at("spk4ohm", "SPK_P="), 19, 27), (at("8ohm", "SPK_P="), 18, 25), (at("aged", "SPK_P="), 20, 28)); row("... high corner", "Hz", (at("speaker", "Hz and "), 7300, 8900))
    t = result("ac_pa_stability.txt"); built = [float(x) for x in re.findall(r"^amp=\w+ net=built .*phase margin=(-?\d+) deg", t, re.M)]
    row(f"... phase margin as built, lowest of {len(built)} cases (0 to 12 pF at pin 2, loads, output resistance, worst LM1875)", "deg", (min(built) if len(built) == 9 else float("nan"), 50, 90))
    row("... with the feedback capacitor of the old circuit (why there is none)", "deg", (num(t, r"^amp=sheet net=old_1nf .*phase margin=(-?\d+)"), -30, 30))
    t = result("ac_hum_psrr.txt"); at = lambda path, what: num(t, rf"^path={path} \|.*{what}=([\d.]+) mV")
    row("hum at the loudspeaker, typical, at idle / at full power", "mV rms", (at("typical_sum", "idle"), 0.01, 0.1), (at("typical_sum", "full power"), 0.05, 0.6)); row("... with the least rejection the LM1875's data sheet guarantees", "mV rms", (at("lm1875_guaranteed", "idle"), 1, 4))
    row("... at idle if the bias came from +33V5 itself / and without C_bref (why it comes from VREG_IN)", "mV rms", (at("from_rail", "idle"), 0.05, 0.2), (at("from_rail_no_c_bref", "idle"), 0.4, 1.5))
    t = result("noise_frontend.txt"); at = lambda build, vol, rail, what=r"loudspeaker=": num(t, rf"^build={build} volume={vol} rail={rail} \|.*?{what}([\d.]+)")
    row("noise at the loudspeaker as built, VOLUME full / 0", "mV rms", (at("as_built", 1, "quiet"), 0.3, 0.8), (at("as_built", 0, "quiet"), 0.1, 0.35)); row("... referred to the input", "uV", (at("as_built", 1, "quiet", "EIN="), 2, 3.5))
    row("... with both bypass capacitors, R_s 2.2k / 1.2k (optional)", "mV rms", (at("both_caps", 1, "quiet"), 4, 9), (at("rs_1k2", 1, "quiet"), 6, 13)); row("... without C_pre / C_adj (why they are there)", "mV rms", (at("as_built", 1, "no_pre"), 1, 3), (at("as_built", 1, "no_adj"), 10, 30))
    t = result("sweep_pa_headroom.txt"); at = lambda v: num(t, rf"^rail={v} V \| clean output=([\d.]+)")
    row("clean output into 8 ohm with 26 / 30 / 33 V at the chip", "W", (at(26), 6, 8.5), (at(30), 8.5, 11.5), (at(33), 10.5, 14))
    # ---- heat: 150 C is the LM1875's limit (data sheet)
    t = result("tran_thermal_lm1875.txt"); at = lambda sink, heat="10", tab="mica": [num(t, rf"^steady tab={tab} sink={sink} K/W heat={heat} W \|.*?=" + r"[\d.]+ / " * k + r"([\d.]+)") for k in range(3)]
    row("LM1875 junction with the heatsink on the parts list (1.7 K/W), the worst sine there is: 4 ohm, 132 V mains; air of 25 / 40 / 55 C (limit 150 C, data sheet)", "C", *each(at("1.7", "16.2"), 25, 145)); row("... with 4 K/W, the worst sine into 8 ohm", "C", *each(at(4), 25, 140))
    row("... with 2.5 K/W (the smallest for the original loudspeaker of 4 ohm), its worst sine at 120 V mains", "C", *each(at("2.5", "13.4"), 25, 145)); row("... with 4 K/W in 55 C that is too hot (why the 4 ohm loudspeaker needs the better heatsink)", "C", (at(4, "13.4")[2], 150, 170))
    row("... with 8 K/W in 55 C it is too hot (why a clip-on heatsink will not do)", "C", (at(8)[2], 150, 200))
    row("... loud set from cold on 4 K/W: at the start / highest", "C", (num(t, r"^loud_set .*starts at=([\d.]+)"), 39.5, 41), (num(t, r"^loud_set .*highest=([\d.]+) C \|"), 95, 110)); row("... the same for ever", "C", (num(t, r"^continuous .*junction=([\d.]+)"), 105, 120))
    # ---- class A: a bare output stage, not the LM1875 (errata #60)
    t = result("tran_classa_output.txt"); at = lambda s, what: num(t, rf"^stage={s} \|.*{what}=([\d.]+)")
    row("class-A illustration, distortion in class AB / class A / with a 0.5 A sink", "%", (at("class_ab", "distortion"), 0.5, 2), (at("class_a", "distortion"), 0, 0.01), (at("sink_0.5a", "distortion"), 0.05, 0.5))
    row("... current at idle", "A", (at("class_ab", "at idle"), 0.001, 0.02), (at("class_a", "at idle"), 0.4, 0.6), (at("sink_0.5a", "at idle"), 0.4, 0.6))
    t = result("sweep_classa_bias.txt"); at = lambda b, what: num(t, rf"^bias={b} V \|.*{what}")
    row("... distortion / heat at idle from 0.60 to 0.76 V of bias", "%, W", (at("0.60", r"distortion=([\d.]+)"), 0.7, 3), (at("0.76", r"distortion=([\d.]+)"), 0, 0.01), (at("0.60", r"= ([\d.]+) W"), 0, 1), (at("0.76", r"= ([\d.]+) W"), 20, 40))

def run(rep, ctx):
    whole_amplifier(rep, ctx, result("full_amp.txt"))
    decks(rep, result)
