# Offset audit -- kicad/cambridge_reverb.kicad_pcb

## 1. Track ends

| lands on | ends | off-centre | largest offset | touching with the end cap only |
|---|---:|---:|---:|---:|
| a pad | 673 | **0** | 0 mm | 0 |
| a via | 233 | **0** | 0 mm | 0 |
| another track | 2069 | **0** | 0 mm | 0 |

Free ends (land on nothing): 1.

## 2. Placement file

0 SMD footprints: largest distance between a footprint's origin (what the pick-and-place file reports) and the centre of its pads **0 mm**; off-centre: none; parts not at a multiple of 90 degrees: none.

## 3. DC paths

97 nets, read from the board. Without a DC path: none.

Defined only while the loudspeaker is connected: none.

Defined only while the reverb tank is connected: `TANK_IN`, `TANK_OUT`, `TKDRV`.

## 4. Voltage drop along the supply traces (DC operating point)

| rail | from | to | load | trace resistance | drop with every load on |
|---|---|---|---:|---:|---:|
| `+33V5` | C_main.1 | IC_PA.5 (LM1875 at full sine power (70 mA idle, 2 A peaks)) | 640 mA | 33 mohm | 21 mV |
| `+33V5` | C_main.1 | F2.1 (17 V rail with its dividers) | 26 mA | 14 mohm | 9.1 mV |
| `+33V5` | C_main.1 | R_bleed.1 (bleeder) | 3.3 mA | 9.7 mohm | 6.5 mV |
| `+33V5_F` | F2.2 | R_27V.1 (regulator pre-filter) | 26 mA | 1.3 mohm | 0.033 mV |
| `PGND` | C_main.2 | IC_PA.3 (LM1875 return) | 640 mA | 49 mohm | 31 mV |
| `PGND` | C_main.2 | R_spk_rtn.2 (signal-ground return through the star) | 27 mA | 17 mohm | 4 mV |
| `PGND` | C_main.2 | R_bleed.2 (bleeder return) | 3.3 mA | 9.3 mohm | 0.031 mV |
| `VREG_IN` | R_27V.2 | U1.3 (LM317 input) | 26 mA | 36 mohm | 0.93 mV |
| `VREG_IN` | R_27V.2 | R_bias1.1 (LM1875 bias divider) | 0.15 mA | 72 mohm | 0.93 mV |
| `+17V` | U1.2 | IC1.8 (reverb driver / mixer TL072) | 2.8 mA | 210 mohm | 3.6 mV |
| `+17V` | U1.2 | IC2.8 (LFO / output buffer TL072) | 2.8 mA | 66 mohm | 1.4 mV |
| `+17V` | U1.2 | IC3.4 (tone TL074) | 5.6 mA | 220 mohm | 3.7 mV |
| `+17V` | U1.2 | R_c.1 (vactrol LED (average with the tremolo on)) | 4 mA | 190 mohm | 3.5 mV |
| `+17V` | U1.2 | R_pre.1 (JFET rail) | 1.5 mA | 28 mohm | 0.34 mV |
| `+17V` | U1.2 | R_reg1.1 (LM317 divider) | 5.2 mA | 21 mohm | 0.33 mV |
| `+17V` | U1.2 | R_vbr1.1 (VBIAS_R divider) | 1.8 mA | 240 mohm | 3.7 mV |
| `+17V` | U1.2 | R_vbt1.1 (VBIAS_T divider) | 1.8 mA | 180 mohm | 3.4 mV |
| `+17V` | U1.2 | R_vb31.1 (VBIAS_3 divider) | 1.8 mA | 210 mohm | 3.7 mV |
| `+17V` | U1.2 | R_b1.1 (LED driver bias) | 0.089 mA | 250 mohm | 3.6 mV |
| `+17V_PRE` | R_pre.2 | R_d1.1 (Q1) | 0.5 mA | 190 mohm | 0.24 mV |
| `+17V_PRE` | R_pre.2 | R_d2.1 (Q2) | 0.5 mA | 180 mohm | 0.23 mV |
| `+17V_PRE` | R_pre.2 | R_rec1.1 (Q_rec (reverb recovery)) | 0.5 mA | 100 mohm | 0.16 mV |
