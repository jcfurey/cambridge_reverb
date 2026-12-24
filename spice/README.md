# Simulations

Nothing in this project has been built or measured yet. Every electrical figure is simulated, calculated or read in a data sheet.
This folder holds the simulations:

- `full_amp.py` simulates the whole amplifier, from the transformer to the loudspeaker, straight from the KiCad schematic.
- 24 small simulations (`*.cir`, called "decks" here) look at one stage each. They run in the program ngspice.
- `power_amp_lm1875.cir` is the output stage for LTspice, to look around by hand.
- `results/` holds what each of them found, one text file per simulation. The numbers below come from there.

## Run them

| Command, from the repository's top folder | What it does | Time on 4 cores |
|---|---|---|
| `bash spice/run_all.sh` | every deck, then the whole amplifier; writes `spice/results/` | 10 to 15 minutes |
| `bash spice/run_all.sh --decks` | every deck, not the whole amplifier | under a minute |
| `bash spice/run_all.sh ac_mrb` | one deck | 2 seconds |
| `python3 spice/full_amp.py` | the whole amplifier; writes `spice/results/full_amp.txt` | about 11 minutes |
| `python3 spice/full_amp.py --quick` | voltages, signal levels and input range only; prints what changed, writes nothing | 1 to 2 minutes |

You need ngspice (`apt install ngspice`; version 42 was used). `full_amp.py` also needs KiCad 8 and python3 with numpy.
One ngspice runs on each core. `SPICE_JOBS=2 bash spice/run_all.sh` allows only two at a time and leaves the other cores free.
The exit code is 0 only if every simulation ran without an error message and printed a result.
In a results file, an error stands behind `!!`; the numbers beside it are worth nothing.

## The whole amplifier: `full_amp.py`

How it works:

1. KiCad exports the netlist of the schematic: the list of all parts and of what is connected to what.
2. Every part becomes one element of the simulation, with its own value and its own connections. The three grounds stay separate. Nothing is typed by hand, so a mistake in the schematic is in the simulation as well.
3. At a value it cannot read, or a part it has no model of, the script stops. It does not guess.
4. The results file carries a fingerprint of both schematics, of the script and of its own numbers. If one of them changes, the project's check program asks for a new run.

What it found; three numbers belong to 108 / 120 / 132 V mains:

