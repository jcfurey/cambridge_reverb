# Crosstalk audit -- kicad/cambridge_reverb.kicad_pcb

847 pairs of nets have copper within 8 mm of each other on the same layer. The capacitances are worst cases (field solution + 30%); what each does is calculated in the board's own circuit at the worst frequency and control setting. Nothing here is measured, and the wiring off the board is not in it.

## The 15 pairs that matter most

| nets | F.Cu | In2 | loop gain | with C_s1 / C_s2 | at | controls |
|---|---:|---:|---:|---:|---:|---|
| `QRD` - `TANK_OUT` | 0.007 pF | 0.089 pF | -24 dB | -24 dB | 26 kHz | volume and reverb 0.5, bass 1, treble 0, MRB |
| `BLEND` - `TANK_OUT` | 0.024 pF | 0.001 pF | -24 dB | -24 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `DPT_W` - `SPD_B` | 0.018 pF | 1.312 pF | -25 dB | -25 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `PREAMP_OUT` - `Q1G` | 0.000 pF | 0.025 pF | -51 dB | -27 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `BLEND` - `RF2` | 0.002 pF | 0.012 pF | -29 dB | -29 dB | 26 kHz | volume and reverb 1, bass 1, treble 0 |
| `Q1G` - `Q2D` | 0.003 pF | 0.015 pF | -54 dB | -30 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `FS_MRB` - `SPD_B` | 0.001 pF | 0.317 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `FS_MRB` - `MIDSW` | 0.001 pF | 0.248 pF | -31 dB | -31 dB | 500 kHz | volume and reverb 1, bass 1, treble 1 |
| `GYP` - `MK_OUT` | 0.002 pF | 0.304 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 0, treble 1 |
| `DRVP` - `FS_REV` | 0.070 pF | 0.000 pF | -32 dB | -32 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 0, mid cut, MRB |
| `BUF` - `JOUT` | 0.001 pF | 0.217 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 0.5, bass 0.5, treble 0.5 |
| `QRS` - `WMX` | 0.010 pF | 0.487 pF | -33 dB | -33 dB | 500 kHz | volume and reverb 0.5, bass 1, treble 1, MRB |
| `DPT_W` - `FS_MRB` | 0.002 pF | 0.377 pF | -34 dB | -34 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |
| `GUITAR_IN` - `GYO` | 0.023 pF | 0.000 pF | -60 dB | -35 dB | 4.2 kHz | volume and reverb 0.5, bass 0, treble 1, mid cut |
| `FS_MRB` - `LFO_N` | 0.000 pF | 0.347 pF | -35 dB | -35 dB | 500 kHz | volume and reverb 1, bass 1, treble 0, mid cut |

## By purpose

| | largest share | result | limit |
|---|---|---:|---:|
| LM1875's output and loudspeaker beside the preamp: loop gain | none near each other | - | -20 dB |
| reverb: what goes past the springs, against what they deliver | `R_DRVO` - `QRG` | -33 dB | -12 dB |
| transformer secondary and supply ripple, at the loudspeaker | `+33V5` - `FS_MRB` | 4.3 uV | 10 uV |
| tremolo oscillator (1.8 V rms, 10 Hz), at the loudspeaker | `WN1` - `QRG` | 250 uV | 300 uV |
| LM1875's pin 2 to its output | `PA_INV` | 0.02 pF | 0.2 pF |

Worst loop as assembled: `QRD` - `TANK_OUT`, 0.10 pF, -24 dB at 26 kHz (limit -10 dB).
Worst loop with C_s1 / C_s2: `QRD` - `TANK_OUT`, 0.10 pF, -24 dB at 26 kHz (limit -10 dB).
