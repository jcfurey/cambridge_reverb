#!/usr/bin/env python3
"""Generate the parts lists FROM THE SCHEMATIC.

The schematic (gen_kicad's COMPONENTS) says what is on the board, jlc_parts.py which part
JLCPCB places for it, hand_parts.py which part the owner buys for it. Nothing about a part
number is typed here, so the lists cannot drift from either. Run from the repo root:

    python3 kicad/gen/gen_bom.py --profile smd --jlc
    python3 kicad/gen/gen_bom.py --profile tht

bom/bom[-smd].csv          one row per reference: what it is, who supplies it, why it is there
bom/bom[-smd]-grouped.csv  the SHOPPING LIST for one board: only what has to be bought by hand,
                           one line per part number (nothing that JLCPCB places, nothing that
                           is not fitted, the dual pot once, hardware included -- errata #57)
production/smd/bom-jlcpcb.csv   JLCPCB's half (--jlc)
"""
import sys, os, csv, io
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
import gen_kicad as g
import jlc_parts, hand_parts

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# what each reference is for
DESC = {
 # power supply
 "T1":"Power transformer, centre-tapped","BR1":"Bridge rectifier (used as two-diode full wave with the centre tap)",
 "C101":"Bridge snubber","C102":"Bridge snubber","C103":"Bridge snubber","C104":"Bridge snubber",
 "F1":"Secondary fuse, between bridge and reservoir","C_main":"Reservoir, +33V5","R_bleed":"Bleeder across the reservoir",
 "F2":"Resettable fuse in front of R_27V","R_27V":"Pre-filter in front of the LM317 (with C_filt1, C_filt2)",
 "C_filt1":"Pre-filter in front of the LM317","C_filt2":"Pre-filter in front of the LM317","C_reg_in":"LM317 input capacitor",
 "U1":"+17 V regulator","R_reg1":"LM317 set resistor, upper","R_reg2":"LM317 set resistor, lower","R_reg2b":"LM317 set resistor, lower half",
 "C_adj":"LM317 adjust-pin bypass: 15 dB more ripple rejection, about a tenth of the noise","C_reg_out1":"LM317 output capacitor","C_reg_out2":"+17 V bypass",
 "R_pre":"Preamp rail decoupling (with C_pre)","C_pre":"Preamp rail decoupling (with R_pre)",
 "R_vbr1":"Mid-rail reference of reverb and mixer, upper","R_vbr2":"Mid-rail reference of reverb and mixer, lower","C_vbr":"Mid-rail bypass, reverb and mixer",
 "R_vbt1":"Mid-rail reference of the tremolo, upper","R_vbt2":"Mid-rail reference of the tremolo, lower","C_vbt":"Mid-rail bypass, tremolo",
 "JP_BR":"Link bridge '-' to ground: ONLY for a transformer WITHOUT centre tap","J_CHS":"Chassis bond pads (signal ground): ONE wire to the chassis",
 # preamp
 "J_IN1":"Input jack 1","J_IN2":"Input jack 2","J_IN3":"Input jack 3: a tap behind the volume pot, not an effects return",
 "R_jb":"Input DC return: keeps the jack side of C_in_pre at 0 V with nothing plugged in","C_in_pre":"Input coupling",
 "D_in":"ESD diode at the guitar input, both directions","R_rf1":"RF stopper, guitar input (with C_rf1: 1.6 MHz)","C_rf1":"RF stopper, guitar input",
 "Q1":"Preamp JFET, first stage","Q2":"Preamp JFET, second stage","R_g1":"Q1 gate resistor","R_g2":"Q2 gate resistor","R_d1":"Q1 drain resistor","R_d2":"Q2 drain resistor",
 "R_s1":"Q1 source resistor (sets its drain voltage)","R_s2":"Q2 source resistor (sets its drain voltage)",
 "C_s1":"Q1 source bypass (voicing option)","C_s2":"Q2 source bypass (voicing option)","C_cpl12":"Coupling Q1 to Q2","C_cpl_out":"Preamp output coupling","C_pres":"High-frequency roll-off at Q2's drain",
 # tone
 "IC3":"Quad op-amp: input buffer, buffer behind the James network, mid-cut gyrator, x4 output stage",
 "R_ina":"2:1 divider in front of IC3, upper","R_inb":"2:1 divider in front of IC3, lower, and its bias","R_mk1":"Make-up gain x4, feedback","R_mk2":"Make-up gain x4, to mid-rail",
 "R_vb31":"Mid-rail reference of the tone section, upper","R_vb32":"Mid-rail reference of the tone section, lower","C_vb3":"Mid-rail bypass, tone section","C_byp3":"Supply bypass at IC3",
 "POT_BASS":"Bass","POT_TREB":"Treble","POT_VOL":"Volume","R_j1":"James network, bass","R_j2":"James network, bass","R_j3":"James network, bass wiper","R_j4":"James network, treble wiper",
 "C_j1":"James network, bass","C_j2":"James network, bass","C_j3":"James network, treble","C_j4":"James network, treble",
 "SW_MID":"Mid-cut toggle switch (panel)","R_mid":"Mid cut, series resistor","R_midb":"Bleeder across the mid-cut switch: C_res stays charged while it is open (no click)",
 "C_res":"Mid-cut gyrator","C_gg":"Mid-cut gyrator","R_gL":"Mid-cut gyrator","R_gg":"Mid-cut gyrator","C_tout":"Coupling to the volume pot","C_treble":"Bright cap across the volume pot",
 "R_fx_pad":"Series resistor of the IN3 tap",
 # reverb
 "IC1":"Dual op-amp: reverb tank driver (x22) and wet/dry summer","C_byp4":"Supply bypass at IC1","R_drvser":"2:1 divider in front of the tank driver, upper",
 "R_drvbias":"2:1 divider in front of the tank driver, lower, and its bias","R_drv1":"Tank driver feedback","R_drv2":"Tank driver gain (x22 with R_drv1)","R_drv3":"Tank drive series resistor","R_mixp":"Protects pin 5 of IC1","C_rev1":"Tank drive coupling",
 "REV1":"Reverb tank (four wires to the cabinet)","R_tg":"Return of the tank's input shield (ground-loop breaker: the tank joins both shields)","C_rev2":"Tank return coupling",
 "R_rf2":"RF stopper, tank return (with C_rf2)","C_rf2":"RF stopper, tank return","Q_rec":"Reverb recovery JFET","R_rec_bias":"Q_rec gate resistor","R_rec1":"Q_rec drain resistor",
 "R_rec2":"Q_rec source resistor (sets its drain voltage)","C_rec_byp":"Q_rec source bypass","C_rev4":"Coupling to the reverb pot","POT_REV":"Reverb level",
 "C_wetmix":"Reverb into the summer","R_wetmix":"Reverb into the summer","C_drymix":"Dry signal into summer and tank driver","R_drymix":"Dry signal into the summer","R_mixfb":"Summer feedback",
 "C_mixfb":"Summer: cancels the stray capacitance of the summing node (errata #31)",
 # tremolo and output buffer
 "IC2":"Dual op-amp: tremolo oscillator and output buffer","C_byp5":"Supply bypass at IC2",
 "R_lfo_ser":"Oscillator, series arm","R_lfo_sh":"Oscillator, shunt arm","C_lfo1":"Oscillator, series arm","C_lfo2":"Oscillator, shunt arm","R_lfo_fb1":"Oscillator gain (3.6 with R_lfo_fb2)","R_lfo_fb2":"Oscillator gain (3.6 with R_lfo_fb1)",
 "POT_SPD_A":"Tremolo speed, first gang (series arm)","POT_SPD_B":"Tremolo speed, second gang (shunt arm)","POT_DPT":"Tremolo depth","C_dpt":"Rest for the cold end of the depth pot",
 "LED_rate":"Oscillator amplitude limiter, one half-wave","LED_lim":"Oscillator amplitude limiter, other half-wave",
 "C_drv":"LED driver coupling","R_qb":"LED driver base resistor: keeps the pedal's short away from the oscillator","R_b1":"LED driver bias, upper","R_b2":"LED driver bias, lower",
 "Q_trem":"LED driver (emitter follower)","R_e":"LED driver emitter resistor: sets the tremolo depth","R_c":"Series resistor of the optocoupler LED","D_fst":"ESD diode at the pedal's tremolo line, both directions",
 "VTL1":"Tremolo optocoupler","R_trem1":"Tremolo series resistor","C_dc_blk":"DC block of the photocell","R_tb":"Bleeder across the photocell: no thump when the tremolo starts",
 "R_rf3":"2:1 divider in front of the output buffer, upper; RF stopper with C_rf3 (32 kHz)","R_obuf_b":"2:1 divider in front of the output buffer, lower, and its bias","C_rf3":"RF stopper, output buffer","C_obuf_in":"Coupling to the output buffer",
 # MRB
 "R_mrb_f":"MRB: feedback of the output buffer, sets how much is boosted (with R_mrb_s)","C_mrb_f":"MRB: keeps the output buffer stable","R_mrb_s":"MRB: sets the height and the width of the boost (with R_mrb_f)",
 "L1":"MRB inductor","C_mrb_600":"MRB tuning capacitor","C_mrb_600b":"MRB tuning capacitor","C_mrb_600c":"MRB tuning capacitor","C_mrb_450":"MRB tuning capacitor for a lower tone (option)",
 "Q_mrb":"MRB switch: shorts R_mrb_f as long as the pedal is not pressed","R_mrb_g":"MRB switch, gate resistor","D_mrb":"MRB switch: keeps +17V away from the gate",
 "R_mrb_pu":"MRB: holds the pedal line at +17V","C_mrb_ctl":"MRB: filter of the pedal line, no click","R_mrb_fs":"MRB: filter of the pedal line, series resistor",
 # power amplifier
 "C_in_pa":"Power amplifier input coupling","R_lp":"Power amplifier input low-pass and RF stopper (with C_lp: 8 kHz)","C_lp":"Power amplifier input low-pass",
 "R_bias1":"LM1875 bias divider, upper","R_bias2":"LM1875 bias divider, lower","R_bias3":"LM1875 bias feed","C_bref":"LM1875 bias: ripple filter and slow start",
 "Q_mute":"Mute: joins the LM1875's + input with the foot of its feedback while the supplies are down","R_mute":"Mute, gate resistor","Q_unmute":"Mute: pulls the gate of Q_mute to ground, and the amplifier plays","R_unmute":"Foot of the bias divider: decides when Q_unmute conducts",
 "C_foot":"Foot of the LM1875's feedback, to ground","R_foot":"Foot of the LM1875's feedback, to the bias reference",
 "D_det":"Mains detector, rectifier","R_det1":"Mains detector, series resistor","C_det":"Mains detector, holds 22 V while the mains is there","R_det2":"Mains detector, empties C_det","D_ref":"Mains detector: pulls the LM1875's bias down when the mains goes",
 "IC_PA":"Power amplifier","R_fb":"LM1875 feedback (gain 23 with R_gain)","R_gain":"LM1875 gain","C_gain":"LM1875 gain, DC block","C_byp1":"Supply bypass across the LM1875's pins 5 and 3","C_byp2":"Supply bypass near the LM1875",
 "R_zobel":"Output network that keeps the LM1875 stable","C_zobel":"Output network that keeps the LM1875 stable","D1":"Output clamp to +33V5","D2":"Output clamp to ground",
 "C_out":"Loudspeaker coupling","R_spk_bl":"Bleeder across the loudspeaker terminals","LS1":"Loudspeaker","R_spk_rtn":"Speaker return link to power ground","R_gnd":"STAR link: the only connection between signal ground and power ground",
 "FS1":"Footswitch: the original's 6-pin DIN socket",
}
# what to know about it. Values and part numbers do not belong here: they are in the other columns.
NOTES = {
 "T1":"the tap goes to the CT pad. Original: about 24 V AC per half, at most 26 V without load at 120 V mains (above that the 50 V capacitors lose their reserve)",
 "BR1":"","JP_BR":"DO NOT FIT with a centre-tapped transformer (the original, or 2 x 24 V in series): link and tap together short it. Only for a single 24 V winding without tap, and then the CT pad stays empty (errata #26)",
 "C101":"100 V minimum: the diode it bridges sees twice the secondary peak",
 "F1":"carries the reservoir's charging pulses: 1.1 A rms at full power, 1.4 A overdriven (errata #33)",
 "C_main":"stays charged after switching off: wait three minutes, then measure below 1 V before you touch the board",
 "R_bleed":"0.11 W. Empties the reservoir in about three minutes, also with every other part missing (errata #51)",
 "F2":"holds 0.10 A (0.06 A at 60 C), the rail draws 0.03 A; at 0.3 A it opens in about ten seconds",
 "R_27V":"0.1 W in normal use, about 10 W while a short behind it lasts",
 "C_reg_in":"a bead tantalum in this place is the part most likely to fail short","C_reg_out1":"see C_reg_in",
 "R_reg2b":"see R_reg2",
 "R_vbr1":"4.7k + 4.7k across 17 V draw 1.8 mA: with 47 uF the reference follows the rail within half a second, before the LM1875 wakes (errata #50)","R_vbt1":"see R_vbr1","R_vb31":"see R_vbr1",
 "J_CHS":"bond the chassis in ONE place: through input jacks that are not insulated (then leave this empty), or with insulated jacks by one wire from here",
 "J_IN3":"behind 10k from the volume pot's wiper: at most a line output into 100k or more, neither a guitar input nor a return (errata #63)",
 "R_jb":"with R_g1 1.1M together: a DC return, not a load",
 "D_in":"5 V, 20 pF (errata #55)","D_fst":"the line ends at a transistor's base (errata #55)",
 "Q1":"pads 1-2-3 = drain - source - gate (errata #18)","Q2":"see Q1","Q_rec":"see Q1",
 "R_s1":"2.2k is right for nearly every device: the drain (test point Q1D) reads 8.5 to 14 V. Below 8.5 V fit 3.3k, if that is not enough 4.7k. Above 15 V change the JFET, not the resistor: a smaller one raises gain and distortion (errata #52)","R_s2":"see R_s1; test point Q2D","R_rec2":"see R_s1; test point QRD",
 "C_s1":"NOT FITTED. Without C_s1 and C_s2 the preamp has 21 dB and stays clean to 0.3 V peak; with C_s1 33 dB, breaking up above 0.1 V; with both 45 dB (errata #28). If wanted: the 10 uF type used elsewhere","C_s2":"NOT FITTED, see C_s1",
 "R_mixp":"without it C_vbr would discharge through the op-amp's input when a probe shorts +17V (errata #51)",
 "R_ina":"keeps the signal inside the op-amp's input range; the x4 stage makes up for it (errata #46)","R_inb":"see R_ina","R_mk1":"1 + 30k/10k","R_drvser":"see R_ina","R_rf3":"see R_ina; also an RF stopper (errata #55)",
 "POT_BASS":"the network is made for 250k linear; the original's 10k leaves a third of the control (errata #68)","POT_TREB":"250k linear; the original's 10k does next to nothing here (errata #68)","POT_VOL":"250k audio; the original's 10k works too, but then C_treble does nothing (errata #68). 1M works almost only in its last tenth",
 "POT_REV":"100k audio; 25k to 250k is fine, the original's 3k costs 10 dB of reverb (errata #68)","POT_DPT":"100k linear; the original's 1M works only in its last twentieth (errata #68)","SW_MID":"switches a point that rests at mid-rail: no click",
 "R_drv3":"the tank's input is a coil (200 ohm + 0.23 H): 1k makes the drive a current (errata #47)","R_wetmix":"30k makes up for R_drv3 (errata #47)",
 "R_tg":"without it the two cable shields and the board form the largest hum loop of the amplifier",
 "REV1":"measure the input coil: about 200 ohm DC is right",
 "R_lfo_fb2":"gain 3.6 where the oscillator needs 3 (errata #48)","C_dpt":"keeps the level still with the depth at zero (errata #48)",
 "R_e":"the trim for the tremolo depth: about 16 dB with a photocell like the data sheet's, 11 to 21 dB from one to the next, less in a hot chassis (errata #48). Too shallow: 330R or 220R",
 "LED_rate":"a part of the oscillator, not an indicator: it gets 0.07 mA at most and hardly lights (errata #48)","C_dc_blk":"ceramic, not an electrolytic: leakage would thump at every start (errata #38)","R_tb":"holds the node at 0 V while the LED is dark (errata #38)",
 "VTL1":"axial part lying flat: LED leads at the K end, photocell leads at the other end",
 "C_mrb_450":"NOT FITTED (option): 56 nF here lowers the boost from 620 to 455 Hz","L1":"two solder pads for the wires of an inductor mounted beside the board. Without it the MRB does nothing and the amplifier plays on",
 "R_mrb_f":"13 dB at the peak; 3.3k gives 11 dB, 2.2k 9 dB (errata #67)","Q_mrb":"pads 1-2-3 = drain - source - gate, drain and source may be exchanged. Conducts without a gate voltage: that is MRB off (errata #67)",
 "D_mrb":"band (cathode) at pad 1, on MRB_CTL",
 "R_lp":"the roll-off sits in FRONT of the LM1875: its feedback must stay resistive (errata #35)","C_bref":"lets the output rise slowly after switching on: not smaller (errata #66)",
 "Q_mute":"pads 1-2-3 = drain - source - gate, drain and source may be exchanged. Conducts without a supply: that is the muted state (errata #66)","R_mute":"see Q_mute. Its 7 uA also lift the output 1.5 V above the bias","Q_unmute":"conducts when the bias has risen to about 9.5 V. MUTE_G at ground = the amplifier plays","R_unmute":"not much larger, or the mute lets go before the preamplifier has settled; not smaller, or it stays closed at low mains (errata #66)",
 "C_foot":"R_foot / C_foot have the time constant of R_bias3 / C_in_pa: both inputs follow the bias alike (errata #66)","R_foot":"see C_foot",
 "D_det":"stands about 65 V in reverse at 132 V mains: a 1N4148 (75 V) would have no reserve","R_det1":"takes 0.3 W while C_det is shorted, and bears it","C_det":"reads about 22 V with the mains on. If the amplifier stays silent, measure here first: much less than 15 V keeps it muted (errata #66)","R_det2":"0.05 W","D_ref":"band (cathode) at pad 1, on AC_OK",
 "R_fb":"220k / 10k / 2.2 uF is the impedance level of the data sheet's single-supply circuit (errata #50)","R_gain":"see R_fb","C_gain":"see R_fb",
 "R_zobel":"C_zobel is all that keeps half the supply voltage off it","C_zobel":"without it the amplifier may oscillate (errata #51)",
 "D1":"band (cathode) at pad 1, on +33V5","D2":"band (cathode) at pad 1, on the output","C_out":"needed because the amplifier runs from a single supply (errata #7)",
 "R_spk_bl":"holds the speaker side of C_out at 0 V when no speaker is connected (errata #50). 0.1 W at full power, 0.2 W clipped",
 "R_spk_rtn":"without it no rail comes up although the transformer is good","R_gnd":"check 0 ohm between a GND test point and the CT pad (PGND) before the first power-up. Do not add a second ground link (errata #32)",
 "LS1":"both wires to the LS1 pads, neither to the chassis",
}
NOTES_BY = {   # where the two boards differ
 ("smd", "R_reg2"):"R_reg2 + R_reg2b = 3.0k: 17.0 V typical, 16.4 to 17.7 V with the LM317's tolerance (errata #34)",
 ("tht", "R_reg2"):"17.0 V typical, 16.4 to 17.7 V with the LM317's tolerance (errata #34)",
 ("smd", "C_mrb_600"):"3 x 22 nF side by side = 66 nF, 620 Hz with 1 H; without C_mrb_600c 755 Hz", ("smd", "C_mrb_600b"):"see C_mrb_600", ("smd", "C_mrb_600c"):"see C_mrb_600",
 ("tht", "C_mrb_600"):"610 Hz with 1 H; 47 nF gives 735 Hz",
 ("smd", "Q_trem"):"MMBT3904 on pads renumbered to 1 = emitter, 2 = base, 3 = collector",
}