| Run | Question | Answer |
|---|---|---|
| `dc` | Which voltages are there without a signal? | `+33V5` 29.7 / 33.2 / 36.7 V, `+17V` 17.0 V, drains of the JFETs 12.0 V. Every net is in the file. Both boards agree |
| `signal` | What does 10 mV at the guitar jack give, VOLUME full? | [1794 mV](results/full_amp.txt "sig.SPK_P =") at the loudspeaker, 179 times as much. About 69 mV peak at the jack give full output. From 40 Hz to 2.5 kHz the response is flat within 0.4 dB; at 5 kHz it is 1.6 dB down |
| `range` | Do the op-amps stay inside their input range with 1 V peak from the guitar and every pot full? | Yes: lowest input [4.25 V](results/full_amp.txt "range.lowest ="), highest [12.3 V](results/full_amp.txt "range.highest ="). Guaranteed are 4 to 13 V |
| `mrb` | What does the MRB button of the pedal do ([errata #67](../docs/errata.md))? | The middle gets [13.4 dB](results/full_amp.txt "mrb.smd.boost =") louder at 618 Hz (THT board: 607 Hz), nothing gets quieter. The click at the loudspeaker is [2.6 mV](results/full_amp.txt "mrb.click.typ.press =") |
| `power` | How much clean output, with the supply sagging? | Into 8 ohm sustained 7.2 / [9.0 W](results/full_amp.txt "power.120V.sustained =") / 11.0 W. In the first 20 ms of a note 8.0 / [10 W](results/full_amp.txt "power.120V.first_20ms =") / 12.3 W. Into 4 ohm, the original loudspeaker, sustained 10.6 / [13.3 W](results/full_amp.txt "power4.120V.sustained =") / 16.3 W |
| `switch` | What does the loudspeaker get when the mains comes and goes? | From cold [0.5 V](results/full_amp.txt "switch.typical.cold ="). After a power cut of 0.05 to 30 s at most [0.7 V](results/full_amp.txt "switch.typical.cut ="), with a loud note until the cut [1.9 V](results/full_amp.txt "switch.typical.note ="). In the worst variant [2.9 V](results/full_amp.txt "switch.worst.note =") when the mains comes and [3.9 V](results/full_amp.txt "switch.worst.off =") when it goes. Without the mute there would be [23 V](results/full_amp.txt "switch.without_mute.cut3s.peak =") after 3 s: [errata #66](../docs/errata.md) |
| `fault` | What happens if a part is shorted or open? | Currents and heat for eight faults. The worst for the loudspeaker is a shorted `C_out`: 12.2 V DC, 23 W ([errata #51](../docs/errata.md)) |
| `model` | Does the LM1875 model behave like the data sheet? | Next table |

### Where the LM1875 model comes from

The data sheet prints the circuit inside the chip (TI SNAS524A, page 6). `models/lm1875.sub` copies it, transistor by transistor.
So it has what a simple amplifier model lacks: the mute at switch-on, the current limit, and an output that stops short of the supply.
The sheet does not say what the transistors are like. That part was chosen here, so that supply current and output power come out right:

| | Model | Data sheet, typical |
|---|---|---|
| Supply current at ±15 V | 57.8 mA | 57.5 mA |
| Output into 8 ohm at ±10 / ±15 / ±20 V | 3.9 / 9.9 / 18.6 W | 4.2 / 9.9 / 17.0 W |
| Gain without feedback | 88.5 dB | 90 dB |
| Gain-bandwidth at 20 kHz | 7.6 MHz | 5.5 MHz |
| Rejection of supply ripple at 120 Hz, + pin / − pin | 103 / 95 dB | 94 / 97 dB |
| Slew rate | 10.9 V/µs | 8 V/µs |

The model file lists everything that was chosen. The chip's thermal shutdown is not in it.

## The decks

Signal side:

| Deck | What it shows | Result |
|---|---|---|
| `dc_preamp_jfet` | both JFET stages at rest, gain, input impedance | Drains 12 V, sources 1.08 V, 0.49 mA. Gain [20.7 dB](results/dc_preamp_jfet.txt "bypass_caps=none ... preamp="). Input 1.1 MΩ at 100 Hz, 0.25 MΩ at 5 kHz |
| `sweep_preamp_bias` | the same with weak and strong JFETs and other source resistors | first table below |
| `tran_preamp_headroom` | gain and distortion at guitar level, with and without `C_s1` and `C_s2` | table "Voicing" in [PCB-NOTES](../kicad/PCB-NOTES.md#build-options) |
| `ac_tonestack` | tone section with BASS and TREBLE at half | Flat. MID CUT takes out 9.3 dB at 787 Hz |
| `sweep_tonestack` | BASS, TREBLE, MID CUT and VOLUME over their travel | tables below |
| `ac_mrb` | the MRB button of the pedal, pressed and not pressed | [13.4 dB](results/ac_mrb.txt "smd ... pressed - open: best=") louder at 617 Hz (THT board 608 Hz), 6 dB and more from 421 to 916 Hz, nowhere quieter. The file also has other coils, tunings and heights, and the stability of the stage |
| `ac_mrb_original` | the same button of the original amplifier, from its factory schematic | [14.4 dB](results/ac_mrb_original.txt "controls_half ... best=") at 597 Hz with the controls half way; 20 dB with TREBLE full up, none with TREBLE at zero |
| `ac_reverb_driver` | the op-amp that drives the spring tank, whose input is a coil | 330 Hz is 3.4 dB stronger than 1 kHz, 5 kHz 12.4 dB weaker. At most 6.7 mA peak, however hard it is driven |
| `ac_reverb_recovery` | from the springs to the mixer | Gain 35 dB, 0.7 % distortion at 20 mV peak. A REVERB pot of 25 k to 250 k works; 1 M acts almost only in its last tenth; the original's 3 k costs 10 dB |
| `ac_summer_stability` | what `C_mixfb` is for | Without it the mixer has a peak of up to 12 dB at 320 kHz, with it none |
| `tran_reverb_mixer` | the mixer on its real supply | Rests at 8.5 V, gain 5.1 dB dry and 15.6 dB wet, clips at 1.5 and 15.5 V |
| `tran_tremolo_lfo` | does the tremolo oscillator start and keep running? | Yes, 2.4 V peak; also with capacitors 20 % apart and pot halves 10 % apart |
| `sweep_lfo_speed` | speed over the travel of the SPEED pot | last table below |
| `tran_tremolo_depth` | from the oscillator to the level of the sound | [16 dB](results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=") at full depth and medium speed. 11 to 21 dB from one vactrol to the next: [Part 6c](../docs/06c-noise-hum-crosstalk-thermal.md), section 3 |
| `tran_tremolo_thump` | tremolo without a guitar signal | At most [6 mV](results/tran_tremolo_thump.txt "running depth_pot=1 ... LFO at the speaker=") peak to peak at the loudspeaker; the pedal switch gives up to 20 mV |
| `sweep_lfo_speed_recovered` | history: the oscillator of the recovered circuit | Ran only in a small part of the pot's travel, and far too fast ([errata #19](../docs/errata.md)) |

Power side:

| Deck | What it shows | Result |
|---|---|---|
| `ac_power_amp_lm1875` | gain and bandwidth of the output stage | 26.2 dB, 19 Hz to 8.1 kHz: [Part 6b](../docs/06b-spice-simulations.md) |
| `ac_pa_stability` | how far the output stage is from oscillating | 80 degrees of phase margin, 56 in the worst case: Part 6b |
| `noise_frontend` | hiss at the loudspeaker | 0.55 mV: Part 6c, section 1 |
| `ac_hum_psrr` | supply ripple on its three ways to the loudspeaker | 0.02 mV at rest: Part 6c, section 2 |
| `tran_thermal_lm1875` | temperature inside the LM1875 | 106 °C in a loud set into 8 ohm, limit 150 °C. The worst steady tone into 4 ohm: 122 °C with the heatsink of the parts list, in air of 40 °C: Part 6c, section 5 |
| `sweep_pa_headroom` | clean output against the voltage at the chip | 9.9 W at 30 V, 12.0 W at 33 V. During a loud note the chip sees about 30 V |
| `tran_classa_output`, `sweep_classa_bias` | illustration for the [Class-A note](../docs/classA-power-amp.md): a bare output stage, not the LM1875 | 1.05 % distortion without, 0.18 % with a 0.5 A current sink |
| `power_amp_lm1875` | the output stage for LTspice; needs no library | 10.7 V peak at the loudspeaker, `PA_OUT` near half the supply. Tried in ngspice only |

## Tables for choosing parts

**JFETs and source resistors** (`sweep_preamp_bias`). As built, every source resistor is 2.2 k. A drain between 8.5 and 14 V is right.
Do not trim it to 8 or 9 V: a smaller resistor also raises the gain, and the stage distorts.

| JFET (IDSS and VGS(off) in its data sheet) | Source resistors | Drain | Gain of both stages | Distortion at 0.1 / 0.2 / 0.3 V peak |
|---|---|---|---|---|
| typical (3 mA, −1.8 V) | **2.2 k** | 12 V | 20.7 dB | 0.5 / 1.1 / 1.8 % |
| | 1 k | 8.4 V | 31.6 dB | 1.8 / 6.9 / 16 % |
| weak (1 mA, −0.8 V) | **2.2 k** | 14.9 V | 19.9 dB | 1.4 / 3.8 / 12 % |
| | 100 Ω | 8.6 V | 50 dB | 52 / 75 / 84 % |
| strong (5 mA, −2.2 V) | **2.2 k** | 10.4 V | 21.5 dB | 0.4 / 0.8 / 1.2 % |
| J113, middle of its range | **2.2 k** | 11.5 V | 23.5 dB | 0.3 / 0.7 / 1.4 % |

The strongest parts a data sheet allows pull the drain to about 5 V. The stage then stops working properly.
A source resistor of 3.3 k or 4.7 k cures it: clean again, with 6 to 13 dB less gain.

**Tone controls** (`sweep_tonestack`), in dB. With both pots at half it is −0.5 dB everywhere.

| | 60 Hz | 100 Hz | 400 Hz | 1 kHz | 3 kHz | 10 kHz |
|---|---|---|---|---|---|---|
| BASS down | −11.5 | −7.7 | −1.2 | −0.6 | −0.5 | −0.5 |
| BASS up | +4.9 | +4.6 | +1.3 | −0.2 | −0.5 | −0.5 |
| TREBLE down | −0.4 | −0.3 | −0.1 | −1.4 | −7.1 | −16.7 |
| TREBLE up | −0.6 | −0.7 | −0.5 | +2.1 | +4.8 | +5.4 |

**VOLUME pot** (`sweep_tonestack`): level at 1 kHz in dB. In brackets: how much 5 kHz stands above 100 Hz, because of the bright capacitor `C_treble`.
The parts list has 250 k. With 1 M the control acts almost only in its last tenth, and below that the sound is very bright.
The 10 k pot of the original works too, without any effect of `C_treble` ([errata #68](../docs/errata.md)).

| Pot | full | 0.9 | 0.7 | 0.5 | 0.1 |
|---|---|---|---|---|---|
| 100 k | 0 | −3.0 (0.1) | −8.4 (1.6) | −17.5 (4.0) | −30.4 (4.8) |
| 250 k | 0 | −4.7 (0.9) | −10.6 (5.5) | −17.9 (9.9) | −29.4 (11.3) |
| 1 M | 0 | −9.5 (6.6) | −13.4 (14.9) | −16.1 (19.9) | −23.5 (22.4) |

**SPEED pot** (`sweep_lfo_speed`): tremolo speed in Hz; 1 is fully clockwise. It must be a dual pot: both halves are needed.
Usual tremolo speeds are 3 to 8 Hz. The 250 k linear pot of the parts list has them all in its last sixth.
A dual 100 k linear pot spreads them out and needs no change on the board.

| Pot | 0 | 0.25 | 0.5 | 0.75 | 0.9 | 1 |
|---|---|---|---|---|---|---|
| dual 250 k linear | 0.58 | 0.75 | 1.1 | 2.0 | 3.8 | 10.2 |
| dual 100 k linear | 1.3 | 1.7 | 2.4 | 3.8 | 6.1 | 10.2 |

## How far to trust it

A simulation is as good as its models. These are the weak points:

- **Op-amps.** Two different chips are sold as TL072 and TL074. In the older one the output jumps to the wrong end when an input gets too low; in the newer one it does not. No data sheet says what either does below about 3.5 V of supply. That was assumed, and the bangs of the `switch` run depend on it.
- **LM1875.** The model is made for switching on and for clipping. Its current limit is 1.1 to 1.8 times that of the real chip: do not judge a shorted loudspeaker with it. The sheet does not say at which supply voltage the mute lets go, so the `switch` run has three variants. Stability also depends on an output resistance that the sheet does not give.
- **Vactrol** (an LED and a light-dependent resistor in one case). Its makers print typical curves but no limits. Expect anything from 11 to 21 dB of tremolo depth.
- **Reverb tank.** The model has its coils but no springs. It says nothing about how loud or how good the reverb is.
- **Your old parts.** Loudspeaker, guitar and MRB inductor are typical values, not yours. The transformer model comes from the data sheet of the AS-0524.
- **Not simulated:** wiring, radio frequency, and the spread of ordinary parts except where a deck steps through it.

[`production/BRING-UP.md`](../production/BRING-UP.md) says what to measure on the first board. Those readings are worth more than any table here.

## Change or add a deck

- After a change of the circuit: change the same value in the decks, run `bash spice/run_all.sh` and commit `spice/results/`.
- A new deck is a new file `spice/<name>.cir`. It is found by itself.
- The check program (`python3 kicad/gen/verify.py smd`) then wants its result in `spice/results/`, and at least one limit for it in `kicad/gen/spice_checks.py` or `kicad/gen/spice_checks_power.py`.
- Resistors, capacitors and coils carry their name from the schematic: `R_mk1`. Other parts get ngspice's letter in front: `JQ1`, `QQ_trem`, `DLED_rate`, `XIC2A` for the first half of IC2. `RPOT_BASS_32` is the track of `POT_BASS` between its pins 3 and 2.
- A node with the name of a net is that net. `P17`, `VPRE` and `P33` stand for `+17V`, `+17V_PRE` and `+33V5`; `0` is every ground.
- The check program compares all of these with the schematic: values, models and connections. Anything with another name is a helper and is not compared. A model that no deck has used before must be entered in `MODEL` in `kicad/gen/spice_checks.py`; the check program refuses names it does not know.
- To quote a number so that it cannot go stale, make it a link, as some numbers above are. The check program looks it up; the text in quotes stands directly in front of the number in the results file:

      [9.0 W](results/full_amp.txt "power.120V.sustained =")
