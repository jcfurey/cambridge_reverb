# Vox Cambridge Reverb V1031/V1032 — Part 2: Parts and circuits, block by block

> **What this part is.** Every part of the circuit with its value and the reason for it, as drawn since December 2026.
> Nothing has been built or measured yet: figures are simulated (`spice/results/`) or calculated. This document was first
> reconstructed from an older one (`PROVENANCE.md`); values of earlier versions and why they changed are in `errata.md`.
>
> **To buy parts use the lists, not this text:** `../bom/bom-smd-grouped.csv` (board assembled by JLCPCB) or
> `../bom/bom-grouped.csv` (soldered by hand). Part numbers, sizes and remarks are only there.
> **If this text and the schematic disagree, the schematic is right** (`../kicad/`, written by `../kicad/gen/gen_kicad.py`).

Both boards carry the same circuit. Where a value or a part differs, "SMD" is the board that JLCPCB assembles and "THT"
the one soldered by hand.

## Supply

| Ref | Value | What it does, and why this value |
|---|---|---|
| T1 | 2 × 24 V, centre tapped | the original transformer if it passes the test in Part 3, otherwise an AnTek AS-0524 (Part 9). The centre tap goes to power ground (`PGND`) |
| BR1 | KBP410G | with a centre tap only two of its four diodes work. Its minus pin is not connected and swings to −[35 V](../spice/results/full_amp.txt "idle.120V.BR_NEG_peak = -"). Only a bridge in the KBP case fits |
| JP_BR | not fitted | joins BR1's minus pin to `PGND`: only for a transformer *without* centre tap. With one it shorts half the winding (errata #26) |
| C101–C104 | 100 nF / 100 V | against switching noise: C101 and C102 across the two working diodes, C103 and C104 from the ends of the winding to `PGND`. The first two see up to 78 V at 132 V mains, so 50 V parts will not do (errata #36) |
| F1 | T1.6A, 250 V | between bridge and reservoir. Carries [1.04 A](../spice/results/full_amp.txt "power.120V.F1_rms =") rms at full power, [1.42 A](../spice/results/full_amp.txt "power.120V.F1_rms_overdriven_loudspeaker =") overdriven, into 4 Ω [1.56 A](../spice/results/full_amp.txt "power4.120V.F1_rms =") and [2.16 A](../spice/results/full_amp.txt "power4.120V.F1_rms_overdriven_loudspeaker ="), because it sees the charging pulses (errata #33). It holds 2.4 A for an hour. Its two clips are bare metal and live, the one at `VRAW` even with the fuse blown: no other net has copper under them on the component side (errata #65) |
| C_main | 4700 µF / 50 V | reservoir, `+33V5` to `PGND` |
| R_bleed | 10 kΩ, 1 W | empties C_main in about three minutes after switching off (errata #51) |
| F2 | MF-R010 | resettable fuse, 0.1 A: opens after about ten seconds when something behind it is shorted. F1 would never notice (errata #51) |
| R_27V | 100 Ω, 1 W | keeps the pulses of the power amplifier away from the regulator. Drops 2.4 V at 24 mA, so its output `VREG_IN` (test point `VREG`) has [30.7 V](../spice/results/full_amp.txt "dc.120V.VREG_IN ="). The name is older than the circuit: there is no 27 V rail |
| C_filt1, C_filt2 | 1000 µF / 50 V each | with R_27V: 0.8 Hz low-pass |
| C_reg_in, C_reg_out1, C_reg_out2 | 10 µF, 22 µF, 100 nF | around the regulator. The first two are aluminium, no tantalum: a tantalum bead fails as a short. C_reg_out1 no larger: above 25 µF TI asks for a protection diode (errata #51) |
| U1 | LM317T | `+17V` for everything but the power amplifier. [0.33 W](../spice/results/full_amp.txt "idle.120V.LM317_power ="): stands free, no heatsink. Its tab is +17 V |
| R_reg1, R_reg2 | 240 Ω, 3.0 kΩ | 1.25 V × (1 + 3000/240) + 50 µA × 3 kΩ = 17.0 V; 16.4 to 17.7 V from one LM317 to the next (errata #34). SMD: 2 × 1.5 kΩ, `R_reg2` and `R_reg2b` |
| C_adj | 10 µF | lowers the noise and the ripple of the LM317 (errata #21) |
| R_pre, C_pre | 100 Ω, 220 µF | 7 Hz low-pass for `+17V_PRE`, the supply of the three JFETs, which pass on whatever is on it (errata #21) |
| R_vb31, R_vb32, C_vb3 | 4.7 kΩ, 4.7 kΩ, 47 µF | half of 17 V for the tone section, `VBIAS_3` |
| R_vbr1, R_vbr2, C_vbr | the same | for reverb, mixer and output buffer, `VBIAS_R` |
| R_vbt1, R_vbt2, C_vbt | the same | for the tremolo oscillator, `VBIAS_T`: on its own, because the oscillator moves it (errata #37). 4.7 kΩ and not 100 kΩ: the three voltages come up quickly, and the thump at switch-on stays small (errata #50) |
| C_byp3, C_byp4, C_byp5 | 100 nF | at the supply pins of IC3, IC1 and IC2 (errata #49) |

## Preamp

| Ref | Value | What it does, and why this value |
|---|---|---|
| R_jb | 2.2 MΩ | keeps the input at 0 V with nothing plugged in: no pop when you plug in (errata #39) |
| C_in_pre | 100 nF | input coupling |
| D_in | H5VND5B, SMD only | takes a static discharge at the jack (errata #55) |
| R_rf1, C_rf1 | 1 kΩ, 100 pF | 1.6 MHz low-pass: the guitar cable is an antenna (errata #24) |
| R_g1 | 2.2 MΩ | gate to ground. With R_jb the guitar sees 1.1 MΩ |
| Q1, Q2 | MMBF5457 | two stages, together 21 dB. THT: on an adapter, or a J113 (24 dB). Not a J112 |
| R_d1, R_d2 | 10 kΩ | drain resistors |
| R_s1, R_s2 | 2.2 kΩ | set the working point: 12 V at the drain with a typical JFET, 8.5 to 14 V is right. Do not trim them to a lower voltage: that raises gain and distortion (errata #52) |
| C_s1, C_s2 | not fitted | option: 10 µF across R_s1 gives 33 dB, across both 45 dB. The amplifier then breaks up early (errata #28) |
| C_cpl12, R_g2 | 100 nF, 1 MΩ | coupling between the stages |
| C_pres | 100 pF | with R_d2: 159 kHz. Keeps radio out; it is no tone control |
| C_cpl_out | 1 µF | to the tone section (errata #20) |

## Tone, mid cut, volume

A passive James network, as in Thomas Vox amplifiers of the time, between the four amplifiers of a TL074. The original values could not be recovered; these are designed (errata #20).

| Ref | Value | What it does, and why this value |
|---|---|---|
| IC3 | TL074 | A buffers the input, B follows the network, C is the gyrator of the mid cut, D is the output with a gain of 4 |
| R_ina, R_inb | 100 kΩ, 100 kΩ | halve the signal in front of IC3: its inputs must stay above 4 V, or the output jumps to the wrong end (errata #46) |
| R_j1, R_j2, POT_BASS, C_j1, C_j2, R_j3 | 10 kΩ, 10 kΩ, 250 kΩ linear, 22 nF, 22 nF, 68 kΩ | bass |
| C_j3, C_j4, POT_TREB, R_j4 | 2.2 nF, 2.2 nF, 250 kΩ linear, 1 kΩ | treble |
| R_mk1, R_mk2 | 30 kΩ, 10 kΩ | gain 1 + 30/10 = 4: makes up for the network (2) and for R_ina / R_inb (2) |
| R_mid, SW_MID | 10 kΩ, toggle switch | the cut: closed, C_res and the gyrator pull the middle down |
| C_res, R_gL, R_gg, C_gg | 22 nF, 4.7 kΩ, 180 kΩ, 2.2 nF | gyrator: behaves like a coil of 4.7 k × 180 k × 2.2 nF = 1.86 H, resonance with C_res at 787 Hz |
| R_midb | 1 MΩ | keeps C_res charged while the switch is open: no click (errata #39) |
| C_tout | 1 µF | to the volume control |
| POT_VOL | 250 kΩ audio | the original's 10 kΩ works too, but then C_treble does nothing (errata #68) |
| C_treble | 470 pF | bright cap, across pins 2 and 3 of the volume pot (wiper and clockwise end): lets treble pass at low volume. To taste, or leave it out |
| R_fx_pad | 10 kΩ | from the wiper of the volume pot to input 3: a tap, no effects loop. Leave the jack unwired, or use it as a line output into 100 kΩ or more (errata #63) |

Against the middle position: bass −7.2 / +5.1 dB at 100 Hz, treble −16.2 / +5.9 dB at 10 kHz, mid cut −9.3 dB at 787 Hz (`sweep_tonestack`, `ac_tonestack`).

## Reverb and mixer

| Ref | Value | What it does, and why this value |
|---|---|---|
| C_drymix | 1 µF | feeds both the tank driver and the dry path |
| R_drvser, R_drvbias | 220 kΩ, 220 kΩ | halve the signal in front of IC1, for the same reason as R_ina / R_inb (errata #46) |
| IC1 A, R_drv1, R_drv2 | TL072, 100 kΩ, 4.7 kΩ | tank driver, gain 22 |
| C_rev1, R_drv3 | 1 µF, 1 kΩ | into the tank. Its input is a coil (200 Ω and 0.23 H); with 10 Ω in place of the 1 kΩ it would resonate at 330 Hz and be overdriven (errata #47) |
| REV1 | 4FB2A1C | the original tank if its input coil measures about 200 Ω, otherwise a new one |
| R_tg | 10 Ω | between the tank's input shield and ground: opens the loop that both shields close through the tank (errata #41) |
| C_rev2, R_rf2, C_rf2 | 22 nF, 1 kΩ, 100 pF | from the tank to the recovery stage, with the same radio filter as at the input |
| Q_rec, R_rec_bias, R_rec1, R_rec2 | MMBF5457, 1 MΩ, 10 kΩ, 2.2 kΩ | recovery stage; the drain as with Q1 and Q2 |
| C_rec_byp | 10 µF | this stage needs the gain, so here the capacitor is fitted |
| C_rev4, POT_REV | 100 nF, 100 kΩ audio | reverb control. The original's 3 kΩ would cost 10 dB of reverb (errata #68). The pedal shorts its upper end to ground |
| C_wetmix, R_wetmix, R_drymix, R_mixfb | 1 µF, 30 kΩ, 100 kΩ, 180 kΩ | mixer with IC1 B: dry × 1.8, wet × 6 |
| C_mixfb | 33 pF | keeps the mixer from ringing at 300 kHz and above (errata #31) |
| R_mixp | 1 kΩ | from `VBIAS_R` to the + input of IC1 B: if a slipping probe shorts `+17V`, C_vbr cannot discharge through the op-amp (errata #51) |

## Tremolo and output buffer

| Ref | Value | What it does, and why this value |
|---|---|---|
| IC2 A | TL072 | Wien-bridge oscillator (LFO) |
| R_lfo_ser, R_lfo_sh, POT_SPD_A, POT_SPD_B, C_lfo1, C_lfo2 | 15 kΩ, 15 kΩ, dual 250 kΩ linear, 1 µF, 1 µF | set the speed: [0.58 Hz](../spice/results/sweep_lfo_speed.txt "250k_lin rotation=0 ... rate=") to [10.2 Hz](../spice/results/sweep_lfo_speed.txt "250k_lin rotation=1 ... rate="). Both halves of the pot must turn together (errata #19) |
| R_lfo_fb1, R_lfo_fb2 | 10 kΩ, 3.9 kΩ | loop gain 3.6 where 3 is needed: it still starts when the two halves of the pot do not match (errata #48) |
| LED_rate, LED_lim | 3 mm, plain red | limit the swing of the oscillator, one half each: 1.6 to 1.9 V each, so no blue, white or bright green one. The shorter lead to `K`: with one turned round, one half is not limited (errata #48). No indicators: they do not light visibly |
| POT_DPT, C_dpt | 100 kΩ linear, 100 µF | depth. The lower end of the pot rests on its own capacitor, so that depth 0 means no tremolo (errata #48) |
| C_drv, R_qb | 100 µF, 1 kΩ | to the LED driver; R_qb lets the pedal stop the driver and not the oscillator (errata #27) |
| Q_trem, R_b1, R_b2, R_e, R_c | 2N3904 / MMBT3904, 180 kΩ, 10 kΩ, 470 Ω, 100 Ω | drive the LED in VTL1: 0.5 mA at depth 0, peaks of [5.1 mA](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... LED peak=") at full depth (errata #22). Tremolo too shallow: R_e 330 or 220 Ω |
| D_fst | H5VND5B, SMD only | takes a static discharge on the pedal line (errata #55) |
| VTL1 | VTL5C1 | LED and photocell in one case. Pad 1, `K`, is the cathode of the LED; the lead marked + goes to pad 2, `+`. The bevelled corner of the case is no guide: some parts have it at the anode, others at the cathode (errata #56) |
| R_trem1 | 10 kΩ | the photocell pulls the signal behind it down |
| C_dc_blk | 2.2 µF ceramic | keeps DC off the photocell. No electrolytic: its leakage makes a thump. THT: a radial ceramic part, at most 4 mm thick (errata #38) |
| R_tb | 220 kΩ | drains what still leaks (errata #38) |
| IC2 B, R_rf3, R_obuf_b, C_obuf_in, C_rf3 | TL072, 100 kΩ, 100 kΩ, 1 µF, 100 pF | output buffer behind a 2:1 divider (errata #46) that also stops radio (errata #55). It rests on `VBIAS_R`, not on the oscillator's reference (errata #37). Its feedback is the MRB |

Depth is about [16 dB](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=") with a photocell like the
one in the data sheet, 11 to 21 dB from one to the next. With the LED off (tremolo switched off by the pedal) the stage loses 0.8 dB, with
DEPTH at 0 about 2 dB.

## MRB

It is the feedback of the output buffer IC2 B. The gain of that stage is 1 + R_mrb_f / (R_mrb_s, L1 and C_mrb_600 in series).

| Ref | Value | What it does, and why this value |
|---|---|---|
| R_mrb_f, R_mrb_s | 4.7 kΩ, 1 kΩ | height and width of the boost: [13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") at the peak, 6 dB and more from 420 to 920 Hz, as the original had it (errata #67). R_mrb_f 3.3 kΩ gives 11 dB, 2.2 kΩ 9 dB |
| L1 | 1 H | the original toroid, or two red Fasel FL-02R in series beside the board (the peak then sits 6 % lower). In series with C_mrb_600, so no DC flows through it |
| C_mrb_600 | THT 68 nF; SMD 3 × 22 nF (`C_mrb_600`, `C_mrb_600b`, `C_mrb_600c`) | the peak at [608 Hz](../spice/results/ac_mrb.txt "tht ... pressed - open: ... dB at") (THT), [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") (SMD) |
| C_mrb_450 | not fitted | option: 56 nF beside the others for 454 Hz |
| Q_mrb, R_mrb_g | J113 (SMD: MMBFJ113), 1 MΩ | the switch. It conducts without a gate voltage and shorts R_mrb_f: gain 1, MRB off. R_mrb_g lets its gate follow the signal |
| D_mrb, R_mrb_pu | 1N4148 (SMD: 1N4148W), 220 kΩ | with the pedal open R_mrb_pu holds the line at 17 V, and D_mrb keeps that away from the gate. With the button pressed the gate goes 7 V below the channel, and Q_mrb opens |
| R_mrb_fs, C_mrb_ctl | 10 kΩ, 100 nF | keep clicks and radio from the pedal's cable out |
| C_mrb_f | 100 pF | keeps the buffer stable |

The pedal joins `FS_MRB` to ground, and the MRB is on. What it does to the sound: [Part 1, section 6](01-modernization-guide.md#section-6-mrb-mid-resonance-boost).

## Power amplifier

| Ref | Value | What it does, and why this value |
|---|---|---|
| IC_PA | LM1875T | leads in two rows, 4.0 mm apart, at the edge of the board (errata #44). Its tab is `PGND`: insulate it from the heatsink. The chassis carries the heatsink, not the leads (Part 5) |
| C_in_pa | 100 nF film | input coupling |
| R_lp, C_lp | 10 kΩ, 2.2 nF | 8 kHz low-pass for a guitar loudspeaker, in front of the amplifier: a capacitor across R_fb can make the LM1875 oscillate (errata #35) |
| R_bias1, R_bias2, R_unmute, C_bref | 180 kΩ, 180 kΩ, 10 kΩ, 10 µF | the bias voltage `PA_BREF`: half of `VREG_IN`, which is filtered already (errata #21, #66). The 10 kΩ at the foot tell Q_unmute how far it has risen |
| R_bias3 | 100 kΩ | from there to the + input |
| R_fb, R_gain | 220 kΩ, 10 kΩ | gain 1 + 220/10 = 23 (27.2 dB). R_gain 22 kΩ gives 11, 4.7 kΩ gives 48. Never below 10: the LM1875 is not stable there |
| C_gain | 2.2 µF / 50 V | gain 1 for DC |
| R_foot, C_foot | 1 kΩ, 10 µF | the foot of the feedback. It stands on the bias voltage and follows it exactly as fast as the + input does. So a bias that moves is no signal, and nothing bangs (errata #66) |
| Q_mute, R_mute, Q_unmute | J113 (SMD: MMBFJ113), 2.2 MΩ, 2N3904 (SMD: MMBT3904) | the mute: Q_mute joins both inputs, and it conducts without a supply. When the bias has risen to 9.5 V, about [1.8](../spice/results/full_amp.txt "switch.plays_after.typical =") s after switching on, Q_unmute pulls its gate to ground. Then it is out of the way, however loud you play (errata #66) |
| D_det, R_det1, C_det, R_det2, D_ref | 1N4007, 1 kΩ, 10 µF, 10 kΩ, 1N4007 | the mains detector: 22 V from the transformer keep D_ref blocked. When the mains goes, D_ref pulls the bias down before the reservoir is empty (errata #66) |
| R_zobel, C_zobel | 10 Ω 0.5 W fusible, 100 nF / 100 V film | keep the LM1875 stable at high frequencies. If C_zobel shorts, R_zobel burns open without a flame; a stronger resistor would not (errata #51) |
| C_byp1, C_byp2 | 100 nF, 47 µF / 50 V | from pin 5 to pin 3, directly at the IC (errata #49) |
| D1, D2 | 1N4007 (SMD: the same in the SMA case) | take the voltage peaks of the loudspeaker to `+33V5` and `PGND` |
| C_out | 2200 µF / 35 V | keeps the 17 V at the output away from the loudspeaker (errata #7) |
| R_spk_bl | 1 kΩ | empties the loudspeaker side of C_out when no loudspeaker is connected (errata #50) |
| R_spk_rtn | 1 mm copper wire in an insulating sleeve | loudspeaker return to `PGND`. You solder it on both boards; without it no supply voltage has a reference. The sleeve, because it crosses other copper (errata #65) |
| R_gnd | 0 Ω (THT: wire link) | the star: the only connection between the ground planes and power ground (errata #32) |

About 13 W into 4 Ω, 9 W into 8 Ω; 19 Hz to 8.1 kHz at a loudspeaker of 8 Ω, from [23 Hz](../spice/results/ac_power_amp_lm1875.txt "load=spk4ohm ... SPK_P=") with 4 Ω (`full_amp.txt`, `ac_power_amp_lm1875.txt`). The data sheet proposes 1 Ω + 0.22 µF
instead of R_zobel and C_zobel. In the simulation the values above leave more margin: 67 against 48 degrees of phase, with an
output resistance of 2 Ω that is assumed (`ac_pa_stability.txt`). Look at `PA_OUT` with an oscilloscope on the first board.

The connections, pin by pin:

```
PA_IN    -> C_in_pa(100nF) -> R_lp(10k) -> PA_BIAS
PA_BIAS  -> IC_PA pin 1 (+ input);  C_lp(2.2nF) from PA_BIAS to GND
VREG_IN  -> R_bias1(180k) -> PA_BREF -> R_bias2(180k) -> MUTE_B -> R_unmute(10k) -> GND;  C_bref(10uF) from PA_BREF to GND
PA_BREF  -> R_bias3(100k) -> PA_BIAS
PA_BREF  -> R_foot(1k) -> PA_FOOT;  C_foot(10uF) from PA_FOOT to GND
IC_PA pin 2 (- input) -> R_fb(220k)  -> pin 4 (output)       nothing in parallel with R_fb
IC_PA pin 2 (- input) -> R_gain(10k) -> PA_GAIN -> C_gain(2.2uF) -> PA_FOOT
Q_mute: drain PA_BIAS, source PA_GAIN, gate MUTE_G;  R_mute(2.2M) from PA_GAIN to MUTE_G
Q_unmute: base MUTE_B, collector MUTE_G, emitter GND
AC1 (one end of the transformer) -> D_det(anode at AC1) -> R_det1(1k) -> AC_OK
AC_OK: C_det(10uF) and R_det2(10k) to PGND;  D_ref: anode PA_BREF, cathode AC_OK
IC_PA pin 5 = +33V5;  pin 3 and the tab = PGND;  C_byp1 and C_byp2 from pin 5 to pin 3
IC_PA pin 4 = PA_OUT -> C_out(2200uF, plus at pin 4) -> SPK_P = loudspeaker +
loudspeaker - = SPK_N -> R_spk_rtn(link) -> PGND;  SPK_N -> R_gnd(0R) -> GND planes: the star
R_spk_bl(1k) from SPK_P to SPK_N
R_zobel(10R) and C_zobel(100nF) in series from PA_OUT to PGND
D1: anode PA_OUT, cathode +33V5;  D2: anode PGND, cathode PA_OUT
```

## Bias and first power-up

There is nothing to adjust. The voltages at every test point, the order of the first tests and what to do when a JFET is out of range:
[`../production/BRING-UP.md`](../production/BRING-UP.md).
