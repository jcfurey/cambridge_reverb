# Crosstalk audit -- kicad/smd/cambridge_reverb_smd.kicad_pcb

720 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `MID` - `OBUF` | 0.001 pF | 0.406 pF | -30 dB | -30 dB | 500 kHz | volume and reverb 1, bass 1, treble 0 |
| `SPD_B` - `TANK_OUT` | 0.001 pF | 0.447 pF | -30 dB | -30 dB | 26 kHz | volume and reverb 1, bass 0, treble 1, MRB |
| `+17V_PRE` - `SPD_A` | 0.000 pF | 0.626 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1 |
| `GYP` - `VBIAS_3` | 0.079 pF | 0.174 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 1, bass 0, treble 1 |
| `TANK_OUT` - `VBIAS_T` | 0.004 pF | 0.273 pF | -35 dB | -35 dB | 26 kHz | volume and reverb 1, bass 0, treble 1, MRB |
| `SPD_A` - `WN1` | 0.014 pF | 0.386 pF | -36 dB | -36 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `JWT` - `VOLTOP` | 0.000 pF | 0.059 pF | -36 dB | -36 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5 |
| `QRG` - `WMX` | 0.022 pF | 0.000 pF | -36 dB | -36 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DRVP` - `TANK_IN` | 0.007 pF | 0.000 pF | -37 dB | -37 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0 |
| `QRD` - `QRG` | 0.020 pF | 0.000 pF | -37 dB | -37 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `BUFIN` - `OBUF` | 0.002 pF | 0.029 pF | -38 dB | -38 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `GUITAR_IN` - `PREAMP_OUT` | 0.008 pF | 0.000 pF | -62 dB | -38 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `GUITAR_IN` - `Q2D` | 0.008 pF | 0.000 pF | -62 dB | -38 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `BUFIN` - `PREAMP_OUT` | 0.008 pF | 0.056 pF | -40 dB | -40 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1 |
| `JTB` - `JWT` | 0.014 pF | 0.077 pF | -40 dB | -40 dB | 500 kHz | volume and reverb 1, bass 0.5, treble 0.5, mid cut |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `TANK_IN` - `TANK_OUT` | -35 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `PA_BIAS` | 0.58 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `LFO_OUT` - `SUMJ` | 11 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `MID` - `OBUF`, 0.41 pF, -30 dB at 500 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `MID` - `OBUF`, 0.41 pF, -30 dB at 500 kHz (limit -10 dB).
