# Crosstalk audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

834 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `DRVP` - `R_DRVO` | 0.012 pF | 0.034 pF | -21 dB | -21 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `MID` - `MIDSW` | 0.057 pF | 0.841 pF | -21 dB | -21 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `SPD_B` - `VBIAS_T` | 0.018 pF | 2.008 pF | -21 dB | -21 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `JWT` - `TONE_OUT` | 0.002 pF | 0.266 pF | -23 dB | -23 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, MRB |
| `TANK_OUT` - `TREM_S` | 0.033 pF | 0.000 pF | -23 dB | -23 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DRVP` - `VBIAS_R` | 0.034 pF | 0.096 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `SPD_A` - `SPD_B` | 0.009 pF | 0.516 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `JOUT` - `TONE_OUT` | 0.010 pF | 0.135 pF | -28 dB | -28 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, MRB |
| `BUFIN` - `PREAMP_OUT` | 0.015 pF | 0.224 pF | -28 dB | -28 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1 |
| `QRD` - `TANK_OUT` | 0.002 pF | 0.052 pF | -29 dB | -29 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `JTB` - `JWT` | 0.174 pF | 0.106 pF | -30 dB | -30 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, mid cut, MRB |
| `+17V` - `DRVP` | 0.001 pF | 0.078 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `DRVP` - `TANK_IN` | 0.010 pF | 0.003 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `BUF` - `JOUT` | 0.208 pF | 0.000 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 0.5, bass 0.5, treble 0.5 |
| `FS_TREM` - `SPD_A` | 0.002 pF | 0.484 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1, mid cut |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `TANK_OUT` | -25 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `OBUF_IN` | 2.4 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `LFO_N` - `MRB_OUT` | 61 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `DRVP` - `R_DRVO`, 0.05 pF, -21 dB at 500 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `DRVP` - `R_DRVO`, 0.05 pF, -21 dB at 500 kHz (limit -10 dB).
