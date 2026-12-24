### Ground and parasitics audit — `cambridge_reverb_smd.kicad_pcb` (170 × 105 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2839 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 2854 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 94.5 % | 1 | 308 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `POT_REV`; 4.95 × 2.95 `POT_VOL` |
| `B.Cu` | 91.2 % | 1 | 264 | **10** | 15.15 × 2.5 `FS1`; 10.05 × 2.5 `REV1`; 7.55 × 2.5 `POT_BASS`; 7.55 × 2.5 `POT_DPT`; 7.55 × 2.5 `POT_SPD_B` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 1.93, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 59.2 % of the board in 52 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 94 vias, median pitch 5 mm, largest gap 21.9 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 331 (1.85 per cm²) | — |
| Furthest point from a ground via | 14.8 mm (near `L1`), mean 3.2 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 27 of 27 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 73. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `GYP` | 7.0 | 11 | 20 | 3 | 1 | 177 k | 129 kHz | -0.05 dB at 20 kHz |
| `DRVP` | 8.3 | 61 | 0 | 3 | 0 | 112 k | 171 kHz | -0.03 dB at 20 kHz |
| `MIDSW` | 6.2 | 31 | 0 | 3 | 0 | 140 k | 184 kHz | 0.00 dB at 5 kHz |
| `FS_MRB` | 35.9 | 140 | 50 | 8 | 1 | 16.8 k | 264 kHz | -0.05 dB at 20 kHz |
| `GYA` | 2.4 | 8 | 0 | 3 | 0 | 140 k | 484 kHz | 0.00 dB at 1 kHz |
| `MRB_T` | 15.9 | 104 | 0 | 8 | 0 | 16.8 k | 595 kHz | -0.02 dB at 20 kHz |
| `OBUF_P` | 5.9 | 39 | 0 | 4 | 0 | 44.8 k | 599 kHz | -0.17 dB at 20 kHz |
| `TONE_OUT` | 17.2 | 87 | 31 | 5 | 1 | 15.3 k | 604 kHz | -0.26 dB at 20 kHz |
| `BUFIN` | 4.8 | 32 | 0 | 3 | 0 | 52.3 k | 631 kHz | -0.01 dB at 20 kHz |
| `MRB_OUT` | 14.4 | 40 | 31 | 4 | 1 | 16.8 k | 661 kHz | -0.02 dB at 20 kHz |
| `DRMX` | 14.5 | 29 | 32 | 3 | 7 | 15.3 k | 717 kHz | -0.22 dB at 20 kHz |
| `JWT` | 6.5 | 22 | 17 | 2 | 2 | 33.9 k | 721 kHz | -0.03 dB at 20 kHz |
| `FX_RET` | 8.7 | 50 | 0 | 2 | 0 | 21.6 k | 845 kHz | -0.13 dB at 20 kHz |
| `MID` | 15.8 | 32 | 49 | 4 | 0 | 9.91 k | 1013 kHz | 0.01 dB at 5 kHz |
| `TREM_S` | 17.5 | 36 | 51 | 3 | 2 | 8.9 k | 1024 kHz | 0.00 dB at 20 kHz |
| `TREM_OUT` | 17.1 | 29 | 55 | 4 | 1 | 8.9 k | 1044 kHz | 0.00 dB at 20 kHz |
| `QRD` | 13.4 | 68 | 3 | 4 | 1 | 11.2 k | 1065 kHz | 0.00 dB at 20 kHz |
| `JOUT` | 4.2 | 27 | 0 | 3 | 0 | 34 k | 1125 kHz | -0.02 dB at 20 kHz |
| `Q2D` | 14.4 | 78 | 0 | 5 | 0 | 9.42 k | 1177 kHz | -0.02 dB at 20 kHz |
| `RF1` | 7.8 | 10 | 26 | 3 | 5 | 14 k | 1457 kHz | -0.31 dB at 5 kHz |
| `WET` | 7.4 | 47 | 4 | 2 | 1 | 14.6 k | 1473 kHz | 0.00 dB at 20 kHz |
| `TANK_OUT` | 8.6 | 13 | 35 | 3 | 2 | 11.7 k | 1589 kHz | 0.03 dB at 5 kHz |
| `GUITAR_IN` | 7.1 | 25 | 15 | 4 | 1 | 13.9 k | 1610 kHz | -0.29 dB at 5 kHz |
| `Q1D` | 10.0 | 54 | 0 | 4 | 0 | 9.78 k | 1624 kHz | 0.00 dB at 20 kHz |
| `FS_REV` | 8.8 | 63 | 0 | 3 | 0 | 11.2 k | 1627 kHz | 0.00 dB at 5 kHz |

All nets together: **-1.40 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1, mid cut (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 2.2 pF of copper against 9.57 k (R_fb and R_gain) take 1.8 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 6.3 pF of copper against 23.1 k are made up for by 0.8 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `GYP` at 129 kHz (-0.05 dB); largest change by one net: `RF1`, -0.31 dB at 5 kHz.
