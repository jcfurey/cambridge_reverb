### Ground and parasitics audit — `cambridge_reverb_smd.kicad_pcb` (170 × 105 mm)

| Layer | Role | Track length (mm) |
|---|---|---:|
| `F.Cu` | signal | 2815 |
| `In1.Cu` | GND plane | — |
| `In2.Cu` | signal | 2946 |
| `B.Cu` | GND plane | — |

Tracks on a plane layer: **0**.

| Plane | Copper coverage | Pieces | Openings | Longer than 5 mm | Longest openings (length × width mm, at) |
|---|---:|---:|---:|---:|---|
| `In1.Cu` | 94.5 % | 1 | 304 | **1** | 10.05 × 2.95 `FS1`; 4.95 × 2.95 `J_IN1`; 4.95 × 2.95 `J_IN2`; 4.95 × 2.95 `POT_REV`; 4.95 × 2.95 `POT_VOL` |
| `B.Cu` | 91.2 % | 1 | 257 | **11** | 15.15 × 2.5 `FS1`; 10.05 × 2.5 `REV1`; 8.25 × 3.5 `POT_REV`; 7.55 × 2.5 `POT_BASS`; 7.55 × 2.5 `POT_DPT` |

| Check | Measured | Rule |
|---|---:|---|
| Copper to board edge, per layer | F.Cu 0.5, In1.Cu 0.5, In2.Cu 1.93, B.Cu 0.5 mm | ≥ 0.5 mm here (JLCPCB: ≥ 0.2 mm from a routed edge, ± 0.2 mm on the edge itself; ≥ 0.4 mm from a V-cut) |
| Top pour to the nearest trace of another net | 0.50 mm (`+17V`) | ≥ 0.5 mm (2.4 × the 0.21 mm to the plane) |
| Top pour to the nearest HiZ trace | 1.00 mm (`BUFIN`) | ≥ 1 mm |
| Top pour | 59.9 % of the board in 43 piece(s) | every piece tied to the planes (unconnected pieces are removed by the fill) |
| Perimeter ground fence | 94 vias, median pitch 5 mm, largest gap 21.9 mm (5 gaps over 10 mm) | 5 mm pitch; gaps only at the corner holes and the wiring pads |
| Ground vias, whole board | 336 (1.88 per cm²) | — |
| Furthest point from a ground via | 13.7 mm (near `TP_LFO`), mean 3.2 mm | λ/10 in FR4: 14 mm at 1 GHz, 7.5 mm at 1.9 GHz |
| SMD ground pads with a ground via within 3.5 mm | 27 of 27 | all |

**Capacitance to ground** (trace over its plane + pads + vias; ± 30 %): the 25 nets with the lowest corner of 72. Impedances and changes in level are calculated from the board's part values at the worst control setting; the input trace works like a little more guitar cable (470 pF are assumed).

| Net | C (pF) | F.Cu (mm) | In2 (mm) | pads | vias | node impedance | corner | change in level |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `MIDSW` | 11.1 | 20 | 31 | 3 | 2 | 140 k | 103 kHz | 0.00 dB at 5 kHz |
| `DRVP` | 8.5 | 27 | 24 | 3 | 2 | 112 k | 167 kHz | -0.04 dB at 20 kHz |
| `GYP` | 5.0 | 8 | 12 | 3 | 1 | 177 k | 181 kHz | -0.04 dB at 20 kHz |
| `GYA` | 5.5 | 17 | 4 | 3 | 2 | 140 k | 205 kHz | 0.00 dB at 1 kHz |
| `FS_MRB` | 36.1 | 79 | 103 | 8 | 1 | 16.8 k | 263 kHz | -0.05 dB at 20 kHz |
| `BUFIN` | 7.5 | 33 | 13 | 3 | 2 | 52.3 k | 405 kHz | -0.01 dB at 20 kHz |
| `JOUT` | 9.8 | 53 | 14 | 3 | 1 | 34 k | 480 kHz | -0.04 dB at 20 kHz |
| `MRB_OUT` | 17.3 | 32 | 54 | 4 | 1 | 16.8 k | 548 kHz | -0.02 dB at 20 kHz |
| `JWT` | 8.0 | 31 | 22 | 2 | 1 | 33.9 k | 589 kHz | -0.03 dB at 20 kHz |
| `TONE_OUT` | 17.6 | 19 | 93 | 5 | 0 | 15.3 k | 591 kHz | -0.26 dB at 20 kHz |
| `FX_RET` | 11.7 | 2 | 54 | 2 | 1 | 21.6 k | 631 kHz | -0.18 dB at 20 kHz |
| `DRMX` | 14.8 | 21 | 43 | 3 | 5 | 15.3 k | 704 kHz | -0.22 dB at 20 kHz |
| `MRB_T` | 13.1 | 80 | 0 | 8 | 0 | 16.8 k | 726 kHz | -0.01 dB at 20 kHz |
| `QRD` | 17.3 | 52 | 37 | 4 | 1 | 11.2 k | 825 kHz | 0.00 dB at 20 kHz |
| `TREM_OUT` | 16.8 | 94 | 0 | 4 | 0 | 8.9 k | 1063 kHz | 0.00 dB at 20 kHz |
| `OBUF_P` | 3.2 | 16 | 0 | 4 | 0 | 44.8 k | 1107 kHz | -0.09 dB at 20 kHz |
| `TREM_S` | 15.8 | 46 | 30 | 3 | 4 | 8.9 k | 1130 kHz | 0.00 dB at 20 kHz |
| `MID` | 13.6 | 11 | 53 | 4 | 1 | 9.91 k | 1181 kHz | 0.01 dB at 5 kHz |
| `Q2D` | 11.9 | 33 | 21 | 5 | 2 | 9.42 k | 1422 kHz | -0.02 dB at 20 kHz |
| `GUITAR_IN` | 7.5 | 40 | 9 | 4 | 0 | 13.9 k | 1515 kHz | -0.30 dB at 5 kHz |
| `PREAMP_OUT` | 11.1 | 6 | 43 | 3 | 2 | 9.42 k | 1524 kHz | -0.02 dB at 20 kHz |
| `TANK_OUT` | 8.6 | 1 | 48 | 3 | 1 | 11.7 k | 1576 kHz | 0.03 dB at 5 kHz |
| `FS_REV` | 8.8 | 64 | 0 | 3 | 0 | 11.2 k | 1620 kHz | 0.00 dB at 5 kHz |
| `WET` | 5.8 | 42 | 0 | 2 | 0 | 14.6 k | 1871 kHz | 0.00 dB at 20 kHz |
| `Q1D` | 8.3 | 7 | 26 | 4 | 2 | 9.78 k | 1966 kHz | 0.00 dB at 20 kHz |

All nets together: **-1.40 dB** at 20 kHz, guitar to loudspeaker, volume and reverb 0.5, bass 1, treble 1, mid cut (limit 2.5 dB; 1.5 dB for one net).

**Inverting inputs** (capacitance costs phase margin there):

- LM1875 pin 2: 2.2 pF of copper against 9.57 k (R_fb and R_gain) take 1.8 degrees at 239 kHz, where its loop gain is 1 (limit 5 degrees).
- Mixer: 4.8 pF of copper against 23.1 k are made up for by 0.6 pF across R_mixfb; C_mixfb has 33 pF.

Lowest corner: `MIDSW` at 103 kHz (0.00 dB); largest change by one net: `GUITAR_IN`, -0.30 dB at 5 kHz.
