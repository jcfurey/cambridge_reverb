# Offset audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

## 1. Track ends

| lands on | ends | off-centre | largest offset | touching with the end cap only |
|---|---:|---:|---:|---:|
| a pad | 693 | **0** | 0 mm | 0 |
| a via | 347 | **0** | 0 mm | 0 |
| another track | 1900 | **0** | 0 mm | 0 |

Free ends (land on nothing): 0.

## 2. Placement file

123 SMD footprints: largest distance between a footprint's origin (what the pick-and-place file reports) and the centre of its pads **0 mm**; off-centre: none; parts not at a multiple of 90 degrees: none.

Rotation added to KiCad's angle for JLCPCB's library, per package: C_0805_2012Metric +0 deg (18), C_1206_3216Metric +0 deg (23), D_SMA +0 deg (4), D_SOD-123 +0 deg (1), D_SOD-523 +0 deg (2), R_0805_2012Metric +0 deg (68), R_1206_3216Metric +0 deg (2), SOT-23 +180 deg (4), SOT-23_MMBT3904_as_EBC +180 deg (1). These are the commonly used offsets, not a guarantee: JLCPCB's placement preview is the check.

## 3. DC paths

98 nets, read from the board. Without a DC path: none.

Defined only while the loudspeaker is connected: none.

Defined only while the reverb tank is connected: `TANK_IN`, `TANK_OUT`, `TKDRV`.

## 4. Voltage drop along the supply traces (DC operating point)

| rail | from | to | load | trace resistance | drop with every load on |
|---|---|---|---:|---:|---:|
| `+33V5` | C_main.1 | IC_PA.5 (LM1875 at full sine power (70 mA idle, 2 A peaks)) | 640 mA | 50 mohm | 32 mV |
| `+33V5` | C_main.1 | F2.1 (17 V rail with its dividers) | 26 mA | 16 mohm | 11 mV |
| `+33V5` | C_main.1 | R_bleed.1 (bleeder) | 3.3 mA | 12 mohm | 8.1 mV |
| `+33V5_F` | F2.2 | R_27V.1 (regulator pre-filter) | 26 mA | 2.1 mohm | 0.054 mV |
| `PGND` | C_main.2 | IC_PA.3 (LM1875 return) | 640 mA | 37 mohm | 24 mV |
| `PGND` | C_main.2 | R_spk_rtn.2 (signal-ground return through the star) | 27 mA | 23 mohm | 5.3 mV |
| `PGND` | C_main.2 | R_bleed.2 (bleeder return) | 3.3 mA | 6.4 mohm | 0.021 mV |
| `VREG_IN` | R_27V.2 | U1.3 (LM317 input) | 26 mA | 140 mohm | 3.7 mV |
| `VREG_IN` | R_27V.2 | R_bias1.1 (LM1875 bias divider) | 0.15 mA | 69 mohm | 1.8 mV |
| `+17V` | U1.2 | IC1.8 (reverb driver / mixer TL072) | 2.8 mA | 140 mohm | 1.7 mV |
| `+17V` | U1.2 | IC2.8 (LFO / output buffer TL072) | 2.8 mA | 87 mohm | 0.58 mV |
| `+17V` | U1.2 | IC3.4 (tone TL074) | 5.6 mA | 160 mohm | 2.1 mV |
| `+17V` | U1.2 | R_c.1 (vactrol LED (average with the tremolo on)) | 4 mA | 71 mohm | 1.4 mV |
| `+17V` | U1.2 | R_pre.1 (JFET rail) | 1.5 mA | 150 mohm | 1.8 mV |
| `+17V` | U1.2 | R_reg1.1 (LM317 divider) | 5.2 mA | 26 mohm | 0.44 mV |
| `+17V` | U1.2 | R_vbr1.1 (VBIAS_R divider) | 1.8 mA | 28 mohm | 0.05 mV |
| `+17V` | U1.2 | R_vbt1.1 (VBIAS_T divider) | 1.8 mA | 77 mohm | 1.4 mV |
| `+17V` | U1.2 | R_vb31.1 (VBIAS_3 divider) | 1.8 mA | 100 mohm | 1.7 mV |
| `+17V` | U1.2 | R_b1.1 (LED driver bias) | 0.089 mA | 47 mohm | 0.86 mV |
| `+17V_PRE` | R_pre.2 | R_d1.1 (Q1) | 0.5 mA | 48 mohm | 0.07 mV |
| `+17V_PRE` | R_pre.2 | R_d2.1 (Q2) | 0.5 mA | 110 mohm | 0.13 mV |
| `+17V_PRE` | R_pre.2 | R_rec1.1 (Q_rec (reverb recovery)) | 0.5 mA | 240 mohm | 0.19 mV |
