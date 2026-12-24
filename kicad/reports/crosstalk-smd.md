# Crosstalk audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

893 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `FS_REV` - `TANK_OUT` | 0.000 pF | 0.148 pF | -20 dB | -20 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `DRMX` - `DRVP` | 0.152 pF | 0.116 pF | -21 dB | -21 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `JOUT` - `TONE_OUT` | 0.001 pF | 0.305 pF | -21 dB | -21 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, MRB |
| `GUITAR_IN` - `PREAMP_OUT` | 0.025 pF | 0.000 pF | -52 dB | -28 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `GUITAR_IN` - `Q2D` | 0.024 pF | 0.000 pF | -52 dB | -28 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `GYP` - `MID` | 0.002 pF | 0.371 pF | -29 dB | -29 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `LFO_OUT` - `TREM_OUT` | 0.003 pF | 1.250 pF | -29 dB | -29 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `DRVP` - `R_DRVO` | 0.014 pF | 0.000 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `DRVP` - `MIXP` | 0.001 pF | 0.072 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `SPD_B` - `VBIAS_R` | 0.003 pF | 0.547 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, MRB |
| `DRVP` - `R_INV` | 0.034 pF | 0.020 pF | -35 dB | -35 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `DRVP` - `SUMJ` | 0.013 pF | 0.038 pF | -35 dB | -35 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `BLEND` - `TANK_OUT` | 0.007 pF | 0.000 pF | -35 dB | -35 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `SPD_A` - `WET` | 0.201 pF | 0.000 pF | -35 dB | -35 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1, MRB |
| `DPT_B` - `TANK_OUT` | 0.000 pF | 0.259 pF | -35 dB | -35 dB | 26 kHz | volume and reverb 1, bass 0, treble 1 |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `R_DRVO` - `FS_REV` | -25 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 0.61 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `VLED` - `MRB_OUT` | 43 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `FS_REV` - `TANK_OUT`, 0.15 pF, -20 dB at 26 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `FS_REV` - `TANK_OUT`, 0.15 pF, -20 dB at 26 kHz (limit -10 dB).
