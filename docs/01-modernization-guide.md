# Vox Cambridge Reverb V1031/V1032 — Part 1: Modernized Rebuild Guide

> Reconstructed document — see `PROVENANCE.md`. The summary of the original amplifier and the aims are from the first
> version. The sections about the circuit were brought in line with the schematic in December 2026. Powers, levels and
> frequencies are simulated; nothing has been built or measured yet.

This part is the overview: what the rebuild keeps, what it changes, and why. Every part with its value is in
[docs/02](02-bom-schematics.md), mains side and wiring in [docs/03](03-wiring-harness.md), the first power-up in
[production/BRING-UP.md](../production/BRING-UP.md). Read [Safety](#safety) before you open the amplifier.

## Original amp summary

| Parameter | Original spec |
|-----------|--------------|
| Model | V1031 (1966), V1032 (1967, adds E-Tuner) |
| Power | 18 W RMS; the loudspeaker has 4 Ω ([factory schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf)) |
| Topology | Single-channel, 3 inputs, OTL output |
| Output devices | Matched germanium PNP pair (NTE-121MP equivalent) |
| Driver | 2N2219 silicon NPN, through driver transformer (T2) |
| Preamp | Discrete bipolar transistors on PCB 25-5274-2 |
| Power supply | 33.5 VDC main, taps at 27 V and 17 V; full-wave rectifier, center-tapped transformer |
| Effects | Reverb (2-spring tank), Tremolo, MRB (~600 Hz mid boost) |
| Speaker | 10" Oxford "Gold Bulldog" alnico, 4 Ω |
| Footswitch | 3-button: Reverb, Tremolo, MRB |

## Modernization philosophy

The aim is to keep the original's controls, effects and order of the signal path, with parts that can be bought today.
The stages themselves are new designs. Nobody has compared them with an original amplifier by ear yet.

What stays: chassis, control panel, loudspeaker, pedal, and the transformer, the reverb tank and the inductor if they pass
their tests ([docs/08](08-verified-bom.md)). Every control keeps its name, its place and its function. The pots themselves are
new, because their values belong to the old circuit; only VOLUME may stay (errata #68).

**Holes.** Every control sits in an old hole; the new MID CUT switch takes that of the line-reverse switch. New holes
are needed inside the chassis for the board and its heatsink, unless you make an adapter plate
([docs/07](07-chassis-measurement.md)). A mains inlet needs an opening of its own; the other way to connect the mains
does without ([docs/03](03-wiring-harness.md#fuse-and-cord-entry-two-ways-your-choice)).

What changes:

- a regulator (LM317) makes 17 V for all small stages, behind a filter of its own;
- the germanium output stage goes, and with it both audio transformers (driver T2, reverb T3);
- a board with two continuous ground planes, on which power ground and signal ground meet in one single point;
- a MID CUT switch;
- a mains fuse and a protective earth.

## Section 1: Power supply — modernized

- **Main rail.** The transformer has a centre tap, so two of the four diodes in the bridge `BR1` do the work. Behind it
  come the fuse `F1` (T1.6A) and the reservoir `C_main` (4700 µF). The rail `+33V5` feeds the power amplifier directly:
  [33 V](../spice/results/full_amp.txt "dc.120V.+33V5 =") at rest,
  [30 V](../spice/results/full_amp.txt "power.120V.rail_mean =") at full power. `R_bleed` empties `C_main` in about
  three minutes after switching off.
- **17 V rail.** `F2`, a fuse that resets itself, then a filter (`R_27V` 100 Ω with `C_filt1` and `C_filt2`, together
  2000 µF), then the LM317 (`U1`). The filter keeps the current pulses of the power amplifier away from the small
  stages. The name `R_27V` is older than the circuit: about 31 V stand behind it, not 27 V.
- The three JFETs get one more filter, `R_pre` and `C_pre`: they pass on whatever is on their supply.
- The op-amps rest on half of that, 8.5 V. The tremolo gets its 8.5 V from a divider of its own, because its oscillator
  makes that voltage wobble.

## Section 2: Preamp — modernized

Two JFET stages in place of the bipolar transistors, together about 21 dB. They load the guitar with about 1 MΩ and
set their working point themselves, through one source resistor each. **There is nothing to trim:** 8.5 to 14 V at the
drains is right (errata #52). At guitar level they are clean; two capacitors that are not fitted (`C_s1`, `C_s2`) make
them break up early ([kicad/PCB-NOTES.md](../kicad/PCB-NOTES.md)).

**The JFET** is the MMBF5457, the same transistor as the discontinued 2N5457 in a tiny case. On the SMD board JLCPCB
fits it. On the THT board it sits on a small SOT-23 adapter, whose pins 1-2-3 are drain, source and gate; or a J113
goes straight into the holes, with the same resistors (about 24 dB instead of 21). Do not use a J112: it can need more
voltage at its gate than this stage has.

**Tone.** BASS and TREBLE drive a passive James network, as in the Thomas Vox amplifiers of the time. The original values
could not be recovered, so these are designed (errata #20): flat in the middle position, more cut than boost at the
ends. The network sits between the amplifiers of a TL074 (`IC3`). In front of it the signal is halved, because the
inputs of this op-amp must stay above 4 V (errata #46); a gain of 4 behind the network makes up for both. The 470 pF
"chime" cap bridges the volume pot and lets treble pass at low volume.

**MID CUT**, new: a broad cut of 9 dB near 800 Hz, for pickups that sound honky. Off, it does nothing.

## Section 3: Power amplifier — modernized

### Original circuit
Driver transistor Q7 (2N2219 silicon NPN) → driver transformer T2 (phase
splitter) → 2× germanium PNP output transistors in push-pull OTL configuration.

### Modernized design
**The driver transformer goes entirely.** One integrated power amplifier, an LM1875 with a gain of 23, does the work of driver
and output stage. Its connections, pin by pin: [docs/02](02-bom-schematics.md#power-amplifier).

The IC protects itself against heat and short circuits. It stands at the edge of the board with its tab outwards,
screwed to a heatsink and insulated from it: [docs/05](05-thermal-placement.md).

If you change something here: never a capacitor across `R_fb` (errata #35), never a gain below 10. The LM1875 would
oscillate.

**Power**, with the AS-0524 (1 kHz sine, 1 % distortion):

| Mains | Held note into 4 Ω, the original loudspeaker | Held note into 8 Ω | First moment of a note into 8 Ω |
|---|---|---|---|
| 108 V | [10.6 W](../spice/results/full_amp.txt "power4.108V.sustained =") | [7.2 W](../spice/results/full_amp.txt "power.108V.sustained =") | [8.0 W](../spice/results/full_amp.txt "power.108V.first_20ms =") |
| **120 V** | **[13.3 W](../spice/results/full_amp.txt "power4.120V.sustained =")** | [9.0 W](../spice/results/full_amp.txt "power.120V.sustained =") | [10 W](../spice/results/full_amp.txt "power.120V.first_20ms =") |
| 132 V | [16.3 W](../spice/results/full_amp.txt "power4.132V.sustained =") | [11 W](../spice/results/full_amp.txt "power.132V.sustained =") | [12.3 W](../spice/results/full_amp.txt "power.132V.first_20ms =") |

So it is **about 13 W with the original loudspeaker**. The original had 18 W: 1.3 dB more, hardly to be heard. The limit is the
single supply of 33 V, which sags under load. A higher voltage is not possible on these boards: the capacitors are
rated 50 V. More would need another board with another transformer.

**Alternatives.** A discrete output stage with TIP41C / TIP42C was considered for "vintage" breakup; there is no circuit
for it here (errata #5). A class A variant exists as a study only: [classA-power-amp.md](classA-power-amp.md).

## Section 4: Reverb — modernized

Half of a TL072 drives the input coil of the tank directly, through 1 kΩ (`R_drv3`); the reverb transformer T3 is gone.
A JFET (`Q_rec`) amplifies the few millivolts that come back from the springs.

**The tank must have a high-impedance input: about 200 Ω with an ohmmeter** (type F, the Accutronics / Belton
4FB2A1C). The original was driven by a transformer, so measure it before you count on it. 8 Ω tanks such as the
4AB3C1B do not work. More in [docs/09](09-transformers-magnetics.md#reverb-tank).

## Section 5: Tremolo — modernized

One half of the other TL072 is a Wien-bridge oscillator. It drives the **VTL5C1** (`VTL1`, made by Xvive), an LED and a
photocell in one case. The photocell pulls the signal down in the rhythm of the oscillator.

- **SPEED:** [0.58](../spice/results/sweep_lfo_speed.txt "250k_lin rotation=0 ... rate=") to
  [10.2 Hz](../spice/results/sweep_lfo_speed.txt "250k_lin rotation=1 ... rate="). It needs a new pot with two gangs
  (dual 250k linear, errata #19), in the old hole. The usual 3 to 8 Hz lie in the last sixth of its travel.
- **DEPTH:** about [16 dB](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=") with a typical
  photocell, 11 to 21 dB from one to the next. Too shallow: a smaller `R_e` ("Trim" in
  [BRING-UP](../production/BRING-UP.md)).
- **`LED_rate` and `LED_lim`** are parts of the oscillator: they limit its swing. You will not see them blink, and
  without them it does not work properly.

## Section 6: MRB (Mid Resonance Boost)

The button of the pedal that makes the middle louder: [+13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") at [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") (THT board: 608 Hz)
while it is pressed, and nothing gets quieter. A solo steps forward; a full chord gets about 5 dB louder.

| pressed, against not pressed | 100 Hz | 200 Hz | 400 Hz | at the peak | 1 kHz | 2 kHz | 5 kHz |
|---|---|---|---|---|---|---|---|
| this rebuild | [+0.2](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 100 Hz=") | [+1.1](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 200 Hz=") | [+5.3](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 400 Hz=") | **[+13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=")** at [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") | [+4.9](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 1 kHz=") | [+1.2](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 2 kHz=") | [+0.4](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 5 kHz=") |
| the original, controls half way | [−0.1](../spice/results/ac_mrb_original.txt "controls_half ... 100 Hz=") | [+0.4](../spice/results/ac_mrb_original.txt "controls_half ... 200 Hz=") | [+3.3](../spice/results/ac_mrb_original.txt "controls_half ... 400 Hz=") | **[+14.4 dB](../spice/results/ac_mrb_original.txt "controls_half ... best=")** at [597 Hz](../spice/results/ac_mrb_original.txt "controls_half ... dB at") | [+4.0](../spice/results/ac_mrb_original.txt "controls_half ... 1 kHz=") | [+0.8](../spice/results/ac_mrb_original.txt "controls_half ... 2 kHz=") | [+0.2](../spice/results/ac_mrb_original.txt "controls_half ... 5 kHz=") |

The second row is the [factory's schematic of the V1031](https://www.voxshowroom.com/ct/schematics/CB.pdf), simulated like our
own. Nobody has compared the two by ear. One difference is known: the original's boost depends on the TREBLE control (20 dB with
TREBLE full up, none at all with it turned down); ours is always the same.

**How it works.** The coil `L1` and the capacitor `C_mrb_600` stand in the feedback of the output buffer. They let one frequency pass, and there the
buffer has a gain of nearly 5 instead of 1. As long as the button is not pressed, a transistor (`Q_mrb`) takes them out of action. The pedal's wire carries only a
DC voltage, so its cable cannot pick up hum, and a worn contact does no harm (errata #67).

- **The button is a push button**, as on the original: the boost is there while a foot is on it. A switch that stays, or a wire link between `MRB`
  and `G` at `FS1`, gives it for good.
- **With VOLUME far up** the power amplifier is driven into distortion sooner, and in the middle first.
- **Less of it:** `R_mrb_f` 3.3 kΩ instead of 4.7 kΩ gives [11 dB](../spice/results/ac_mrb.txt "option_rf_3.3k ... pressed - open: best="), 2.2 kΩ
  [9 dB](../spice/results/ac_mrb.txt "option_rf_2.2k ... pressed - open: best=").
- **Another tone:** 56 nF at the empty place `C_mrb_450` moves the peak to [454 Hz](../spice/results/ac_mrb.txt "position_450 ... pressed - open: ... dB at"); without
  `C_mrb_600c` it is at [755 Hz](../spice/results/ac_mrb.txt "position_750 ... pressed - open: ... dB at") (THT board: 47 nF for `C_mrb_600`, 735 Hz). There is no selector on the
  panel: the hole that was meant for it has the MID CUT switch (errata #8).
- **Without the coil** the button does nothing, and the amplifier plays on.

## Section 7: Input 3, and what is not there

- **Input 3** is a guitar input like the other two, as in the original: its jack is wired to theirs, not to the board
  ([docs/03](03-wiring-harness.md#input-jacks)). The pad `J_IN3` is something else, a tap behind the volume control. Leave it empty, or use it
  as a line output into 100 kΩ or more (errata #63). It is no effects return: there is no effects loop.
- A headphone output from early drafts was **removed**: it would need a new hole in the panel (errata #1, #2).
- The **E-Tuner** of the V1032 is not part of the rebuild: this circuit has nothing that takes its place.

## Safety

How the mains side is built and tested is described in one place only:
[docs/03, "Mains side"](03-wiring-harness.md#mains-side-off-the-board-read-this-before-you-open-the-amplifier). The rules:

- **Pull the plug** before you open or touch anything; the power switch is not enough. Empty the big filter capacitor (on
  the rebuilt amplifier: wait three minutes), then **measure: below 1 V**.
- **A mains fuse** in the line wire, in front of the power switch: T800 mA, slow, 250 V at 120 V mains, T400 mA at 230 V.
  `F1` on the board sits behind the transformer and does not protect against a fault in it.
- **A three-core mains cord**, its earth on a stud of its own on the chassis.
  **Never lift or interrupt the mains earth, not even through a capacitor.** Hum is cured elsewhere.
- **The line-reverse switch and every capacitor from a mains wire to the chassis come out** (errata #53).
- **The strings are earthed through one single bond** between the board and the chassis. Check it before anybody plays: below
  0.5 Ω from the earth pin of the plug to the sleeve of input 1.
- **Measuring with the power on:** clip the meter on first, then switch on, one hand away. Never near the mains wiring.

## Appendix: schematic resources
- Original V1031 schematic: schematicheaven.net (free PDF)
- GeoFEX repair-board documentation: geofex.com
- Vox Showroom: voxshowroom.com (under-the-hood photos)
- Reverb.com schematic package: high-resolution factory scans
