# Vox Cambridge Reverb — Part 6c: Noise, Hum, Crosstalk and Thermal Models

> How much does the amplifier hiss and hum, what on the board disturbs what, how deep is the tremolo, and how hot do the parts get?
> Everything here is simulated, or calculated from the board files. Nothing has been measured.
> How to run the simulations and how far to trust them: [`spice/README.md`](../spice/README.md).

For comparison: full output is 9.0 W, which is 8.5 V at the loudspeaker.

## 1. Noise — `spice/noise_frontend.cir`

Hiss at the loudspeaker, 20 Hz to 20 kHz, guitar plugged in, REVERB at 0:

| Build | At the loudspeaker | Below full output |
|---|---:|---:|
| **As built, VOLUME full** | [0.55 mV](../spice/results/noise_frontend.txt "build=as_built volume=1 rail=quiet ... loudspeaker=") | [83.8 dB](../spice/results/noise_frontend.txt "build=as_built volume=1 rail=quiet ... rms,") |
| As built, VOLUME at 0 | 0.22 mV | 91.6 dB |
| With the optional capacitors `C_s1` and `C_s2` | 6.4 mV | 62.5 dB |
| Without `C_adj`, `R_pre` and `C_pre` | 17.4 mV | 53.8 dB |

- With REVERB full as well, the hiss is [0.91 mV](../spice/results/full_amp.txt "noise.VOLUME_full_REVERB_full ="). While the MRB button is pressed it is
  [0.68 mV](../spice/results/full_amp.txt "noise.VOLUME_full_MRB =") (REVERB at 0).
