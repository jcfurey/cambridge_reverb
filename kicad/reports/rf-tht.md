### Ground and parasitics audit — `cambridge_reverb.kicad_pcb` (190 × 115 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2799 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 3847 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 93.5 % | 1 | 536 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `J_IN3`; 4.95 × 2.95 `POT_REV` |
| `B.Cu` | 88.3 % | 1 | 436 | **12** | 15.15 × 2.6 `FS1`; 10.05 × 2.6 `REV1`; 8.8 × 2.6 `POT_VOL`; 7.65 × 2.6 `POT_BASS`; 7.65 × 2.6 `POT_DPT` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 2.1, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 61.8 % of the board in 34 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 104 vias, median pitch 5 mm, largest gap 25 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 354 (1.62 per cm²) | — |
| Furthest point from a ground via | 15.1 mm (near `R_rf2`), mean 3.6 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 0 of 0 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 72. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `DRVP` | 19.7 | 65 | 67 | 3 | 3 | 112 k | 72 kHz | -0.08 dB at 20 kHz |
| `MIDSW` | 13.9 | 39 | 33 | 3 | 1 | 140 k | 82 kHz | 0.01 dB at 5 kHz |
| `GYP` | 6.6 | 0 | 29 | 3 | 0 | 177 k | 137 kHz | -0.05 dB at 20 kHz |
| `FS_MRB` | 41.1 | 118 | 101 | 6 | 2 | 16.8 k | 231 kHz | -0.06 dB at 20 kHz |
| `GYA` | 3.5 | 0 | 13 | 3 | 0 | 140 k | 321 kHz | 0.00 dB at 1 kHz |
| `TONE_OUT` | 21.9 | 65 | 86 | 5 | 0 | 15.3 k | 474 kHz | -0.33 dB at 20 kHz |
| `MRB_OUT` | 17.5 | 49 | 41 | 4 | 1 | 16.8 k | 542 kHz | -0.02 dB at 20 kHz |
| `MRB_T` | 13.7 | 17 | 66 | 6 | 0 | 16.8 k | 693 kHz | -0.01 dB at 20 kHz |
| `JOUT` | 6.7 | 0 | 39 | 3 | 0 | 34 k | 695 kHz | -0.03 dB at 20 kHz |
| `GUITAR_IN` | 15.3 | 105 | 9 | 4 | 0 | 14.4 k | 721 kHz | -0.66 dB at 5 kHz |
| `OBUF_P` | 4.9 | 8 | 17 | 4 | 0 | 44.8 k | 728 kHz | -0.14 dB at 20 kHz |
| `JWT` | 5.9 | 17 | 19 | 2 | 1 | 33.9 k | 798 kHz | -0.02 dB at 20 kHz |
| `MID` | 16.6 | 71 | 17 | 4 | 1 | 9.91 k | 969 kHz | 0.01 dB at 5 kHz |
| `OBUF_IN` | 9.1 | 70 | 0 | 2 | 0 | 16.8 k | 1041 kHz | -0.01 dB at 20 kHz |
| `TANK_OUT` | 12.8 | 28 | 44 | 3 | 5 | 11.7 k | 1063 kHz | 0.04 dB at 5 kHz |
| `QRD` | 12.7 | 43 | 23 | 4 | 0 | 11.2 k | 1121 kHz | 0.00 dB at 20 kHz |
| `BUFIN` | 2.6 | 13 | 0 | 3 | 0 | 52.3 k | 1168 kHz | 0.00 dB at 20 kHz |
| `TREM_OUT` | 15.1 | 22 | 54 | 4 | 0 | 8.9 k | 1183 kHz | 0.00 dB at 20 kHz |
| `PREAMP_OUT` | 13.4 | 0 | 65 | 3 | 0 | 9.42 k | 1259 kHz | -0.02 dB at 20 kHz |
| `FS_REV` | 10.9 | 67 | 9 | 3 | 1 | 11.2 k | 1307 kHz | 0.00 dB at 5 kHz |
| `TREM_S` | 13.6 | 17 | 45 | 3 | 3 | 8.9 k | 1320 kHz | 0.00 dB at 20 kHz |
| `Q2D` | 12.7 | 12 | 48 | 5 | 0 | 9.42 k | 1330 kHz | -0.02 dB at 20 kHz |
| `WET` | 7.6 | 57 | 0 | 2 | 0 | 14.6 k | 1439 kHz | 0.00 dB at 20 kHz |
| `QRG` | 10.1 | 73 | 0 | 4 | 0 | 10.2 k | 1542 kHz | 0.03 dB at 5 kHz |
| `Q1D` | 8.8 | 15 | 26 | 4 | 0 | 9.77 k | 1851 kHz | 0.00 dB at 20 kHz |

All nets together: **-1.40 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1 (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 3.0 pF of copper against 9.57 k (R_fb and R_gain) take 2.5 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 14.2 pF of copper against 23.1 k are made up for by 1.8 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `DRVP` at 72 kHz (-0.08 dB); largest change by one net: `GUITAR_IN`, -0.66 dB at 5 kHz.
