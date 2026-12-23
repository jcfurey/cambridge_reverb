### Ground and parasitics audit — `cambridge_reverb.kicad_pcb` (190 × 115 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2739 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 3497 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 93.5 % | 1 | 513 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `J_IN3`; 4.95 × 2.95 `POT_REV` |
| `B.Cu` | 88.4 % | 1 | 424 | **11** | 15.15 × 2.6 `FS1`; 10.05 × 2.6 `REV1`; 7.65 × 2.6 `POT_BASS`; 7.65 × 2.6 `POT_DPT`; 7.65 × 2.6 `POT_SPD_A` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 2.1, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 62.0 % of the board in 36 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 104 vias, median pitch 5 mm, largest gap 25 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 373 (1.71 per cm²) | — |
| Furthest point from a ground via | 13.3 mm (near `L1`), mean 3.4 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 0 of 0 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 71. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `GYP` | 8.5 | 3 | 34 | 3 | 1 | 177 k | 106 kHz | -0.06 dB at 20 kHz |
| `DRVP` | 12.5 | 95 | 0 | 3 | 0 | 112 k | 114 kHz | -0.05 dB at 20 kHz |
| `MIDSW` | 8.6 | 4 | 36 | 3 | 0 | 140 k | 132 kHz | 0.00 dB at 5 kHz |
| `FS_MRB` | 37.1 | 147 | 57 | 6 | 1 | 16.8 k | 256 kHz | -0.05 dB at 20 kHz |
| `GYA` | 4.2 | 12 | 6 | 3 | 0 | 140 k | 271 kHz | 0.00 dB at 1 kHz |
| `BUFIN` | 8.6 | 9 | 45 | 3 | 0 | 52.3 k | 355 kHz | -0.02 dB at 20 kHz |
| `MRB_OUT` | 20.5 | 16 | 87 | 4 | 0 | 16.8 k | 464 kHz | -0.02 dB at 20 kHz |
| `TONE_OUT` | 21.3 | 74 | 71 | 5 | 1 | 15.3 k | 489 kHz | -0.32 dB at 20 kHz |
| `JOUT` | 9.4 | 31 | 26 | 3 | 2 | 34 k | 499 kHz | -0.04 dB at 20 kHz |
| `JWT` | 8.1 | 37 | 18 | 2 | 1 | 33.9 k | 578 kHz | -0.03 dB at 20 kHz |
| `OBUF_P` | 6.1 | 0 | 32 | 4 | 0 | 44.8 k | 586 kHz | -0.17 dB at 20 kHz |
| `OBUF_IN` | 13.4 | 23 | 52 | 2 | 6 | 16.8 k | 710 kHz | -0.01 dB at 20 kHz |
| `GUITAR_IN` | 15.3 | 106 | 9 | 4 | 0 | 14.4 k | 719 kHz | -0.66 dB at 5 kHz |
| `DRMX` | 11.2 | 17 | 39 | 3 | 0 | 15.3 k | 929 kHz | -0.17 dB at 20 kHz |
| `TREM_OUT` | 18.5 | 26 | 68 | 4 | 0 | 8.9 k | 965 kHz | 0.00 dB at 20 kHz |
| `MRB_T` | 9.8 | 12 | 43 | 6 | 0 | 16.8 k | 967 kHz | -0.01 dB at 20 kHz |
| `TANK_OUT` | 13.9 | 50 | 39 | 3 | 3 | 11.7 k | 978 kHz | 0.04 dB at 5 kHz |
| `TREM_S` | 16.4 | 95 | 0 | 3 | 0 | 8.9 k | 1089 kHz | 0.00 dB at 20 kHz |
| `MID` | 14.3 | 53 | 22 | 4 | 0 | 9.91 k | 1126 kHz | 0.01 dB at 5 kHz |
| `QRD` | 11.5 | 43 | 15 | 4 | 1 | 11.2 k | 1235 kHz | 0.00 dB at 20 kHz |
| `PREAMP_OUT` | 12.8 | 24 | 42 | 3 | 0 | 9.42 k | 1324 kHz | -0.02 dB at 20 kHz |
| `Q2D` | 12.4 | 47 | 16 | 5 | 0 | 9.42 k | 1361 kHz | -0.02 dB at 20 kHz |
| `QRG` | 11.0 | 49 | 15 | 4 | 4 | 10.2 k | 1413 kHz | 0.03 dB at 5 kHz |
| `WET` | 7.6 | 51 | 3 | 2 | 1 | 14.6 k | 1431 kHz | 0.00 dB at 20 kHz |
| `FX_RET` | 4.0 | 0 | 17 | 2 | 0 | 21.6 k | 1844 kHz | -0.06 dB at 20 kHz |

All nets together: **-1.50 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1 (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 3.0 pF of copper against 9.57 k (R_fb and R_gain) take 2.5 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 22.5 pF of copper against 23.1 k are made up for by 2.9 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `GYP` at 106 kHz (-0.06 dB); largest change by one net: `GUITAR_IN`, -0.66 dB at 5 kHz.
