### Ground and parasitics audit — `cambridge_reverb_smd.kicad_pcb` (170 × 105 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2908 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 3138 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 94.5 % | 1 | 310 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `POT_REV`; 4.95 × 2.95 `POT_VOL` |
| `B.Cu` | 91.1 % | 1 | 264 | **11** | 15.15 × 2.5 `FS1`; 10.05 × 3.75 `REV1`; 7.55 × 2.5 `POT_BASS`; 7.55 × 2.5 `POT_DPT`; 7.55 × 2.5 `POT_SPD_B` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 1.93, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 59.3 % of the board in 47 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 94 vias, median pitch 5 mm, largest gap 21.9 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 330 (1.85 per cm²) | — |
| Furthest point from a ground via | 15.2 mm (near `L1`), mean 3.2 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 28 of 28 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 77. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `GYP` | 7.1 | 12 | 20 | 3 | 1 | 177 k | 127 kHz | -0.05 dB at 20 kHz |
| `MIDSW` | 6.2 | 31 | 0 | 3 | 0 | 140 k | 184 kHz | 0.00 dB at 5 kHz |
| `DRVP` | 7.0 | 21 | 21 | 3 | 1 | 112 k | 203 kHz | -0.03 dB at 20 kHz |
| `FS_MRB` | 36.1 | 89 | 95 | 8 | 1 | 16.8 k | 262 kHz | -0.05 dB at 20 kHz |
| `GYA` | 2.3 | 7 | 0 | 3 | 0 | 140 k | 495 kHz | 0.00 dB at 1 kHz |
| `MRB_OUT` | 18.8 | 23 | 67 | 4 | 2 | 16.8 k | 505 kHz | -0.02 dB at 20 kHz |
| `BUFIN` | 5.6 | 23 | 7 | 3 | 2 | 52.3 k | 543 kHz | -0.01 dB at 20 kHz |
| `TONE_OUT` | 18.0 | 86 | 40 | 5 | 0 | 15.3 k | 578 kHz | -0.27 dB at 20 kHz |
| `OBUF_P` | 6.0 | 39 | 0 | 4 | 0 | 44.8 k | 595 kHz | -0.17 dB at 20 kHz |
| `MRB_T` | 15.4 | 100 | 0 | 8 | 0 | 16.8 k | 615 kHz | -0.02 dB at 20 kHz |
| `JOUT` | 6.8 | 14 | 23 | 3 | 2 | 34 k | 684 kHz | -0.03 dB at 20 kHz |
| `TREM_S` | 26.0 | 24 | 109 | 3 | 1 | 8.9 k | 687 kHz | -0.01 dB at 20 kHz |
| `FX_RET` | 9.3 | 53 | 0 | 2 | 0 | 21.6 k | 795 kHz | -0.14 dB at 20 kHz |
| `JWT` | 5.9 | 43 | 0 | 2 | 0 | 33.9 k | 802 kHz | -0.02 dB at 20 kHz |
| `TREM_OUT` | 19.8 | 40 | 59 | 4 | 1 | 8.9 k | 905 kHz | -0.01 dB at 20 kHz |
| `DRMX` | 10.9 | 35 | 16 | 3 | 3 | 15.3 k | 950 kHz | -0.16 dB at 20 kHz |
| `MID` | 15.9 | 32 | 49 | 4 | 0 | 9.91 k | 1012 kHz | 0.01 dB at 5 kHz |
| `QRD` | 12.0 | 66 | 0 | 4 | 0 | 11.2 k | 1190 kHz | 0.00 dB at 20 kHz |
| `Q2D` | 13.2 | 39 | 25 | 5 | 1 | 9.42 k | 1283 kHz | -0.02 dB at 20 kHz |
| `GUITAR_IN` | 8.5 | 48 | 9 | 4 | 0 | 13.9 k | 1352 kHz | -0.34 dB at 5 kHz |
| `FS_REV` | 10.3 | 7 | 55 | 3 | 1 | 11.2 k | 1382 kHz | 0.00 dB at 5 kHz |
| `Q1D` | 11.6 | 30 | 27 | 4 | 1 | 9.78 k | 1401 kHz | 0.00 dB at 20 kHz |
| `TANK_OUT` | 9.4 | 15 | 39 | 3 | 2 | 11.7 k | 1452 kHz | 0.03 dB at 5 kHz |
| `PREAMP_OUT` | 10.6 | 25 | 26 | 3 | 1 | 9.42 k | 1601 kHz | -0.01 dB at 20 kHz |
| `WET` | 6.3 | 46 | 0 | 2 | 0 | 14.6 k | 1731 kHz | 0.00 dB at 20 kHz |

All nets together: **-1.40 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1, mid cut (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 2.2 pF of copper against 9.57 k (R_fb and R_gain) take 1.8 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 7.3 pF of copper against 23.1 k are made up for by 0.9 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `GYP` at 127 kHz (-0.05 dB); largest change by one net: `GUITAR_IN`, -0.34 dB at 5 kHz.
