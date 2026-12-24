# Ground-loop audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

Calculated from the board file, not measured. Tracks as they are, planes on a 0.25 mm grid, gains from the board's own part values with all controls at maximum; "hot" = with the optional source-bypass capacitors C_s1 / C_s2 fitted.

## 1. Closed loops in the routed copper

97 routed nets checked, side-by-side contact included (signal ground is a mesh by design and is not one of them). **None contains a closed loop.**

## 2. The big current loops, through the actual tracks

| loop | enclosed area | copper in the loop | its resistance (limit) | narrowest copper | thinnest via |
|---|---:|---:|---:|---|---|
| reservoir charging, half-cycle 1 | 1.1 cm2 | 114 mm | 54 mohm (80) | 0.023 mm2: 1.5 mm on In2.Cu in AC1 at (132, 84) | 0.034 mm2: 0.6 mm drill in AC1 at (140, 81) |
| reservoir charging, half-cycle 2 | 1.3 cm2 | 97 mm | 48 mohm (80) | 0.023 mm2: 1.5 mm on In2.Cu in AC2 at (158, 77) | none in the way |
| loudspeaker, positive half (reservoir -> IC -> speaker -> reservoir) | 7.6 cm2 | 251 mm | 160 mohm (250) | 0.023 mm2: 1.5 mm on In2.Cu in +33V5 at (122, 6) | 0.034 mm2: 0.6 mm drill in SPK_N at (119, 64) |
| loudspeaker, negative half (C_out -> IC -> speaker) | 2.6 cm2 | 195 mm | 130 mohm (250) | 0.023 mm2: 1.5 mm on In2.Cu in PGND at (124, 17) | 0.034 mm2: 0.6 mm drill in SPK_N at (119, 64) |

The copper sections are per whole loop current; limits 0.02 mm2 in a track, 0.03 mm2 of plating in a via.
At idle (0.24 A rms of ripple current) the charging loop makes 0.0062 uT at 10 cm. For scale: the mains transformer's own stray field there is of the order of 1 uT (toroid) to 10-50 uT (EI core).

### Power ground as a star at the reservoir

Charging current from `T1.2` to the reservoir's minus (`C_main.2`) runs over 20 mohm of its own. Copper it shares with the other power-ground pads (limit 1 mohm): `IC_PA.3` 0, `R_spk_rtn.2` 0, `C_byp1.2` 0, `C_byp2.2` 0, `C_zobel.2` 0, `D2.2` 0, `R_bleed.2` 0, `TP_PGND.1` 0.

Charging current from `JP_BR.2` to the reservoir's minus (`C_main.2`) runs over 25 mohm of its own. Copper it shares with the other power-ground pads (limit 1 mohm): `IC_PA.3` 0, `R_spk_rtn.2` 0, `C_byp1.2` 0, `C_byp2.2` 0, `C_zobel.2` 0, `D2.2` 0, `R_bleed.2` 0, `TP_PGND.1` 0.

## 3. Decoupling, along the copper

Lengths are those of the track between the pads; what runs inside a pad or a via, about 1 mm each time, is not counted.

| loop at the LM1875 | copper per leg (limit) | enclosed area (limit) |
|---|---:|---:|
| C_byp1 | 0.7 + 0.7 mm (10) | 0.06 cm2 (0.5) |
| C_byp2 | 5 + 5 mm (12) | 0.19 cm2 (1) |
| Zobel | 9.2 + 1.4 + 12.5 mm (20) | 0.31 cm2 (1) |

| supply pin | nearest capacitor | along the rail (limit) | ground pin to capacitor, over the plane (limit) |
|---|---|---:|---:|
| IC1.8 | C_byp4 (100nF/100V) | 2.1 mm (30) | 14.9 mm (25) |
| IC2.8 | C_byp5 (100nF/100V) | 7.3 mm (30) | 12.6 mm (25) |
| IC3.4 | C_byp3 (100nF/100V) | 8.5 mm (30) | 13.2 mm (25) |
| U1.3 | C_reg_in (10uF/50V) | 4.3 mm (25) | -- |
| U1.2 | C_reg_out1 (22uF/50V) | 7.4 mm (35) | -- |

## 4. Copper under the mounting hardware

| hole | from the board edges | nearest copper to its centre |
|---|---:|---|
| H1 | 5 / 5 mm | B.Cu 3.8 mm, F.Cu 3.8 mm, In1.Cu 2.1 mm, In2.Cu 4.1 mm |
| H2 | 5 / 5 mm | B.Cu 3.8 mm, F.Cu 3.8 mm, In1.Cu 2.1 mm, In2.Cu 4.7 mm |
| H3 | 5 / 5 mm | B.Cu 3.8 mm, F.Cu 3.8 mm, In1.Cu 2.1 mm, In2.Cu 4.1 mm |
| H4 | 5 / 5 mm | B.Cu 3.8 mm, F.Cu 3.8 mm, In1.Cu 2.1 mm, In2.Cu 4.2 mm |

Outer layers need 3.5 mm (a 7 mm washer); the inner plane cannot be touched.

