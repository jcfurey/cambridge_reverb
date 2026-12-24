# Crosstalk audit -- kicad/cambridge_reverb.kicad_pcb

753 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `MID` - `MIDSW` | 0.013 pF | 0.728 pF | -23 dB | -23 dB | 500 kHz | volume and reverb 1, bass 1, treble 0 |
| `Q1G` - `Q2D` | 0.013 pF | 0.026 pF | -47 dB | -23 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut, MRB |
| `GUITAR_IN` - `JWB` | 0.011 pF | 0.115 pF | -51 dB | -24 dB | 4.2 kHz | volume and reverb 0.5, bass 1, treble 1, mid cut |
| `GUITAR_IN` - `JA` | 0.014 pF | 0.085 pF | -53 dB | -26 dB | 4.2 kHz | volume and reverb 0.5, bass 1, treble 1, mid cut |
| `LFO_OUT` - `SPD_A` | 1.060 pF | 0.009 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `GYP` - `MID` | 0.010 pF | 0.256 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 1, bass 1, treble 0 |
| `QRD` - `RF2` | 0.036 pF | 0.000 pF | -32 dB | -32 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `JWB` - `JWT` | 0.000 pF | 0.224 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 0.5, treble 0.5, mid cut |
| `BLEND` - `TANK_OUT` | 0.009 pF | 0.000 pF | -33 dB | -33 dB | 26 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `GUITAR_IN` - `VOLTOP` | 0.002 pF | 0.003 pF | -59 dB | -35 dB | 4.2 kHz | volume and reverb 1, bass 0, treble 1 |
| `GUITAR_IN` - `MK_OUT` | 0.015 pF | 0.001 pF | -62 dB | -37 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `QRD` - `TANK_OUT` | 0.012 pF | 0.007 pF | -38 dB | -38 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `+17V_PRE` - `TREM_OUT` | 0.000 pF | 0.448 pF | -38 dB | -38 dB | 500 kHz | volume and reverb 1, bass 0, treble 1 |
| `GUITAR_IN` - `TONE_OUT` | 0.001 pF | 0.003 pF | -62 dB | -38 dB | 4.2 kHz | volume and reverb 1, bass 0, treble 1, MRB |
| `LFO_OUT` - `SPD_B` | 0.257 pF | 0.021 pF | -39 dB | -39 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `WET` | -36 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 0.59 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `LFO_OUT` - `JOUT` | 17 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `MID` - `MIDSW`, 0.74 pF, -23 dB at 500 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `MID` - `MIDSW`, 0.74 pF, -23 dB at 500 kHz (limit -10 dB).