def is_opt(c): return "(opt)" in c["value"]

def supply(profile, comps):
    """{ref: (source, manufacturer, mpn, dk, lcsc, remark)} for every reference, and the rows of hand_parts."""
    nb = hand_parts.not_bought(profile)
    jlc = {c["ref"]: jlc_parts.part_for(c) for c in comps} if profile == "smd" else {}
    hand = {c["ref"]: (c["libsym"], c["value"]) for c in comps if c["libsym"] != "TP" and not jlc.get(c["ref"])}
    got, missing, idle = hand_parts.assign(profile, hand)
    if missing: sys.exit(f"no part in hand_parts.py for {missing} ({profile} board)")
    if idle: sys.exit(f"rows of hand_parts.py that serve nothing on the {profile} board: {[(p['mpn'], p['sel']) for p in idle]}")
    out = {}
    for c in comps:
        r = c["ref"]
        if c["libsym"] == "TP": out[r] = ("wire", "", "", "", "", "test point: a header pin or a loop of 0.6 mm wire; the silkscreen shows the net")
        elif is_opt(c):         out[r] = ("not fitted", "", "", "", "", "")
        elif jlc.get(r):        out[r] = ("JLCPCB", jlc[r]["mfr"], jlc[r]["mpn"], "", jlc[r]["lcsc"], "")
        elif r in nb:           out[r] = (nb[r][0], "", "", "", "", nb[r][1])
        else:
            p = got[r][0]; out[r] = ("buy", p["mfr"], p["mpn"], p["dk"], p["lcsc"], p["note"])
    return out, got