The clips of the fuse holder are bare metal and lie flat on the board. Copper of another net on the component side under a clip, or within 0.3 mm of it: `F1.1` (VRAW) none; `F1.2` (+33V5) none.

## 5. Wiring mistakes, simulated

One off-board connection added to the board as built; same supply ripple, same speaker current.

| | hum at the speaker, idle (standard / hot) | speaker current fed back through the grounds (standard / hot) |
|---|---:|---:|
| **as built** | 30 uV / 26 uV | -104 dB / -104 dB |
| LM1875 tab bare on the chassis (IC_PA.3 - J_IN1.2, 10 mohm) | 100 uV / 1.1 mV | -31 dB / -8 dB |
| metal speaker jack on the chassis (LS1.2 - J_IN1.2, 10 mohm) | 77 uV / 780 uV | -34 dB / -11 dB |
| transformer centre tap also to the chassis (T1.2 - J_IN1.2, 10 mohm) | 13 mV / 200 mV | -36 dB / -12 dB |
| chassis bonded twice (jacks AND the chassis pad) (J_CHS.1 - J_IN1.2, 5 mohm) | 29 uV / 34 uV | -104 dB / -104 dB |
| both reverb-cable shields soldered (the tank joins them) (REV1.2 - REV1.4, 40 mohm) | 30 uV / 26 uV | -104 dB / -104 dB |

0 dB is oscillation. Within about 10 % and 1 dB of what a finer grid gives; the wiring's own resistance is assumed, and the real one decides.

- *LM1875 tab bare on the chassis:* the tab is pin 3 = power ground; with the chassis also on signal ground at the jacks it bridges the star.
- *metal speaker jack on the chassis:* the speaker's return terminal reaches signal ground a second way.
- *transformer centre tap also to the chassis:* the charging pulses get a second way home, through the chassis and the input ground.
- *chassis bonded twice (jacks AND the chassis pad):* part of the pre-filter's ripple current takes the way over the input jack -- and it is a loop for stray fields, see the next table.
- *both reverb-cable shields soldered (the tank joins them):* not a mistake while R_tg is fitted: its 10 ohm keep the loop open.

## 6. Loops that close off the board

A stray field drives a current round any closed ground loop. Reference field: 1 uT at 50 Hz through 100 cm2 of loop = 3.1 uV (a toroid at 10-15 cm; an EI core is 10-50 times that).

| loop, IF it is closed | pads, resistance on the board | whole loop | per mA, through the board's copper (hot) | per mA, in the off-board conductor that carries signal (hot) | at the speaker for the reference field (hot) | keep it open by |
|---|---|---:|---:|---:|---:|---|
| two input-jack sleeves joined by a metal panel | J_IN1.2 - J_IN2.2, 1.7 mohm | 12 mohm | 230 uV (2.7 mV) | 1.3 mV (16 mV), 5 mohm | **420 uV** (4.9 mV) | non-insulated jacks: ONE sleeve wire to the board (the panel joins the sleeves); insulated jacks: all three |
| the sleeves of input jacks 1 and 3 joined by the panel | J_IN1.2 - J_IN3.2, 1.9 mohm | 12 mohm | 270 uV (3 mV) | 1.3 mV (16 mV), 5 mohm | **420 uV** (4.9 mV) | as above |
| the two reverb-tank cable shields joined at the tank (4FB2A1C: both connectors grounded) | REV1.2 - REV1.4, 10000 mohm | 10000 mohm | 220 uV (220 uV) | 10 mV (10 mV), 40 mohm | **3.2 uV** (3.2 uV) | R_tg (10 ohm) in the input shield's return: solder both shields, run the two cables together |
| the same with R_tg bridged by a wire | REV1.2 - REV1.4, 33 mohm | 110 mohm | 220 uV (220 uV) | 10 mV (10 mV), 40 mohm | **280 uV** (280 uV) | leave R_tg alone |
| chassis bonded at the input jacks and again at the chassis pad | J_IN1.2 - J_CHS.1, 2.4 mohm | 12 mohm | 290 uV (3.2 mV) | 1.3 mV (16 mV), 5 mohm | **410 uV** (4.7 mV) | ONE chassis bond: the jacks if they are not insulated, otherwise the chassis pad |
| footswitch cable shield / DIN shell on the chassis | FS1.4 - J_IN1.2, 2.5 mohm | 12 mohm | 300 uV (3.2 mV) | -- | **74 uV** (810 uV) | DIN pins 4-6 are the pedal's commons; do not tie them to the connector shell |
| volume-pot case soldered to its ground lug (case on the panel) | POT_VOL.1 - J_IN1.2, 2.5 mohm | 12 mohm | 290 uV (3.2 mV) | -- | **74 uV** (810 uV) | do not solder pot lugs to pot cases; the panel already holds the cases at chassis potential |
| reverb-pot case soldered to its ground lug | POT_REV.1 - J_IN1.2, 2.5 mohm | 12 mohm | 310 uV (3.3 mV) | -- | **79 uV** (820 uV) | as above |
