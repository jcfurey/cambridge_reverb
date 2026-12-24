# Offset audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

## 1. Track ends

| lands on | ends | off-centre | largest offset | touching with the end cap only |
|---|---:|---:|---:|---:|
| a pad | 721 | **0** | 0 mm | 0 |
| a via | 306 | **0** | 0 mm | 0 |
| another track | 1544 | **0** | 0 mm | 0 |

Free ends (land on nothing): 1.

## 2. Placement file

127 SMD footprints: largest distance between a footprint's origin (what the pick-and-place file reports) and the centre of its pads **0 mm**; off-centre: none; parts not at a multiple of 90 degrees: none.

Rotation added to KiCad's angle for JLCPCB's library, per package: C_0805_2012Metric +0 deg (20), C_1206_3216Metric +0 deg (20), D_SMA +0 deg (4), D_SOD-123 +0 deg (1), D_SOD-523 +0 deg (2), R_0805_2012Metric +0 deg (71), R_1206_3216Metric +0 deg (2), SOT-23 +180 deg (5), SOT-23_MMBT3904_as_EBC +180 deg (2). These are the commonly used offsets, not a guarantee: JLCPCB's placement preview is the check.

## 3. DC paths

101 nets, read from the board. Without a DC path: none.

Defined only while the loudspeaker is connected: none.

Defined only while the reverb tank is connected: `TANK_IN`, `TANK_OUT`, `TKDRV`.

## 4. Voltage drop along the supply traces (DC operating point)

| rail | from | to | load | trace resistance | drop with every load on |
|---|---|---|---:|---:|---:|
| `+33V5` | C_main.1 | IC_PA.5 (LM1875 at full sine power (70 mA idle, 2 A peaks)) | 640 mA | 34 mohm | 22 mV |
| `+33V5` | C_main.1 | F2.1 (17 V rail with its dividers) | 26 mA | 16 mohm | 11 mV |
| `+33V5` | C_main.1 | R_bleed.1 (bleeder) | 3.3 mA | 12 mohm | 8.1 mV |
| `+33V5_F` | F2.2 | R_27V.1 (regulator pre-filter) | 26 mA | 2.1 mohm | 0.054 mV |
| `PGND` | C_main.2 | IC_PA.3 (LM1875 return) | 640 mA | 36 mohm | 23 mV |
| `PGND` | C_main.2 | R_spk_rtn.2 (signal-ground return through the star) | 27 mA | 6.1 mohm | 4.1 mV |
| `PGND` | C_main.2 | R_bleed.2 (bleeder return) | 3.3 mA | 15 mohm | 0.049 mV |
| `VREG_IN` | R_27V.2 | U1.3 (LM317 input) | 26 mA | 140 mohm | 3.8 mV |
| `VREG_IN` | R_27V.2 | R_bias1.1 (LM1875 bias divider) | 0.085 mA | 150 mohm | 3.5 mV |
| `+17V` | U1.2 | IC1.8 (reverb driver / mixer TL072) | 2.8 mA | 63 mohm | 0.97 mV |
| `+17V` | U1.2 | IC2.8 (LFO / output buffer TL072) | 2.8 mA | 99 mohm | 1.8 mV |
| `+17V` | U1.2 | IC3.4 (tone TL074) | 5.6 mA | 170 mohm | 2.3 mV |
| `+17V` | U1.2 | R_c.1 (vactrol LED (average with the tremolo on)) | 4 mA | 69 mohm | 1.3 mV |
| `+17V` | U1.2 | R_pre.1 (JFET rail) | 1.5 mA | 160 mohm | 2 mV |
| `+17V` | U1.2 | R_reg1.1 (LM317 divider) | 5.2 mA | 26 mohm | 0.14 mV |
| `+17V` | U1.2 | R_vbr1.1 (VBIAS_R divider) | 1.8 mA | 77 mohm | 0.98 mV |
| `+17V` | U1.2 | R_vbt1.1 (VBIAS_T divider) | 1.8 mA | 120 mohm | 2 mV |
| `+17V` | U1.2 | R_vb31.1 (VBIAS_3 divider) | 1.8 mA | 130 mohm | 2.1 mV |
| `+17V` | U1.2 | R_b1.1 (LED driver bias) | 0.089 mA | 63 mohm | 1.3 mV |
| `+17V_PRE` | R_pre.2 | R_d1.1 (Q1) | 0.5 mA | 51 mohm | 0.067 mV |
| `+17V_PRE` | R_pre.2 | R_d2.1 (Q2) | 0.5 mA | 58 mohm | 0.071 mV |
| `+17V_PRE` | R_pre.2 | R_rec1.1 (Q_rec (reverb recovery)) | 0.5 mA | 230 mohm | 0.15 mV |
