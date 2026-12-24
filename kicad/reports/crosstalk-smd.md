# Crosstalk audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

813 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `DRVP` - `R_DRVO` | 0.023 pF | 0.000 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `R_DRVO` - `SPD_A` | 0.022 pF | 0.979 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `BLEND` - `DRVP` | 0.111 pF | 0.000 pF | -28 dB | -28 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `JWB` - `MID` | 0.002 pF | 0.825 pF | -28 dB | -28 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `DRVP` - `VBIAS_R` | 0.105 pF | 0.000 pF | -29 dB | -29 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `LFO_N` - `TREM_S` | 0.015 pF | 0.966 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `DRVP` - `QRD` | 0.077 pF | 0.000 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0, mid cut, MRB |
| `DRMX` - `DRVP` | 0.077 pF | 0.000 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `GYP` - `JWB` | 0.000 pF | 0.283 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 0.5, treble 0.5 |
| `DRVP` - `R_INV` | 0.064 pF | 0.001 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `Q1D` - `Q2D` | 0.183 pF | 0.000 pF | -40 dB | -33 dB | 500 kHz | volume and reverb 1, bass 1, treble 1, MRB |
| `DPT_W` - `TANK_OUT` | 0.000 pF | 0.261 pF | -35 dB | -35 dB | 26 kHz | volume and reverb 1, bass 0, treble 1 |
| `Q1D` - `Q1G` | 0.112 pF | 0.000 pF | -45 dB | -36 dB | 4.2 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `R_INV` - `TANK_OUT` | 0.000 pF | 0.238 pF | -36 dB | -36 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DRVP` - `TANK_IN` | 0.008 pF | 0.000 pF | -36 dB | -36 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `TANK_OUT` | -36 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 0.66 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `WN1` - `FS_MRB` | 23 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `DRVP` - `R_DRVO`, 0.02 pF, -27 dB at 500 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `DRVP` - `R_DRVO`, 0.02 pF, -27 dB at 500 kHz (limit -10 dB).
