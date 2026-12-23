# Crosstalk audit -- kicad/cambridge_reverb.kicad_pcb

851 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `DPT_B` - `SPD_B` | 0.001 pF | 1.698 pF | -23 dB | -23 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `MRB_OUT` - `VBIAS_T` | 0.000 pF | 1.138 pF | -25 dB | -25 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `MRB_OUT` - `TREM_OUT` | 0.004 pF | 1.729 pF | -26 dB | -26 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `GUITAR_IN` - `TONE_OUT` | 0.013 pF | 0.000 pF | -51 dB | -27 dB | 4.2 kHz | volume and reverb 1, bass 0, treble 1, MRB |
| `PREAMP_OUT` - `Q1G` | 0.000 pF | 0.025 pF | -51 dB | -27 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `QRD` - `QRG` | 0.008 pF | 0.058 pF | -27 dB | -27 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `DRVP` - `TREM_S` | 0.120 pF | 0.000 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 1, bass 1, treble 0 |
| `FS_MRB` - `SPD_B` | 0.001 pF | 0.482 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `BLEND` - `QRG` | 0.016 pF | 0.000 pF | -28 dB | -28 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DRVP` - `SUMJ` | 0.116 pF | 0.000 pF | -28 dB | -28 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `DRMX` - `SPD_B` | 0.003 pF | 0.657 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `GYP` - `MID` | 0.003 pF | 0.262 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `MIDSW` - `VOLTOP` | 0.000 pF | 0.304 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 0, treble 1 |
| `DRVP` - `TANK_IN` | 0.013 pF | 0.000 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `Q1G` - `Q2D` | 0.012 pF | 0.000 pF | -58 dB | -33 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `TANK_OUT` | -30 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 0.31 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `SPD_B` - `FS_MRB` | 68 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `DPT_B` - `SPD_B`, 1.70 pF, -23 dB at 500 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `DPT_B` - `SPD_B`, 1.70 pF, -23 dB at 500 kHz (limit -10 dB).