def shopping(profile, comps, got):
    """The lines of the order: {(group, mpn): dict}, in the order of hand_parts.py."""
    lines, order = {}, []
    for c in sorted(comps, key=lambda c: c["ref"]):
        if is_opt(c): continue
        for p in got.get(c["ref"], []):
            k = (p["group"], p["mpn"])
            if k not in lines: lines[k] = dict(group=p["group"], qty=0, what=p["what"], value=p["value"] or "", mfr=p["mfr"], mpn=p["mpn"], dk=p["dk"], lcsc=p["lcsc"], usd=p["usd"], refs=[], alt=p["alt"], notes=[], seq=hand_parts.PARTS.index(p))
            L = lines[k]; L["qty"] += p["per"]; L["refs"].append(c["ref"]); L["seq"] = min(L["seq"], hand_parts.PARTS.index(p))
            if p["note"] and p["note"] not in L["notes"]: L["notes"].append(p["note"])
            if p["alt"] and not L["alt"]: L["alt"] = p["alt"]
    out = sorted(lines.values(), key=lambda L: (hand_parts.GROUPS.index(L["group"]), L["seq"]))
    mech = [dict(group=m[1], qty=m[2], what=m[4], value="", mfr=m[5], mpn=m[6], dk=m[7], lcsc=m[8], usd=m[9], refs=[m[0]], alt="", notes=[m[10]]) for m in hand_parts.mech(profile)]
    return [L for gr in hand_parts.GROUPS for L in out + mech if L["group"] == gr]