- The simulation of the whole amplifier (`spice/full_amp.py`) comes to the same result within 0.01 mV.
- About half of the hiss comes from the guitar's own resistance and the two 2.2 M resistors at the input. A little more than a third comes from the op-amps, tone controls and mixers. The JFETs hardly matter.
- The JFET stages pass on every noise of their supply. `C_adj`, `R_pre` and `C_pre` keep the noise of the LM317 away from them. Without these three the amplifier would hiss 30 dB louder ([errata #21](errata.md)).

## 2. Hum — `spice/ac_hum_psrr.cir`

The supply `+33V5` carries a little ripple: 0.038 V at rest, 0.21 V at full output. It has three ways to the loudspeaker (120 Hz):

| Way | What stops it | At rest | At full output |
|---|---|---:|---:|
| `R_bias1` / `R_bias2`, which set the LM1875 to half the supply | they are fed from `VREG_IN`, behind `R_27V`, `C_filt1` and `C_filt2`; and `C_bref` | under 0.001 mV | 0.002 mV |
| LM317 and preamp | `C_filt1`, `C_filt2`, the LM317, `R_pre` and `C_pre` | under 0.001 mV | 0.002 mV |
| the supply pin of the LM1875 | the chip itself | 0.02 mV | 0.10 mV |
| **all three together** | | [**0.02 mV**](../spice/results/ac_hum_psrr.txt "path=typical_sum ... idle=") | 0.1 mV |
| all three, with an LM1875 that only just meets its data sheet | | [2.2 mV](../spice/results/ac_hum_psrr.txt "path=lm1875_guaranteed ... idle=") | 12 mV |

The last line matters. A typical LM1875 suppresses the ripple at its supply pin by 94 dB; the data sheet promises only 52 dB.
That figure refers to the input of the chip, so its gain of 23 comes on top. Nothing on the board can help with this; another LM1875 can.

[`kicad/reports/ground-smd.md`](../kicad/reports/ground-smd.md) does the same sum for 50 Hz mains and adds the ground copper of the finished board.
With a typical chip it stays below 0.1 mV: too quiet to hear one metre away. With a chip at the limit of its data sheet it is 3 mV. Trust these figures within a factor of two.

**If your amplifier hums, suspect the wiring first.** The wiring is not in these figures, and mistakes there are far worse than anything on the board.
A centre tap that also touches the chassis, for example, gives more than 10 mV.
[`kicad/reports/loops-smd.md`](../kicad/reports/loops-smd.md) lists such mistakes in sections 5 and 6; [Part 3](03-wiring-harness.md) says how to wire it.

## 3. Tremolo depth — `spice/tran_tremolo_depth.cir`

An oscillator (the LFO) drives the LED in the vactrol through `Q_trem`. The vactrol's light-dependent resistor then pulls the signal down.
Level at `TREM` against `BLEND`, SPEED at 85 % of its travel (2.9 Hz):

| DEPTH | Loudest / quietest | Depth | LED |
|---|---:|---:|---|
| 0 | −2.0 / −2.1 dB | 0.1 dB | 0.5 mA, steady |
| half | −0.8 / −3.8 dB | 3.0 dB | 1.1 mA peak |
| full | −0.8 / −16.8 dB | [**16.0 dB**](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=") | 5.1 mA peak |
| tremolo off at the pedal | −0.8 dB | 0 | off |

**The vactrol decides how deep the tremolo gets.** Its makers print typical curves but no limits. At full depth:

| Vactrol | Slowest speed | 2.9 Hz | Fastest speed |
|---|---:|---:|---:|
| like the table in the data sheet | 17.9 dB | 16.0 dB | 13.7 dB |
| like the typical curve of the Xvive part | 16.7 dB | 15.4 dB | 13.9 dB |
| after a day with its LED off | 20.5 dB | 18.6 dB | 16.3 dB |
| after a day with its LED at 40 mA | 12.7 dB | 10.8 dB | 8.6 dB |
| half / twice the resistance of the data sheet's table | | 21.3 / 11.2 dB | |

The cell remembers how much light it had in the last day. Here the LED averages 2 mA at most, so a real cell lies between those two rows.
(The worst curve in the data sheet, 50 °C and a day at 40 mA, would leave only 3 to 6 dB. This amplifier does not get there.)

So expect 11 to 21 dB. **If yours is too shallow, change `R_e`.** With a vactrol of twice the resistance:

| `R_e` | Depth | LED peak (40 mA allowed) |
|---|---:|---:|
| 470 Ω, as built | 11.2 dB | 5.1 mA |
| 330 Ω | 14.7 dB | 7.1 mA |
| 220 Ω | 18.9 dB | 10.3 mA |

These things are normal:

- Tremolo on with DEPTH at 0 is about 1 dB quieter than tremolo off at the pedal. The LED never goes quite dark.
- In the first minute after switching on the sound is 1 to 3 dB quieter, until `C_dpt` and `C_drv` are charged.
- Most of the effect lies in the last quarter of the DEPTH pot.
- `LED_rate` does not visibly blink. It is part of the oscillator: do not leave it out, and do not use it as a check. Check at the test point `LFO` ([`production/BRING-UP.md`](../production/BRING-UP.md)).

## 4. Crosstalk on the routed boards — `kicad/gen/crosstalk_audit.py`

Two tracks side by side are a small capacitor. The audit looks at every pair of nets with copper within 8 mm of each other on one layer.
It takes the capacitance from a field calculation, 30 % on the safe side, and puts it into the circuit of the board. Then it checks four things:

| What could happen | Limit |
|---|---|
| a signal comes back round the amplifier; at 0 dB it would oscillate | −10 dB |
| the reverb drive gets past the springs | 12 dB below what the springs deliver |
| transformer and ripple reach the loudspeaker | 0.01 mV |
| the tremolo oscillator reaches the loudspeaker | 0.3 mV |

Both boards stay inside all four limits, with and without `C_s1` and `C_s2`. The check program (`kicad/gen/verify.py`) refuses a board that does not. The figures are in [`kicad/reports/crosstalk-smd.md`](../kicad/reports/crosstalk-smd.md) and [`crosstalk-tht.md`](../kicad/reports/crosstalk-tht.md).

Three things keep it that way:

- A ground plane lies 0.2 mm under the top layer, so tracks couple to the plane and not to each other.
- Clearance rules: tracks with the loudspeaker's current keep 0.4 mm from signal tracks (THT board 0.6 mm). The reverb drive keeps 0.6 mm from the reverb return (THT board 0.8 mm). They are in the `.kicad_dru` file of each board.
- `kicad/gen/pull_apart.py` lays a track again if it runs too close to another one for what the two carry ([errata #64](errata.md)).

The wires off the board are not in this audit. The cables to the reverb tank must be shielded ([Part 3](03-wiring-harness.md)).

## 5. Thermal — `spice/tran_thermal_lm1875.cir`

### LM1875

Temperature inside the chip in °C, in air of 25 / 40 / 55 °C. The tab is insulated with greased mica. The limit is 150 °C.

| Heatsink | Worst steady tone into 8 Ω, 10 W of heat | ... into 4 Ω at 120 V, 13.4 W | ... into 4 Ω at 132 V, 16.2 W | Loud music, 4 W | At rest, 2.3 W (132 V mains) |
|---:|---|---|---|---|---|
| **1.7 K/W** | 78 / 93 / 108 | [96](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=13.4 W ... C=") / 111 / 126 | 111 / 126 / [141](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=16.2 W ... C=110.9 / 125.9 /") | 46 / 61 / 76 | 37 / 52 / 67 |
| 2.5 K/W | 86 / 101 / 116 | [107](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=13.4 W ... C=") / 122 / 137 | 124 / 139 / 154 | 49 / 64 / 79 | 39 / 54 / 69 |
| 4 K/W | 101 / [116](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=4 K/W heat=10 W ... =101 /") / 131 | 127 / 142 / 157 | 148 / 163 / 178 | 55 / 70 / 85 | 43 / 58 / 73 |
| 6 K/W | 121 / 136 / 151 | 154 / 169 / 184 | 181 / 196 / 211 | 63 / 78 / 93 | 47 / 62 / 77 |
| 8 K/W | 141 / 156 / 171 | | | 71 / 86 / 101 | 52 / 67 / 82 |

- **2.5 K/W or better with the original loudspeaker of 4 Ω, 4 K/W with one of 8 Ω.** The heatsink on the parts list (`HS_LM1875`) has about 1.7 K/W with black fins: with it the chip stays below its limit in every case of this table. Above 4 K/W (4 Ω) or 6 K/W (8 Ω) a long loud note can switch the chip off.
- The 1.7 K/W, and the other sizes in [Part 5](05-thermal-placement.md#the-heatsink-of-the-lm1875), are calculated: natural convection between upright fins (Bar-Cohen and Rohsenow), radiation, and the way of the heat through the base to the ends, with the chip 40 mm off the middle and half of the back covered. For the Wakefield 641K and the Fischer SK 85 the same calculation comes within a tenth of the makers' curves.
- The 10 W need three things at once: 132 V mains, a steady tone at about half output, and a loudspeaker whose voice coil is still cold. Once the coil is warm it is about 9 W. At 120 V it is 8.3 W at most. Into a resistor of 8 Ω it would be 8.6 and 7.1 W: a cold loudspeaker has only 6.5 to 6.8 Ω between 400 Hz and 1 kHz.
- A loud set of ten minutes, one minute of the worst tone and one of music in turn, with 4 K/W in air of 40 °C: at most [106 °C](../spice/results/tran_thermal_lm1875.txt "loud_set ... highest="). After the first minute it is 89 °C. With the heatsink on the parts list and 4 Ω, 13.4 W and 6 W in turn, it is at most [97 °C](../spice/results/tran_thermal_lm1875.txt "loud_set_4ohm ... highest=").
- The heatsink warms up slowly. Judge it after half an hour: of the 23 K the worst tone makes in the end, the one on the parts list has [12 K](../spice/results/tran_thermal_lm1875.txt "continuous_4ohm ... after 600 s=") after ten minutes and [21 K](../spice/results/tran_thermal_lm1875.txt "continuous_4ohm ... 1800 s=") after thirty.
- The data sheet gives two values for the resistance between chip and tab: 2 K/W, used here, and 3 K/W. With 3 K/W the first column is 10 °C hotter.

How the chip is mounted, and why its tab must be insulated from the heatsink: [Part 5](05-thermal-placement.md). It also says what a silicone pad in place of the mica may change.

### The other parts

| Part | Heat | What it needs |
|---|---|---|
| LM317 | 0.33 W, 0.41 W at 132 V mains | No heatsink: at most about 20 °C warmer than the air. Its tab carries +17 V and must not touch anything |
| Bridge rectifier | about 0.5 W at full output | Nothing |
| Transformer AS-0524 (50 VA) | about 36 VA drawn at full output into 8 Ω, 53 VA into 4 Ω | Do not take a smaller one: 50 VA, 1 A for each half of the winding. For hours of overdriven playing into 4 Ω a larger one: [Part 9](09-transformers-magnetics.md) |

## 6. What changed in the design because of this part

The reasons are in [`errata.md`](errata.md):

- #21 and #66: the parts against hiss and hum of the supply (`C_adj`, `R_pre`, `C_pre`, `C_bref`), and the bias of the LM1875 taken from the filtered rail.
- #22 and #48: the driver of the tremolo LED, and a DEPTH control that really goes down to zero.
- #54: the insulated tab and the size of the heatsink.
- #64: two tracks on the THT board that ran too close together.
