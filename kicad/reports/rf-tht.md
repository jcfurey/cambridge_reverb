### Ground and parasitics audit — `cambridge_reverb.kicad_pcb` (190 × 115 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 3091 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 3840 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 93.2 % | 1 | 557 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `J_IN3`; 4.95 × 2.95 `POT_REV` |
| `B.Cu` | 87.8 % | 1 | 454 | **13** | 15.15 × 2.6 `FS1`; 10.05 × 2.6 `REV1`; 8.9 × 3.85 `POT_DPT`; 8.6 × 2.9 `POT_SPD_A`; 7.65 × 2.6 `POT_BASS` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 2.1, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 59.0 % of the board in 41 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 104 vias, median pitch 5 mm, largest gap 25 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 354 (1.62 per cm²) | — |
| Furthest point from a ground via | 14.4 mm (near `LED_lim`), mean 3.6 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 0 of 0 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 76. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `MIDSW` | 14.8 | 18 | 55 | 3 | 1 | 140 k | 77 kHz | 0.01 dB at 5 kHz |
| `DRVP` | 13.2 | 54 | 34 | 3 | 2 | 112 k | 108 kHz | -0.06 dB at 20 kHz |
| `GYP` | 6.5 | 0 | 29 | 3 | 0 | 177 k | 139 kHz | -0.05 dB at 20 kHz |
| `FS_MRB` | 35.8 | 185 | 15 | 6 | 2 | 16.8 k | 265 kHz | -0.05 dB at 20 kHz |
| `GYA` | 3.6 | 0 | 13 | 3 | 0 | 140 k | 319 kHz | 0.00 dB at 1 kHz |
| `TONE_OUT` | 27.7 | 148 | 54 | 5 | 1 | 15.3 k | 375 kHz | -0.41 dB at 20 kHz |
| `JOUT` | 11.3 | 24 | 43 | 3 | 3 | 34 k | 415 kHz | -0.04 dB at 20 kHz |
| `MRB_OUT` | 16.0 | 33 | 49 | 4 | 0 | 16.8 k | 593 kHz | -0.02 dB at 20 kHz |
| `OBUF_IN` | 13.1 | 53 | 39 | 2 | 1 | 16.8 k | 722 kHz | -0.01 dB at 20 kHz |
| `GUITAR_IN` | 15.0 | 103 | 9 | 4 | 0 | 14.4 k | 733 kHz | -0.65 dB at 5 kHz |
| `OBUF_P` | 4.6 | 18 | 8 | 4 | 0 | 44.8 k | 765 kHz | -0.13 dB at 20 kHz |
| `JWT` | 5.5 | 0 | 33 | 2 | 0 | 33.9 k | 847 kHz | -0.02 dB at 20 kHz |
| `MRB_T` | 11.2 | 61 | 12 | 6 | 0 | 16.8 k | 849 kHz | -0.01 dB at 20 kHz |
| `MID` | 17.8 | 7 | 76 | 4 | 2 | 9.91 k | 903 kHz | 0.01 dB at 5 kHz |
| `QRD` | 15.3 | 23 | 52 | 4 | 1 | 11.2 k | 931 kHz | 0.00 dB at 20 kHz |
| `TANK_OUT` | 14.5 | 33 | 63 | 3 | 1 | 11.7 k | 937 kHz | 0.05 dB at 5 kHz |
| `TREM_OUT` | 17.8 | 21 | 68 | 4 | 0 | 8.9 k | 1007 kHz | 0.00 dB at 20 kHz |
| `BUFIN` | 2.6 | 13 | 0 | 3 | 0 | 52.3 k | 1168 kHz | 0.00 dB at 20 kHz |
| `TREM_S` | 14.3 | 5 | 66 | 3 | 0 | 8.9 k | 1252 kHz | 0.00 dB at 20 kHz |
| `FS_REV` | 10.5 | 17 | 45 | 3 | 2 | 11.2 k | 1362 kHz | 0.00 dB at 5 kHz |
| `Q2D` | 12.3 | 29 | 30 | 5 | 0 | 9.42 k | 1378 kHz | -0.02 dB at 20 kHz |
| `WET` | 7.5 | 57 | 0 | 2 | 0 | 14.6 k | 1449 kHz | 0.00 dB at 20 kHz |
| `PREAMP_OUT` | 11.2 | 19 | 37 | 3 | 0 | 9.42 k | 1507 kHz | -0.02 dB at 20 kHz |
| `QRG` | 8.9 | 62 | 0 | 4 | 0 | 10.2 k | 1758 kHz | 0.02 dB at 5 kHz |
| `Q1D` | 8.5 | 30 | 12 | 4 | 0 | 9.77 k | 1925 kHz | 0.00 dB at 20 kHz |

All nets together: **-1.50 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1, mid cut (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 3.6 pF of copper against 9.57 k (R_fb and R_gain) take 3.0 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 15.5 pF of copper against 23.1 k are made up for by 2.0 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `MIDSW` at 77 kHz (0.01 dB); largest change by one net: `GUITAR_IN`, -0.65 dB at 5 kHz.
