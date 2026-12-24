### Ground and parasitics audit — `cambridge_reverb_smd.kicad_pcb` (170 × 105 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2508 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 2372 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 94.6 % | 1 | 286 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `POT_REV`; 4.95 × 2.95 `POT_VOL` |
| `B.Cu` | 91.3 % | 1 | 241 | **10** | 15.15 × 2.5 `FS1`; 10.05 × 2.5 `REV1`; 7.55 × 2.5 `POT_BASS`; 7.55 × 2.5 `POT_DPT`; 7.55 × 2.5 `POT_SPD_B` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 1.93, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 63.4 % of the board in 46 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 94 vias, median pitch 5 mm, largest gap 21.9 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 346 (1.94 per cm²) | — |
| Furthest point from a ground via | 12.3 mm (near `L1`), mean 3.1 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 31 of 31 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 80. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `MRB_G` | 3.6 | 17 | 0 | 3 | 0 | 623 k | 72 kHz | 0.00 dB at 20 kHz |
| `GYP` | 7.7 | 16 | 15 | 3 | 3 | 177 k | 117 kHz | -0.06 dB at 20 kHz |
| `MIDSW` | 6.7 | 34 | 0 | 3 | 0 | 140 k | 171 kHz | 0.00 dB at 5 kHz |
| `GYA` | 2.6 | 9 | 0 | 3 | 0 | 140 k | 438 kHz | 0.00 dB at 1 kHz |
| `BUFIN` | 5.8 | 7 | 25 | 3 | 1 | 52.3 k | 523 kHz | -0.01 dB at 20 kHz |
| `JWT` | 8.7 | 3 | 50 | 2 | 1 | 33.9 k | 541 kHz | -0.03 dB at 20 kHz |
| `DRVP` | 2.0 | 9 | 0 | 3 | 0 | 112 k | 703 kHz | -0.01 dB at 20 kHz |
| `TONE_OUT` | 14.4 | 51 | 42 | 5 | 1 | 15.3 k | 720 kHz | -0.22 dB at 20 kHz |
| `FX_RET` | 9.2 | 52 | 0 | 2 | 0 | 21.6 k | 804 kHz | -0.14 dB at 20 kHz |
| `QRD` | 16.5 | 38 | 46 | 4 | 1 | 11.2 k | 862 kHz | 0.00 dB at 20 kHz |
| `JOUT` | 5.2 | 21 | 9 | 3 | 1 | 34 k | 897 kHz | -0.02 dB at 20 kHz |
| `MID` | 17.6 | 32 | 55 | 4 | 2 | 9.91 k | 911 kHz | 0.01 dB at 5 kHz |
| `Q2D` | 16.2 | 57 | 24 | 5 | 2 | 9.42 k | 1044 kHz | -0.02 dB at 20 kHz |
| `TREM_OUT` | 16.6 | 29 | 48 | 4 | 3 | 9.01 k | 1062 kHz | 0.00 dB at 20 kHz |
| `OBUF_P` | 2.9 | 13 | 0 | 4 | 0 | 43.7 k | 1261 kHz | -0.08 dB at 20 kHz |
| `TANK_OUT` | 10.1 | 2 | 57 | 3 | 1 | 11.7 k | 1349 kHz | 0.03 dB at 5 kHz |
| `GUITAR_IN` | 8.4 | 47 | 9 | 4 | 0 | 13.9 k | 1359 kHz | -0.34 dB at 5 kHz |
| `PREAMP_OUT` | 11.1 | 15 | 33 | 3 | 3 | 9.42 k | 1525 kHz | -0.02 dB at 20 kHz |
| `Q1D` | 9.3 | 35 | 10 | 4 | 1 | 9.78 k | 1756 kHz | 0.00 dB at 20 kHz |
| `WMX` | 5.1 | 27 | 0 | 2 | 0 | 14.6 k | 2133 kHz | 0.00 dB at 20 kHz |
| `JWB` | 12.2 | 88 | 0 | 4 | 0 | 4.82 k | 2715 kHz | 0.00 dB at 20 kHz |
| `JB` | 12.1 | 77 | 6 | 3 | 2 | 4.83 k | 2717 kHz | 0.01 dB at 20 kHz |
| `TREM_S` | 5.2 | 25 | 0 | 3 | 0 | 9.01 k | 3373 kHz | 0.00 dB at 20 kHz |
| `Q1G` | 3.4 | 18 | 0 | 4 | 0 | 14 k | 3381 kHz | -0.14 dB at 5 kHz |
| `JA` | 9.3 | 13 | 43 | 3 | 1 | 4.83 k | 3559 kHz | 0.00 dB at 20 kHz |

All nets together: **-0.90 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1, mid cut (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 2.2 pF of copper against 9.57 k (R_fb and R_gain) take 1.8 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 11.3 pF of copper against 23.1 k are made up for by 1.5 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `MRB_G` at 72 kHz (0.00 dB); largest change by one net: `GUITAR_IN`, -0.34 dB at 5 kHz.
