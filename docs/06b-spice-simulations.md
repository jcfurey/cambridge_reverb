# Vox Cambridge Reverb — Part 6B: Guitar-Optimized SPICE Simulations

> Reconstructed document — see [`PROVENANCE.md`](PROVENANCE.md). Values and figures are those of the present circuit.
> All figures are simulated. Nothing has been measured.

This part says which components tune the amplifier for a guitar, and how its output stage behaves.
The list of all simulations, how to run them and how far to trust them: [`spice/README.md`](../spice/README.md).
Noise, hum, tremolo depth, crosstalk and heat: [Part 6c](06c-noise-hum-crosstalk-thermal.md).

## Parts that shape the sound

| Part | What it does |
|---|---|
| `R_lp` 10 k and `C_lp` 2.2 nF, in front of the LM1875 | Treble roll-off, −3 dB at 8.1 kHz. It takes the harsh top end off |
| `C_treble` 470 pF, at the VOLUME pot | "Bright cap": keeps the treble when you turn the volume down. It is fitted by hand, so you can leave it out or change it by ear |
| `C_pres` 100 pF, at the drain of Q2 | A radio filter. It acts at 159 kHz and changes nothing you can hear |

**Never solder a capacitor across `R_fb`.** The recovered design had 1 nF there for the treble roll-off.
With it the LM1875 rings or oscillates ([errata #35](errata.md)). `R_lp` and `C_lp` do that job now.

The simulations use this guitar and this loudspeaker. Both are typical values, not measurements of yours:

- Guitar: a single-coil pickup of 6 kΩ and 2.5 H, with 470 pF for its cable.
- Loudspeaker: 10 inch, 8 ohm, resonance at 105 Hz, with the inductance of its voice coil. The runs for power and heat are also made with half
  its impedance: the original has 4 ohm (errata #68).

## The output stage

| From `PA_IN` to the loudspeaker | Simulated |
|---|---|
| Gain | [26.2 dB](../spice/results/ac_power_amp_lm1875.txt "load=speaker ... 1 kHz="), 20.4 times. `R_fb` and `R_gain` give 23 times; `R_bias3` and `R_lp` take 1 dB |
| Low corner (−3 dB) | [19 Hz](../spice/results/ac_power_amp_lm1875.txt "load=speaker ... SPK_P="); 25 Hz into 8 Ω when the electrolytics have lost 20 % |
| High corner (−3 dB) | 8.1 kHz |
| At 5 kHz and 20 kHz | −1.4 dB and −8.5 dB |

Three parts make the low corner together: `C_in_pa`, `C_gain` and `C_out`.
`C_in_pa` 100 nF is no mistake: with `R_bias3` it lets the + input follow the bias voltage quickly, and that belongs to the cure of the bang at switch-on ([errata #66](errata.md)).
The lowest string of a guitar is at 82 Hz; there the response is flat within 0.2 dB.

### Is it stable?

Phase margin is the reserve before an amplifier oscillates. At 60 degrees and more it is quiet, below about 30 it rings, at 0 it oscillates.

| LM1875 stage | Phase margin |
|---|---|
| **As built**, with 0 / 5 / 12 pF of stray capacitance at pin 2 | [80](../spice/results/ac_pa_stability.txt "net=built stray=0 pF ... phase margin=") / 75 / 69 degrees |
| As built, everything at its worst: chip, stray capacitance, 10 nF of cable | [56](../spice/results/ac_pa_stability.txt "amp=worst net=built stray=12 pF load=speaker_10nf ... phase margin=") degrees |
| The same chip at a gain of 10, the lowest its data sheet allows | 70 degrees |
| With 1 nF across `R_fb`, as in the recovered design | 16 degrees; −9 with a poor chip |

`R_zobel` and `C_zobel` are 10 ohm and 100 nF. The data sheet proposes 1 ohm and 0.22 µF.
The values on the board keep more reserve in the simulation: 67 instead of 48 degrees with an assumed output resistance of 2 ohm.
The sheet does not give that resistance, so the first board has to show it: look at `PA_OUT` with an oscilloscope ([`production/BRING-UP.md`](../production/BRING-UP.md)).

## How the LM1875 is simulated

Three models are used, all made from its data sheet (TI SNAS524A):

- For gain and bandwidth, a simple amplifier with 90 dB of gain and 5.5 MHz: `spice/models/opamp1p.sub`.
- For stability, one that follows the sheet's graph of gain and phase: `spice/models/opamp3p.sub`.
- For output power, switch-on and faults, the circuit inside the chip, transistor by transistor: `spice/models/lm1875.sub`. [`spice/README.md`](../spice/README.md) compares it with the data sheet.

To look around by hand, open `spice/power_amp_lm1875.cir` in LTspice, run it, and click `PA_BREF`, `PA_OUT` and `SPK_P`.
`PA_OUT` should rest near half the supply, and the loudspeaker should get 10.7 V peak. The file needs no library. It has been tried in ngspice only.
