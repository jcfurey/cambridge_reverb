# Bring-up: from the parcel to the first note

For the board that JLCPCB assembles (`kicad/smd/`); what differs on the hand-soldered board stands near the end. All
voltages and levels are simulated or calculated for 120 V mains (in brackets: 108 / 132 V). **Nothing has been measured
on a real board yet.** Where no range is given, 5 % more or less is no fault.

## Rules for every step

1. **Plug out before you touch or solder.** Wait three minutes, then measure `+33V5` to `PGND`: below 1 V, or wait longer.
2. **Lamp:** up to step 8 a 60 W incandescent lamp sits in the line wire ([how](../docs/03-wiring-harness.md#test-it-before-the-board-is-connected)).
   A flash or a faint glow is right; if it stays bright, pull the plug.
3. **Clip the meter on before you switch on:** black to a `GND` point, red to the first point of the table. If that reading is right, you may leave
   the power on and touch the other points with the tip of the red lead: with one hand, the other away from the amplifier. No point has more
   than 40 V against `GND`, but a tip that joins two points can destroy parts. Stay away from the mains side.
4. **The LM1875 never gets supply without its heatsink**, not even for a moment. Once it is in, the load is on `LS1` before you switch on, and
   stays there. (One line of the form at the end is the exception.)

You need a multimeter with clips that shows millivolts AC; safety glasses; the lamp; the load resistor `LOAD_8R` (8 Ω, 50 W) screwed to metal
(second choice: the loudspeaker); and a 1 kHz sine from the headphone output of a telephone or laptop on battery, with 1 kΩ in series and 220 Ω across the input,
on a 6.3 mm plug in jack 1 (an empty jack shorts the input). An oscilloscope helps. The names are printed on the board; print [the drawing](smd/cambridge_reverb_smd-assembly.pdf).

## 1. The boards have arrived

The bar of `D1`, `D2`, `D_ref`, `D_det` and `D_mrb` is at the `K`; everything else sits as in [this drawing](smd/cambridge_reverb_smd-assembly-smd.pdf);
`C_mrb_450` is empty on purpose. Measure every assembled board, red lead on the first point:

| Between | As delivered | After step 2 |
|---|---|---|
| `PGND` and `GND` | open, or above 100 kΩ | **0 Ω** |
| `LS1` − and `GND` | 0 Ω | 0 Ω |
| `+33V5` and `GND` | open | 9.7 kΩ after some minutes of climbing |
| `VREG` and `GND` | 370 kΩ | 9.8 kΩ after some minutes of climbing |
| `+17V` and `GND` | 1.6 kΩ | 1.2 kΩ |
| `VB_3`, `VB_R`, `VB_T` and `GND` | 2.7 kΩ | 2.6 kΩ |
| `Q1D`, `Q2D`, `QRD` and `GND` | 12 kΩ | about 2 kΩ: a JFET conducts without supply |
| `PA_B` and `GND` | 190 to 290 kΩ | 110 to 180 kΩ after some seconds |
| `FS1` TRM and `GND` | 9.5 kΩ or less | the same |
| `REV1` G (beside IN) and `GND` | 10 Ω | 10 Ω |
| `J_IN1` T and S | 2.2 MΩ | 2.2 MΩ |
| `LS1` + and − | 1 kΩ | 1 kΩ |
| `PA_OUT` and `+33V5`, diode tester | 0.5 to 0.7 V: this is `D1` | the same |
| `PGND` and `PA_OUT`, diode tester | 0.5 to 0.7 V: this is `D2` | the same |

If one board differs, complain to JLCPCB before you solder to it.

## 2. Solder the hand parts, but not the LM1875

1. `R_spk_rtn` first: 1 mm copper wire **in an insulating sleeve**, because it crosses other tracks. Then low parts before tall ones;
   `C_out` and `C_main` last.
2. Sockets: notch as printed. They stay **empty**. Fuse clips: the end with the narrow strip, which stops the fuse, points outwards. Solder them
   with a fuse inserted.
3. Electrolytics: plus to the square pad marked `+`. LEDs: the shorter lead to the pad marked `K`. It may be only 1 mm
   shorter, and the type on the list has no flat side: check with a diode tester.
4. `R_27V`: 5 to 10 mm above the board. Test points: a loop of bare wire in each, for the clips.
5. `VTL1`: the lead marked + goes to the `+` on the board (pad 2). **Do not go by the bevelled corner of the case.** No mark, or only a dot: find the
   anode of the LED with a diode tester. Hold each lead with pliers beside the body while you bend it.
6. `BR1`: the lead marked + goes to the `+` on the board. `U1`: the metal tab belongs on the side where two lines are printed close together; the
   words `TAB = +17V` stand on the other side. It stands free: the tab carries +17 V and must touch nothing.
7. Leave out `IC_PA`, the op-amps, `C_s1`, `C_s2` and `JP_BR` (a link there is only for a transformer without centre tap).

Measure again, right-hand column. **`PGND` to `GND` must be 0 Ω.** Otherwise every supply point later reads about 0 V while `C_main` holds 33 V.

## 3. The supply alone

The mains side is finished and [the transformer has passed its test](../docs/03-wiring-harness.md#test-it-before-the-board-is-connected).
The board stands on its nylon standoffs on wood, beside the chassis. Connect `AC`, `CT`, `AC`. Until step 7 join a `GND` point to the earth stud
of the chassis with a clip lead: it protects you if the transformer's insulation fails. Fuse T1.6A in the clips, lamp in the line wire, glasses on,
meter on `+33V5`. Switch on. Read `+33V5` at once and `+17V` next; if one of them is above its limit, plug out. When both are right, the other
points have time:

| Point | Right | If not |
|---|---|---|
| Lamp | a flash, then dark | bright: plug out. `JP_BR` is fitted, or `BR1` or `C_main` is turned round (then put in a new `C_main`), or both `D1` and `D2` are. One of these two alone shows only in step 8 |
| `+33V5` | [33.8 V](../spice/results/full_amp.txt "dc.ics_out_lamp.+33V5 =") (30 to 38) | **Above 40 V: plug out at once.** `AC` and `CT` exchanged, or the wrong transformer. 0 V: `F1`, `BR1`, the `CT` wire, `R_spk_rtn` |
| `+17V` | [17.0 V](../spice/results/full_amp.txt "dc.ics_out_lamp.+17V =") (16.4 to 17.7) | **Above 18 V: plug out at once.** `U1`, `R_reg1`, `R_reg2`, `R_reg2b`. Near 0 V: plug out, `+17V` or `VREG` is shorted. `R_27V` gets very hot until `F2` opens after about ten seconds; `F2` recovers when it is cold. If `VREG` is as high as `+33V5`, nothing is shorted: `U1` is turned round or has a bad joint |
| `VREG` | 1.5 V below `+33V5` | much lower: as above |
| `VRAW` | the same as `+33V5` | `F1` |
| `PGND` | 0 V | −32 V: `R_spk_rtn` is missing |
| `VB_3`, `VB_R`, `VB_T` | 8.5 V | a resistor of the divider, or its 47 µF turned round |
| `Q1D`, `Q2D`, `QRD` | 8.5 to 14 V, typically 12 V | see "Trim" |
| `PRE` | 8.3 V with a 10 MΩ meter | `R_ina`, `R_inb` |
| `PA_B` | [16.1 V](../spice/results/full_amp.txt "dc.ics_out_lamp.PA_BIAS ="), half of `VREG` | `R_bias1`, `R_bias2`, `R_unmute`, or `C_bref` turned round. Near 0.6 V: see the next line |
| + leg of `C_det` | [22 V](../spice/results/full_amp.txt "dc.ics_out_lamp.AC_OK =") | The mains detector: `D_det`, `R_det1`, or `C_det` turned round. Much less than 15 V here keeps the power amplifier silent |

The other points mean nothing yet. The minus pin of `BR1` swings to −35 V: normal, keep the probe away.

## 4. Wire the panel on the bench

Connect pots, jacks, MID CUT, pedal socket, tank and the inductor of the MRB (`L1`), and two wires at `LS1` for the load
([which wire where](../docs/03-wiring-harness.md#where-the-wires-go)), all with leads long enough for the chassis. If your input jacks are insulated, solder the wire
to `J_CHS` as well and cover its free end until step 7; with metal jacks `J_CHS` stays empty. **After step 7 you no longer reach the underside of the board.**

None of this touches the chassis yet. Without a pedal reverb and tremolo are on and MRB is off.

## 5. The op-amps

Plug out, wait, measure. TL072 into `IC1` and `IC2`, TL074 into `IC3`, notch to notch. VOLUME, REVERB and DEPTH at 0, SPEED fully
counter-clockwise. Switch on, with the lamp:

| Point | Right | If not |
|---|---|---|
| `+17V` | as in step 3 | lower: plug out, an IC is turned round |
| `TMK`, `BLEND`, `TREM`, `PA_IN` | half of `+17V`, within 0.2 V | `TMK`: `IC3`. `BLEND`, `TREM`: `IC1`. `PA_IN`: `IC2` |
| `TONE` (VOLUME turned up for this reading), `TK_IN`, `TK_OUT` | 0 V | the coupling capacitor in front of the point |
| `MRB` | 17 V; with `FS1` MRB linked to a `G` 0.8 V | `R_mrb_pu`; `R_mrb_fs` |
| `LFO` | wanders between about 5.6 and 11.4 V, once in 1.7 seconds; may need 20 seconds to get going | stands still, at 8.5 V or at another voltage between about 3 and 14 V: one half of the SPEED pot is not connected (at 8.5 V the one on `POT_SPD_A`, otherwise `POT_SPD_B`), or is the other way round. Swings up to 14 V and more: `LED_rate` is turned round; down to 2 V and less: `LED_lim` |

`VB_T` moves by up to 1 V with the LFO: normal. `LED_rate` does not blink visibly.

## 6. A signal through the small stages

Still with the lamp. Link `FS1` TRM to a `FS1` G: tremolo off. Set the 1 kHz sine to 7 mV on the meter's AC range (10 mV peak) at input 1.
VOLUME full, BASS and TREBLE half way, REVERB 0, MID CUT open (the louder position).

| Point | Peak | Meter on AC |
|---|---|---|
| `Q1D` | 34 mV | 24 mV |
| `Q2D`, `PRE` | [108 mV](../spice/results/full_amp.txt "sig.PREAMP_OUT =") | 77 mV |
| `TMK` | 27 mV: a quarter of `PRE` is right | 19 mV |
| `TONE` | 107 mV | 76 mV |
| `TK_IN` | 1.0 V | 0.70 V |
| `BLEND` | 193 mV | 137 mV |
| `TREM` | 176 mV | 125 mV |
| `PA_IN` | [88 mV](../spice/results/full_amp.txt "sig.PA_IN =") | 63 mV |

Within 20 % is good: JFETs differ. The first wrong point names the stage. If the meter reads low everywhere, try 400 Hz: many are not made for
1 kHz. Only `TK_IN` is different there: 0.43 V on the meter.

Then the controls and the pedal, one at a time:

- MID CUT closed: `PA_IN` falls to less than half (−7.3 dB).
- `FS1` MRB to G: `PA_IN` rises to 1.8 times at 1 kHz (110 mV on the meter). Then turn the tone down to about 600 Hz and look for the peak: nearly five times as
  much as without the link, 0.29 V on the meter. Note where it is: that is the tone of your coil. No change at all: `L1` or one of its wires.
- TRM link off, DEPTH full, SPEED slowest: `TREM` swings between about 175 and 22 mV peak on an oscilloscope. Many meters are too slow for this and
  show a much smaller swing: with a meter only see that the reading goes up and down. DEPTH 0: nearly steady, 1.3 dB below the table.
  In the first minute after switching on it is 1 to 3 dB lower still: no fault, two capacitors are charging.
- No signal, REVERB half: tap the tank, and the meter at `BLEND` jumps. With `FS1` REV to G it does not.

## 7. Into the chassis, with the LM1875

1. Plug out, wait, measure. Clip lead off. Look once more for chips of metal in the chassis. The board goes on its standoffs into the chassis;
   the panel parts stay outside.
2. Fasten the heatsink **to the chassis** (`HS_FIX`), screw the IC to it with mica (thermal grease on both sides), shoulder washer and the longer screw (`SCR_LM1875`), its head on the heatsink side,
   **and only then solder**: the leads must not carry anything ([how](../docs/05-thermal-placement.md#screw-first-solder-last)).
3. Ohmmeter: tab of the LM1875 to the bare metal of the heatsink **open** (above 1 MΩ; scratch a black one), and to the chassis open; tab of `U1` to chassis open;
   tab of the LM1875 to `PGND` 0 Ω.
4. Jacks, pots, switch and pedal socket into the panel. Metal jacks now make the one bond between board and chassis; with insulated jacks put the
   wire from `J_CHS` on the earth stud ([rule 1](../docs/03-wiring-harness.md#ground-loops--eight-wiring-rules)).
5. Ohmmeter: earth pin of the plug to the sleeve of input 1 **below 0.5 Ω**; line pin and neutral pin to chassis open (above 1 MΩ), power
   switch on and off.

## 8. The power amplifier, with the lamp

Load on `LS1`, VOLUME 0. Switch on:

| Point | Right | If not |
|---|---|---|
| `+33V5` | [32.5 V](../spice/results/full_amp.txt "dc.lamp.+33V5 =") | far too low and the lamp bright: plug out. `D1` or `D2` is turned round, or there is a short at the pins of the LM1875 |
| `PA_OUT` | [17.1 V](../spice/results/full_amp.txt "dc.lamp.PA_OUT ="), about 1 V above half of `+33V5` | near 0 V or near `+33V5`: plug out at once. Solder joints, `R_fb`, the IC |
| `SPK` | below 0.05 V | falls from 6 V within ten seconds: the load is not connected. Stays: `C_out` leaks or is turned round, plug out |

The heatsink gets slightly warm (60 mA, 2 W). With the signal and the settings of step 6, TRM linked to G, `PA_OUT` and `SPK` have
[1794 mV](../spice/results/full_amp.txt "sig.SPK_P =") peak, 1.27 V on the meter. Nothing there although
`PA_OUT` is right: the mute is closed. The single pin of `Q_unmute` must be at 0 V, `PA_B` at 15 V, and the + leg of `C_det` at 22 V.

## 9. Without the lamp

Plug out, lamp out. Load on `LS1`, no signal, VOLUME 0. Switch on:

| Point | Right (108 / 132 V mains) |
|---|---|
| `AC` pad to `CT`, meter on AC | 24.9 V (22.4 / 27.4) |
| `+33V5` | [33.2 V](../spice/results/full_amp.txt "dc.120V.+33V5 =") (29.7 / 36.7) |
| `VREG` | [30.7 V](../spice/results/full_amp.txt "dc.120V.VREG_IN =") (27.2 / 34.2) |
| `+17V` | 17.0 V |
| `PA_B` | [15.7 V](../spice/results/full_amp.txt "dc.120V.PA_BIAS =") (14.0 / 17.5) |
| `PA_OUT` | [17.2 V](../spice/results/full_amp.txt "dc.120V.PA_OUT =") (15.3 / 19.1) |
| + leg of `C_det` | [22.0 V](../spice/results/full_amp.txt "dc.120V.AC_OK =") (19.8 / 24.3) |
| `SPK`, meter on AC | below 1 mV; up to 3 mV with an LM1875 at the limit of its data sheet. 10 mV and more: the centre tap, or a second ground wire |

TRM linked to G, VOLUME full: turn the signal up. With about 69 mV peak (48 mV on the meter) at the input `SPK` reaches 12.3 V peak (8.7 V) and
begins to flatten: full power into 8 Ω, about 9 W. `+33V5` then sags to [29.9 V](../spice/results/full_amp.txt "power.120V.rail_mean =").

## 10. The loudspeaker

First fill in the form below, with the load resistor. Then plug out, take the TRM link off `FS1` (with it there is no tremolo), loudspeaker to
`LS1`, VOLUME 0, switch on.

- Sound comes about [1.8](../spice/results/full_amp.txt "switch.plays_after.typical =") seconds after switching on, at low mains and with the slowest parts [3.0](../spice/results/full_amp.txt "switch.plays_after.latest ="). Until then the board mutes itself.
- Switching on and off, also off for a few seconds and on again: at most a soft thump, below 2 V as a rule and up to
  [3.9 V](../spice/results/full_amp.txt "switch.worst.off =") at worst, when the mains goes.
- A loud bang is a fault: the mute or the mains detector does not work ([docs/03](../docs/03-wiring-harness.md#troubleshooting--oscillation-bangs-burnt-parts)).
  Without them this circuit gives 25 V after a power cut of some seconds (errata #66). Do the last lines of the form with the load resistor before you connect the loudspeaker.
- Loud hum and a cone that stands out: `C_out` is shorted, 12 V DC is on the loudspeaker. Switch off at once; no fuse opens in time.

## Trim

Normally nothing: the source resistors stay 2.2 kΩ.

| Reading | What to do |
|---|---|
| Drain (`Q1D`, `Q2D`, `QRD`) 8.5 to 14 V | nothing |
| 14 to 15 V | nothing: a weak JFET, it works |
| below 8.5 V | 3.3 kΩ instead of 2.2 kΩ, then 4.7 kΩ: `R_s1` for `Q1D`, `R_s2` for `Q2D`, `R_rec2` for `QRD` |
| above 15 V | another JFET, not a smaller resistor |
| 16.5 to 17 V | no current: a joint, the resistor or the JFET |
| Tremolo too weak: largest to smallest level at `TREM` below 4 **on an oscilloscope** (step 6), or by ear (step 10). A meter may show 3 on a good board | solder 1.1 kΩ across `R_e`, which stays on the board (together 330 Ω). Still too shallow: 430 Ω in place of the 1.1 kΩ (together 225 Ω) |

## The hand-soldered board (`production/tht/`)

- Its drawing is [this one](tht/cambridge_reverb_tht-assembly.pdf). There is no `PGND` point: use the `CT` pad of `T1`. `R_gnd` is a wire link
  too (0.6 mm).
- Of the table in step 1 only the right-hand column applies.
- The JFETs are MMBF5457 on adapters, or J113. With J113 the levels are up to 1.4 times higher.
- More tremolo depth: 330 Ω, then 220 Ω, in place of `R_e`.
- There is no `J_CHS`: with insulated jacks the bond starts at the `GND` point beside `+33V5`.

## What the first board has to answer

The simulation cannot settle these points. Write them down:

| Question | Expected | Your reading |
|---|---|---|
| Mains voltage, read on a plug-in power meter | 108 to 132 V | |
| `+33V5` at rest / at full power | 33.2 V / 29.9 V | |
| `Q1D` / `Q2D` / `QRD` | 8.5 to 14 V | |
| Scope at `PA_OUT`, no signal and 4 V peak (1 W), with the load. Then plug out, load off, once more: any oscillation? | none | |
| Scope at `SPK`, 8 Ω resistor: peak at switch-on from cold | about 0.5 V, 2 V at most | |
| The same after 1, 3 and 10 seconds off | about 0.5 V, 2 V at most | |
| The same after a quarter of a second off, a loud tone until then | about 2 V, 3 V at most | |
| Hum at `SPK`, VOLUME 0 | below 1 mV, 3 mV at most | |
| Scope at `TREM`, DEPTH full, SPEED slowest: largest divided by smallest level | about 8 | |
| Heatsink beside the tab, after half an hour of loud playing | up to 20 K above the air with the one on the parts list, 30 K with a smaller one | |
