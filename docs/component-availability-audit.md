# Component availability, sockets, current draw and noise

Which parts are easy to get and which are not, what may replace them, what the supply has to deliver, and where the noise comes from. Stock and prices
change: they were last looked up on 23 December 2026. **Part numbers, prices and replacements are in `../bom/bom-smd-grouped.csv` and `../bom/bom-grouped.csv`;
buy from those lists.** Currents, powers and noise are simulated with the AS-0524 transformer at 120 V mains (`../spice/results/full_amp.txt`); nothing has been measured yet.

---
## 1. Availability, by tier

### Tier A: ordinary parts, several makers
| Part | Role | Notes |
|------|------|-------|
| **TL072** (IC1, IC2), **TL074** (IC3) | op-amps | TL072IP, CP or ACP, TL074ACN or CN. A quieter one that fits: OPA2134PA. **Not** an NE5532: its input current, through the 100 kΩ to 220 kΩ here, shifts the output of the tank driver by 0.5 V (2 V at worst) and adds hiss. **Not** a TL082: like an old TL072 its output jumps to the wrong end when an input gets too low (errata #46) |
| **LM317T** (U1) | 17 V regulator | any LM317 in a plain TO-220 case |
| **1N4007** (D1, D2, D_det, D_ref) | output clamps, mains detector | M7 is the same diode in an SMD case |
| **KBP410G** (BR1) | bridge | only the KBP case fits: four leads in line, 3.81 mm apart. No KBU or KBL bridge, and there are no holes for four single diodes |
| MMBT3904 / 2N3904 (Q_trem, Q_unmute), resistors, capacitors | | several makers. For the electrolytics the size counts: can and lead distance must match the holes (the list says which do) |

### Tier B: one maker, but in stock
| Part | Role | Risk, alternative |
|------|------|--------------------|
| **LM1875T/NOPB** (IC_PA) | power amplifier | Texas Instruments only. Order exactly this ending: other endings have leads that are formed differently (errata #44). HGSEMI makes an LM1875T with the same leads (LCSC C383068), untried here. A TDA2030A would need another circuit and another board. Buy a spare |
| **J113**, SMD: MMBFJ113 (Q_mute) | the mute | onsemi, in stock. Only this type: the mute is calculated for its cut-off voltage of 0.5 to 3 V |
| **Accutronics / Belton 4FB2A1C** (REV1) | reverb tank | only if the original is unfit. Its input is a coil of about 200 Ω DC; 1475 Ω is its impedance at 1 kHz. A 4FB3A1A or 4FB3A1B has the same coils and a longer decay, but is made to lie flat (Part 9) |
| **AnTek AS-0524** (T1) | transformer | only if the original is unfit (Part 3 and Part 9 say how to test it) |
| **Dunlop Fasel FL-02R** (L1) | MRB coil, 0.5 H | only if the original toroid is gone: two in series, beside the board |

### Tier C: watch list
| Part | Role | Why it is a risk | What to do |
|------|------|-----------------|--------|
| **VTL5C1** (VTL1) | tremolo optocoupler | PerkinElmer stopped making it; Xvive makes the only one, and no large distributor has it | **Order it first**, and buy two. Two dealers for amplifier parts had it; the parts lists name them. An NSL-32SR3 does not work in its place: its cell has a much lower resistance |
| **MMBF5457** (Q1, Q2, Q_rec) | JFETs | the leaded 2N5457 is no longer made. The MMBF5457 is, by onsemi, with a long factory lead time (55 weeks) | on the SMD board JLCPCB places it (`jlc_parts.py --check` asks for the stock). For the hand-soldered board buy two spares. **J113** works too, without changing R_s: 24 dB in place of 21. **Not** a J112 (its working point can lie outside the range), **not** an LSK170 (gate and source are exchanged) |

---
## 2. Sockets
- **IC1, IC2 (DIP-8) and IC3 (DIP-14) go into sockets** with machined pins. The pads are the same with and without a socket, and the first power-up needs the
  op-amps out of their sockets ([`../production/BRING-UP.md`](../production/BRING-UP.md)).
- **IC_PA** is never put into a socket. The heatsink is fastened to the chassis, the IC is screwed to it, and only then soldered (Part 5).
- **U1** is soldered. It stands free on the board.

---
## 3. Current draw and power

### `+17V`
| Load | Current |
|------|--------:|
| Q1, Q2, Q_rec, 0.5 mA each | 1.5 mA |
| IC1, IC2 (TL072), 2.8 mA each | 5.6 mA |
| IC3 (TL074) | 5.6 mA |
| three dividers 4.7 kΩ + 4.7 kΩ that make 8.5 V | 5.4 mA |
| R_reg1 and R_reg2, which set the voltage | 5.2 mA |
| LED in VTL1: 0.5 mA with DEPTH at 0, peaks of 5 mA at full depth | 0.5 mA |
| **Together** (simulated: [24.2 mA](../spice/results/full_amp.txt "idle.120V.F2 =")) | **24 mA** |

- **LM317:** 13.7 V × 24 mA = [0.33 W](../spice/results/full_amp.txt "idle.120V.LM317_power ="), 0.41 W at 132 V mains. No heatsink.
- **Least load:** an LM317 needs up to 10 mA to hold its voltage. Without the op-amps about 13 mA are left, so it works during the first tests too.

### `VREG_IN`
R_27V (100 Ω) and the two 1000 µF capacitors behind it filter what reaches the LM317, and keep the current pulses of the power amplifier away from it. 2.4 V drop across
the resistor; `VREG_IN` has [30.7 V](../spice/results/full_amp.txt "dc.120V.VREG_IN ="). The name R_27V is a leftover: there is no 27 V rail.

If something behind R_27V is shorted, 0.3 A flow and the resistor takes 9 W. The resettable fuse F2 in front of it opens after about ten seconds (errata #51).

### `+33V5`
- LM1875 at rest: [60 mA](../spice/results/full_amp.txt "idle.120V.LM1875_current ="), 2 W.
- Full power is [9.0 W](../spice/results/full_amp.txt "power.120V.sustained =") sustained into 8 Ω. The rail then sags from 33.2 V to
  [29.9 V](../spice/results/full_amp.txt "power.120V.rail_mean =") and F1 carries 0.55 A on average, 1.04 A rms (T1.6A, errata #33).
- Into the original loudspeaker of 4 Ω it is [13.3 W](../spice/results/full_amp.txt "power4.120V.sustained ="); F1 then carries [1.56 A](../spice/results/full_amp.txt "power4.120V.F1_rms =") rms. The peak current of the LM1875,
  overdriven at 132 V mains, is [3.56 A](../spice/results/full_amp.txt "power4.132V.LM1875_peak_current ="); its limiter starts at 4 A, at 3 A in the weakest chip the data sheet allows: that one clips a little earlier, nothing else.
- Heat in the LM1875 at worst, with a loudspeaker and a steady tone at about half output: [8.3 W](../spice/results/full_amp.txt "power.120V.LM1875_dissipation_worst_loudspeaker =") with 8 Ω, [13.4 W](../spice/results/full_amp.txt "power4.120V.LM1875_dissipation_worst_loudspeaker =") with 4 Ω;
  10 and 16 W at 132 V mains while its voice coil is still cold. Heatsink: 2.5 K/W or better for 4 Ω, up to 4 K/W for 8 Ω; the parts list has 1.7 (Part 5).
- **Transformer:** at full power the AS-0524 delivers about 36 VA of its 50 VA into 8 Ω and 53 VA into 4 Ω. Do not take a smaller one: 2 × 24 V, 50 VA, 1 A per half.
- The bridge (4 A) runs cool.

---
## 4. Noise

Hiss at the loudspeaker with a guitar plugged in: [0.55 mV](../spice/results/noise_frontend.txt "build=as_built volume=1 rail=quiet ... loudspeaker=") with VOLUME full up,
[83.8 dB](../spice/results/noise_frontend.txt "build=as_built volume=1 rail=quiet ... rms,") below full power; 0.22 mV with VOLUME at 0. Hum from the supply at rest:
[0.013 mV](../spice/results/full_amp.txt "hum.idle =") with a typical LM1875, up to 2.2 mV with one that only just meets its data sheet. Another chip helps then, nothing on the board does.
Where it all comes from: [Part 6c](06c-noise-hum-crosstalk-thermal.md).

What keeps it low, and must stay:
- the filters behind the LM317 (`C_adj`, `R_pre`, `C_pre`) and in the bias of the power amplifier (`C_filt1`, `C_filt2`, `C_bref`), errata #21 and #66;
- the ground planes with the single star at `SPK_N` (errata #32): add no other ground connection;
- metal-film resistors, C0G or film capacitors in the signal path;
- the four 100 nF capacitors at the bridge (`C101` to `C104`), against switching noise;
- short, shielded wires to the input jacks, the shield connected as Part 3 says;
- the wires: signals on one side of the board, transformer and loudspeaker on the other.

A little more than a third of the hiss arises in the op-amps, tone controls and mixer. Quieter op-amps in IC1 and IC2 (OPA2134PA) take away a part of that; how much has
not been simulated.
