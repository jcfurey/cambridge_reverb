# Crosstalk audit -- kicad/cambridge_reverb.kicad_pcb

923 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `BLEND` - `TANK_OUT` | 0.003 pF | 0.052 pF | -17 dB | -17 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `GUITAR_IN` - `PREAMP_OUT` | 0.063 pF | 0.000 pF | -43 dB | -19 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `BLEND` - `RF2` | 0.016 pF | 0.011 pF | -24 dB | -24 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DRVP` - `QRG` | 0.143 pF | 0.018 pF | -25 dB | -25 dB | 500 kHz | volume and reverb 0.5, bass 0, treble 1 |
| `DRVP` - `TKDRV` | 0.002 pF | 0.027 pF | -25 dB | -25 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `+17V` - `DRVP` | 0.094 pF | 0.062 pF | -25 dB | -25 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `SPD_A` - `TANK_OUT` | 0.015 pF | 0.795 pF | -25 dB | -25 dB | 26 kHz | volume and reverb 1, bass 0, treble 1 |
| `RF2` - `WET` | 0.066 pF | 0.000 pF | -27 dB | -27 dB | 26 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `JTA` - `MIDSW` | 0.002 pF | 0.490 pF | -27 dB | -27 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1 |
| `QRD` - `RF2` | 0.002 pF | 0.052 pF | -29 dB | -29 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `TANK_OUT` - `WN1` | 0.002 pF | 0.483 pF | -30 dB | -30 dB | 26 kHz | volume and reverb 1, bass 0, treble 1 |
| `LFO_OUT` - `SPD_B` | 0.003 pF | 0.743 pF | -30 dB | -30 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `+17V` - `TREM_OUT` | 0.001 pF | 1.013 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 1, bass 1, treble 0 |
| `MID` - `VOLTOP` | 0.001 pF | 0.335 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, MRB |
| `FS_MRB` - `RF2` | 0.013 pF | 0.000 pF | -32 dB | -32 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `TANK_OUT` | -25 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 2.3 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `SPD_A` - `RF2` | 53 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `BLEND` - `TANK_OUT`, 0.05 pF, -17 dB at 26 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `BLEND` - `TANK_OUT`, 0.05 pF, -17 dB at 26 kHz (limit -10 dB).
