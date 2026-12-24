# Ground-return audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

Board 170 x 105 mm. Signal-ground copper on F.Cu, In1.Cu, B.Cu, joined by 346 ground vias, solved on a 0.25 mm grid; the routed ground nets as the tracks they are (728151 nodes in all). Gains and impedances from the board's own part values, all controls at maximum. Calculated, not measured: copper resistances are good to about 10 %, the hum figures to a factor of two.

Ground system: GND, PGND, SPK_N, TANK_G -- 4 nets, joined only by R_spk_rtn (SPK_N - PGND) and R_gnd (SPK_N - GND) and R_tg (TANK_G - GND). The planes carry signal ground only.

## The rectifier

24-0-24 V, 50 VA toroid (AnTek AS-0524: 25 V per half without load, 1.72 ohm per half winding), 50 Hz:

| | average | charging current, peak | rms (through F1) | ripple on the reservoir |
|---|---:|---:|---:|---:|
| idle | 0.10 A | 0.83 A | 0.26 A | 53 mV rms |
| full sine power | 0.64 A | 2.8 A | 1.2 A | 290 mV rms |
| driven into clipping | 0.90 A | 3.6 A | 1.6 A | 390 mV rms |

At idle the ripple drives 0.51 mA rms through the 100 R pre-filter into C_filt1 / C_filt2 -- the one supply current that returns through the planes.

## Hum at the loudspeaker at idle, uV rms

| what the ripple goes through | standard build | with C_s1 / C_s2 fitted |
|---|---:|---:|
| the ground copper, as charging pulses | < 0.1 | < 0.1 |
| the planes and R_gnd, as the pre-filter's current; R_gnd = 0 / 20 / 50 mohm | 0.54 / 9.5 / 25 | 0.76 / 9.9 / 25 |
| the LM1875's bias divider, R_bias1 / R_bias2 with C_bref | 0.58 | 0.58 |
| the LM317 (64 dB, the older die) and what the preamp does with it | 0.94 | 5.8 |
| the LM1875 itself, typical chip (95 dB) | 21 | 21 |
| **all of it, typical chip**, R_gnd = 0 / 20 / 50 mohm | **23 / 30 / 45** | **27 / 26 / 41** |
| all of it with an LM1875 at the data sheet's tested limit (52 dB) | 3000 | 3000 |

What dominates with a typical chip: the pre-filter's ripple current through the planes and R_gnd. A chip at the tested limit would by itself be 3 mV, more than everything the layout does; the typical one is 43 dB better. R_gnd is a 0 ohm chip (50 mohm at most, typically 20), which is why its line is a range. What comes over it partly cancels what comes through the bias divider, so the sum falls where that line rises.

In sound, with a loudspeaker of 97 dB / W / m: about -13 dB(A) at 1 m (with C_s1 / C_s2 -13), -106 dB below full power.

## What one ampere of each current does

| current | from - to | between the two pads | at the loudspeaker, 100 Hz (standard / C_s1, C_s2) | largest shares, each against the feedback ground |
|---|---|---:|---:|---|
| reservoir charging pulses, centre-tapped transformer (default build) | C_main.2 - T1.2 | 20 mohm | < 0.1 uV / < 0.1 uV | none over 0.1 uV |
| reservoir charging pulses, single winding + JP_BR fitted | C_main.2 - JP_BR.2 | 25 mohm | < 0.1 uV / < 0.1 uV | none over 0.1 uV |
| ripple current of the 100 R / 2000 uF pre-filter | C_filt1.2 - C_main.2 | 32 mohm | 19 mV / 19 mV | `J_IN1.2` 110 mV, `C_s1.2` 110 mV, `C_rec_byp.2` 22 mV |
| loudspeaker return, positive half-cycle (supply -> IC -> speaker -> reservoir) | LS1.2 - C_main.2 | 41 mohm | -- | 30 mohm in series with the loudspeaker |
| loudspeaker return, negative half-cycle (C_out -> IC ground pin -> speaker) | LS1.2 - IC_PA.3 | 65 mohm | -- | 30 mohm in series with the loudspeaker |

## Loudspeaker current fed back into the amplifier

Gain round the loop through the ground copper, 50 Hz to 20 kHz: -107 dB (with C_s1 / C_s2 -107 dB). The LM1875's ground pin moves with the loudspeaker current; the chip rejects that by 83 dB typically and 52 dB at the tested limit, which makes -99 dB and -72 dB. 0 dB would oscillate; below -40 dB it changes nothing by more than 1 %.
