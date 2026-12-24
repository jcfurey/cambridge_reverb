### Ground and parasitics audit — `cambridge_reverb.kicad_pcb` (190 × 115 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2325 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 3249 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 93.3 % | 1 | 532 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `J_IN3`; 4.95 × 2.95 `POT_REV` |
| `B.Cu` | 87.9 % | 1 | 441 | **11** | 15.15 × 2.6 `FS1`; 10.05 × 2.6 `REV1`; 7.65 × 4.1 `POT_TREB`; 7.65 × 2.6 `POT_BASS`; 7.65 × 2.6 `POT_DPT` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 2.1, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 65.7 % of the board in 19 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 104 vias, median pitch 5 mm, largest gap 25 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 373 (1.71 per cm²) | — |
| Furthest point from a ground via | 13.8 mm (near `C_mrb_450`), mean 3.4 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 0 of 0 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 79. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `MRB_G` | 3.4 | 0 | 12 | 3 | 0 | 623 k | 75 kHz | 0.00 dB at 20 kHz |
| `GYP` | 8.4 | 17 | 24 | 3 | 0 | 177 k | 108 kHz | -0.06 dB at 20 kHz |
| `MIDSW` | 9.1 | 4 | 39 | 3 | 0 | 140 k | 126 kHz | 0.00 dB at 5 kHz |
| `GYA` | 4.2 | 20 | 0 | 3 | 0 | 140 k | 269 kHz | 0.00 dB at 1 kHz |
| `DRVP` | 2.7 | 9 | 4 | 3 | 0 | 112 k | 524 kHz | -0.01 dB at 20 kHz |
| `JWT` | 8.1 | 0 | 51 | 2 | 0 | 33.9 k | 579 kHz | -0.03 dB at 20 kHz |
| `GUITAR_IN` | 17.6 | 54 | 59 | 4 | 3 | 14.4 k | 627 kHz | -0.75 dB at 5 kHz |
| `TONE_OUT` | 15.1 | 62 | 41 | 5 | 0 | 15.3 k | 690 kHz | -0.22 dB at 20 kHz |
| `JOUT` | 5.9 | 26 | 12 | 3 | 0 | 34 k | 788 kHz | -0.02 dB at 20 kHz |
| `TREM_OUT` | 21.6 | 53 | 61 | 4 | 0 | 9.01 k | 816 kHz | -0.01 dB at 20 kHz |
| `OBUF_P` | 4.1 | 4 | 15 | 4 | 0 | 43.7 k | 887 kHz | -0.11 dB at 20 kHz |
| `MID` | 14.0 | 4 | 63 | 4 | 0 | 9.91 k | 1147 kHz | 0.01 dB at 5 kHz |
| `BUFIN` | 2.6 | 13 | 0 | 3 | 0 | 52.3 k | 1168 kHz | 0.00 dB at 20 kHz |
| `Q2D` | 14.3 | 18 | 51 | 5 | 0 | 9.42 k | 1179 kHz | -0.02 dB at 20 kHz |
| `TANK_OUT` | 9.7 | 26 | 39 | 3 | 0 | 11.7 k | 1399 kHz | 0.03 dB at 5 kHz |
| `QRD` | 9.8 | 38 | 12 | 4 | 0 | 11.2 k | 1462 kHz | 0.00 dB at 20 kHz |
| `FX_RET` | 4.9 | 0 | 22 | 2 | 0 | 21.6 k | 1510 kHz | -0.07 dB at 20 kHz |
| `Q1D` | 10.7 | 36 | 18 | 4 | 0 | 9.77 k | 1517 kHz | 0.00 dB at 20 kHz |
| `PREAMP_OUT` | 10.2 | 15 | 33 | 3 | 1 | 9.42 k | 1656 kHz | -0.01 dB at 20 kHz |
| `Q1G` | 6.4 | 32 | 8 | 4 | 0 | 14.5 k | 1705 kHz | -0.28 dB at 5 kHz |
| `WMX` | 5.0 | 27 | 0 | 2 | 0 | 14.6 k | 2176 kHz | 0.00 dB at 20 kHz |
| `WET` | 4.7 | 23 | 5 | 2 | 1 | 14.6 k | 2327 kHz | 0.00 dB at 20 kHz |
| `JWB` | 13.1 | 39 | 46 | 4 | 1 | 4.82 k | 2512 kHz | 0.00 dB at 20 kHz |
| `JA` | 12.9 | 22 | 55 | 3 | 3 | 4.83 k | 2557 kHz | 0.00 dB at 20 kHz |
| `Q2G` | 6.3 | 30 | 11 | 3 | 0 | 9.77 k | 2590 kHz | 0.00 dB at 20 kHz |

All nets together: **-1.40 dB** at 5 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1 (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 3.6 pF of copper against 9.57 k (R_fb and R_gain) take 3.0 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 7.6 pF of copper against 23.1 k are made up for by 1.0 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `MRB_G` at 75 kHz (0.00 dB); largest change by one net: `GUITAR_IN`, -0.75 dB at 5 kHz.
