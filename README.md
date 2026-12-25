# Vox Cambridge Reverb (V1031/V1032) — Electronics Rebuild

New electronics for a Vox Cambridge Reverb, a solid-state guitar amplifier of 1966/67. The original circuit comes out.
One new board takes its place, with parts you can buy today. Chassis, panels, loudspeaker and foot pedal stay, the
reverb tank only if its input coil is the right one. Every control sits in an old hole.

> **Nothing has been built or measured yet.** Every figure here is simulated or calculated.

## Where it stands

- **One circuit, two boards.** Order the **SMD board** (`kicad/smd/`, 170 × 105 mm): JLCPCB, a maker of circuit boards,
  fits the small parts, you solder the rest. The other one, the **THT board** (`kicad/`, 190 × 115 mm), is soldered by
  hand completely.
- **Both boards are drawn, routed and checked.** The result is in `kicad/reports/verify-smd.txt` and `verify-tht.txt`.
  Order a board only if the last line of its report says that all checks passed.
- **An audit in December 2026** found faults that the earlier checks had missed ([errata](docs/errata.md) #44 to #68).
  Circuit and boards have changed. **Do not order from files of November 2026.**

## What it should do

- **Power: about 13 W** into the original loudspeaker (4 ohm) at 120 V mains, with the transformer on the parts list:
  [13.3 W](spice/results/full_amp.txt "power4.120V.sustained =") for a held note, [9.0 W](spice/results/full_amp.txt "power.120V.sustained =") into 8 ohm.
- **The panel stays as it is:** VOLUME, TREBLE, BASS, REVERB, SPEED and DEPTH keep their names, places and functions. Five of the
  six pots need another value than the original's, about 14 dollars together ([docs/08](docs/08-verified-bom.md)).
- **Preamp:** two JFET stages, [20.7 dB](spice/results/dc_preamp_jfet.txt "bypass_caps=none ... preamp=") of gain, clean.
  Nothing to trim: 8.5 to 14 V at the drains is right, and the source resistors stay 2.2 kΩ.
- **Tone:** BASS, TREBLE, and a MID CUT switch in the hole of the old line-reverse switch.
- **Reverb:** with the old tank, if its input coil has about 200 ohm. Do not count on it: the original drove its tank
  through a transformer, and such a tank is usually of another type. [docs/09](docs/09-transformers-magnetics.md) names
  the one to buy then.
- **Tremolo:** 0.58 to 10 Hz. The loudness swings by [16 dB](spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=")
  with a typical vactrol (`VTL1`, the light-controlled resistor), by 11 to 21 dB with others.
- **MRB** ("mid resonance boost", a button of the foot pedal): the middle gets [13.4 dB](spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") louder around
  [617 Hz](spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") while the button is pressed, and nothing gets quieter. The original's button did
  [14.4 dB](spice/results/ac_mrb_original.txt "controls_half ... best="), simulated from its factory schematic (errata #67).
- **Three guitar inputs, as in the original:** the third jack is wired to the other two, not to the board ([docs/03](docs/03-wiring-harness.md#input-jacks)).
  The pad `J_IN3` is no input but a tap behind the volume control: leave it empty, or use it as a line output into 100 kΩ or more.
- **No bang when you switch it on or off**, not even after a short power cut: the board mutes itself, and no relay is
  needed. The loudspeaker gets about [0.5 V](spice/results/full_amp.txt "switch.typical.cold =") for a moment, and
  [4 V](spice/results/full_amp.txt "switch.worst.off =") in the worst case calculated (errata #66).

## What to do next

**Before you reach into the old amplifier:** pull the plug, empty the big capacitor, and measure less than 1 V across it.
[docs/03](docs/03-wiring-harness.md#every-time-before-you-touch-anything-inside) says how.

1. **Photograph and measure the old amplifier:** [photos/CAPTURE-CHECKLIST.md](photos/CAPTURE-CHECKLIST.md) and
   [docs/07](docs/07-chassis-measurement.md). Take the pictures before you remove anything.
2. **Look at the mains side and test the parts that stay**, all with the plug out: first section of
   [docs/03](docs/03-wiring-harness.md), and [docs/08](docs/08-verified-bom.md).
3. **Order:** [production/CHECKLIST.md](production/CHECKLIST.md).
4. **Drill and file while the chassis is empty**, then take out every chip of metal:
   [docs/05](docs/05-thermal-placement.md#order-of-work).
5. **Build the new mains side and test it without the board:**
   [docs/03](docs/03-wiring-harness.md#test-it-before-the-board-is-connected). Only now can the voltage of the
   transformer be measured.
6. **Build the board and switch on, step by step:** [production/BRING-UP.md](production/BRING-UP.md). It ends with a form
   for the readings that no simulation can give.

## Before you order

- [ ] The chassis has room for the board (54 mm of height), and behind one edge for the heatsink: 34 mm deep, 185 mm wide,
      86 mm high. [docs/05](docs/05-thermal-placement.md#the-heatsink-of-the-lm1875) names smaller ones.
- [ ] The mains cord has three cores, with earth. If not, choose one of the two ways in docs/03.
- [ ] The old transformer is made for your mains voltage, has a centre tap, and has passed an insulation test at 500 V
      ([docs/03](docs/03-wiring-harness.md#transformer)). Otherwise buy the new one on the parts list, an AnTek AS-0524.
      The voltage of the old one is measured later, when the new mains side is finished.
- [ ] The other old parts that stay (tank, loudspeaker and others) have passed the checks in
      [docs/08](docs/08-verified-bom.md).
- [ ] The new pots fit the panel and your knobs: compare holes and shafts ([docs/08](docs/08-verified-bom.md)).
- [ ] The vactrol VTL5C1 is ordered, two pieces. It comes first: only small dealers have it, and nothing else fits. The
      parts list names two dealers.
- [ ] JLCPCB makes at least five boards. Have only two of them assembled: nobody has tested this design yet.

## What only a real board can show

- **The LM1875 (power amplifier):** how it behaves in the first second after switching on, and whether it stays stable
  with real wires and a real loudspeaker.
- **The op-amps:** what they do near the ends of their input range. The circuit stays away from there.
- **The vactrol:** no two are alike, and the tremolo depends on it.
- **The rest:** the sound, the old tank's springs, hum from the wiring, and whether everything fits.

More about this: [spice/README.md](spice/README.md), "How far to trust it".

## What is where

| You want | Look in |
|---|---|
| the parts to buy | `bom/bom-smd-grouped.csv` (board soldered by hand: `bom/bom-grouped.csv`) |
| the files for JLCPCB, and what to click | [production/smd/README.md](production/smd/README.md) |
| checklists for the order and for the first power-up | [production/](production/README.md) |
| mains side, wiring, ground rules, fault finding | [docs/03](docs/03-wiring-harness.md) |
| how the circuit works, block by block | [docs/02](docs/02-bom-schematics.md) |
| all other documents, and which of them are history | [docs/README.md](docs/README.md) |
| every fault found so far | [docs/errata.md](docs/errata.md) |
| schematic, boards and options such as more gain | [kicad/README.md](kicad/README.md), [kicad/PCB-NOTES.md](kicad/PCB-NOTES.md) |
| the results of the checks | `kicad/reports/` |
| the simulations and their results | [spice/README.md](spice/README.md), `spice/results/` |
| the makers' data sheets | [datasheets/README.md](datasheets/README.md) |
| what changed, and when | [CHANGELOG.md](CHANGELOG.md) |

## Rebuild and check

The scripts in `kicad/gen/` write schematics, boards, parts lists and order files. A full build overwrites whatever was
edited by hand. The tools you need, and how to change something: [kicad/README.md](kicad/README.md).

| Command | What it does | Takes about |
|---|---|---|
| `kicad/gen/build.sh smd` | everything, from the schematic to the checked order files | about 10 minutes, up to an hour if it has to route again |
| `python3 kicad/gen/verify.py smd` | checks the files as they are | 2 to 3 minutes |
| `bash spice/run_all.sh` | runs all simulations again | 10 to 15 minutes |

For the other board write `tht` instead of `smd`.