def n(q): return f"{q:g}"

def table(rows, comment=()):
    f = io.StringIO()
    for c in comment: f.write("# " + c + "\n")
    csv.writer(f, lineterminator="\n").writerows(rows)
    return f.getvalue()

def components(profile):
    """The parts of the netlist, without KiCad's power flags."""
    g.set_profile(profile); g.COMPONENTS.clear()
    g.build()
    return [c for c in g.COMPONENTS if c["libsym"] != "PWR_FLAG"]

def lists(profile, jlc):
    """All parts lists of a board: ({path from the repo root: text}, messages). order_checks.py compares them with the files."""
    suffix, files, say = "" if profile == "tht" else "-" + profile, {}, []
    comps = components(profile)
    blank = [c["ref"] for c in comps if c["libsym"] != "TP" and c["ref"] not in DESC]
    if blank: sys.exit(f"gen_bom.py DESC has no text for {blank}")
    src, got = supply(profile, comps)
    got_first = {}                                   # mpn -> the first reference it serves
    for r in sorted(got): got_first.setdefault(got[r][0]["mpn"], r)
    rows = [["ref", "description", "value", "footprint", "source", "manufacturer", "mpn", "digikey_pn", "lcsc_pn", "qty", "notes"]]
    for c in sorted(comps, key=lambda c: (c["sheet"], c["ref"])):
        s = src[c["ref"]]
        note = "; ".join(t for t in (NOTES_BY.get((profile, c["ref"]), NOTES.get(c["ref"], "")), s[5]) if t)
        half = c["ref"] in got and got[c["ref"]][0]["per"] < 1 and c["ref"] != got_first[got[c["ref"]][0]["mpn"]]     # second gang of a dual pot: no part of its own
        qty = 0 if half or s[0] == "not fitted" else 1
        rows.append([c["ref"], DESC.get(c["ref"], "Test point " + c["value"]), c["value"], c["fp"].split(":")[-1] if c["fp"] else "", *s[:5], qty, note])
    nel = len(rows) - 1
    shop = shopping(profile, comps, got)
    rows.append(["# --- not in the netlist: sockets, fuse clips, hardware, mains side, options ---"] + [""] * 10)
    extra = {p["mpn"]: p["extra"] for ps in got.values() for p in ps if p["extra"]}
    for L in shop:
        ref = extra.get(L["mpn"]) or (L["refs"][0] if L["refs"][0] not in src else None)
        if ref: rows.append([ref, L["what"], L["value"], "", L["group"], L["mfr"], L["mpn"], L["dk"], L["lcsc"], n(L["qty"]), "; ".join(L["notes"])])
    files[f"bom/bom{suffix}.csv"] = table(rows,
          ("GENERATED from the schematic by kicad/gen/gen_bom.py -- do not hand-edit.",
           f"One row per reference of the netlist, then what is not in it. Distributor numbers read on {hand_parts.LOOKED_UP}. To order, use bom{suffix}-grouped.csv."))
    grouped = [["group", "qty", "description", "value", "manufacturer", "mpn", "digikey_pn", "lcsc_pn", "usd_each", "refs", "alternatives", "notes"]]
    for L in shop:
        grouped.append([L["group"], n(L["qty"]), L["what"], L["value"], L["mfr"], L["mpn"], L["dk"], L["lcsc"], "" if L["usd"] is None else f"{L['usd']:.2f}", " ".join(L["refs"]), L["alt"], "; ".join(L["notes"])])
    files[f"bom/bom{suffix}-grouped.csv"] = table(grouped)
    need = [L for L in shop if L["group"] in (hand_parts.G_BOARD, hand_parts.G_CTRL, hand_parts.G_HARD)]
    say.append(f"wrote {nel} rows for the netlist + {len(rows) - nel - 2} others -> bom/bom{suffix}.csv")
    say.append(f"wrote {len(grouped) - 1} shopping lines -> bom/bom{suffix}-grouped.csv (board, controls, hardware: {len(need)} lines, "
               f"about ${sum(L['usd'] * L['qty'] for L in need if L['usd']):.0f} at the prices of {hand_parts.LOOKED_UP}; no price for {', '.join(extra.get(L['mpn'], L['refs'][0]) for L in need if not L['usd'])})")
    if jlc:
        # JLCPCB assembly BOM for the SMD side (Comment, Designator, Footprint, LCSC Part #),
        # one line per LCSC part. The part numbers come from jlc_parts.py: every one was
        # looked up in JLCPCB's library (stock, class, package) -- none is a guess.
        smd = [(c, jlc_parts.part_for(c)) for c in comps if not is_opt(c)]   # optional parts are DNP: not placed
        smd = [(c, p) for c, p in smd if p is not None]
        by = defaultdict(list)
        for c, p in smd: by[p["lcsc"]].append((c, p))
        order = {"basic": 0, "preferred": 1, "extended": 2}
        out = [["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer", "MPN", "JLCPCB class"]]
        for lcsc, cps in sorted(by.items(), key=lambda kv: (order[kv[1][0][1]["cls"]], kv[1][0][1]["kind"], kv[1][0][1]["comment"])):
            p = cps[0][1]
            out.append([p["comment"], ",".join(sorted(c["ref"] for c, _ in cps)), jlc_parts.PKG[p["kind"]], lcsc, p["mfr"], p["mpn"], p["cls"]])
        files["production/smd/bom-jlcpcb.csv"] = table(out)
        ncls = defaultdict(int)
        for cps in by.values(): ncls[cps[0][1]["cls"]] += 1
        say.append(f"wrote {len(by)} JLCPCB assembly lines ({len(smd)} SMD parts; {ncls['basic']} basic, {ncls['preferred']} preferred, "
                   f"{ncls['extended']} extended) -> production/smd/bom-jlcpcb.csv")
    return files, say

def main(profile="tht", jlc=False):
    files, say = lists(profile, jlc)
    for path, text in files.items():
        path = os.path.join(ROOT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", newline="").write(text)
    print("\n".join(say))

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Generate the parts lists from the schematic (per build profile)")
    ap.add_argument("--profile", choices=("tht", "smd"), default="tht")
    ap.add_argument("--jlc", action="store_true", help="also write production/smd/bom-jlcpcb.csv (SMD side)")
    a = ap.parse_args()
    main(a.profile, a.jlc)
