# Vox Cambridge Reverb — Part 8: Parts to Reuse (formerly: Verified In-Stock BOM)

> Reconstructed document — see `PROVENANCE.md`. **Do not order from this page.** It was a stock search of April 2026.
> The search is history and has been taken out: parts have changed since, and some of the order numbers were wrong. The
> parts lists are now made from the circuit itself:
>
> - [bom/bom-smd-grouped.csv](../bom/bom-smd-grouped.csv): what you buy for the SMD board. What JLCPCB fits stands in
>   `production/smd/bom-jlcpcb.csv`.
> - [bom/bom-grouped.csv](../bom/bom-grouped.csv): the same for the board you solder completely by hand.
>
> Only the table of the parts to reuse is still valid. It was corrected in December 2026.

## Parts to reuse from the original amp

> **Before you touch anything inside:** pull the plug, empty the big filter capacitor, measure below 1 V
> ([docs/03](03-wiring-harness.md#every-time-before-you-touch-anything-inside)). All checks below are done with the
> plug out. The one exception is the voltage of the transformer; that is done as described in docs/03 and in no other
> way.

Do the checks **before** you order, all but one: the voltage of the transformer can be measured only when the new mains
side is finished. What fails is replaced by the item in the last column. Items with a name like `T1_NEW` are in the
parts list, group "only if the original part is missing or unfit"; `MAINS_A`, `MAINS_B`, `HS_LM1875` and the pots
in the groups before it. Jacks, loudspeaker, power switch and pedal are on no list: they have to fit your panel and
cabinet.

| Part | Check | Keep it if | Otherwise |
|---|---|---|---|
| **Power transformer T1** | windings and insulation at 500 V; later the voltage: [docs/03, "Transformer"](03-wiring-harness.md#transformer) | made for your mains voltage; centre tap; insulation at least 10 MΩ; 24 to 25 V AC from each end to the tap without load, **at most 26 V** at 120 V mains | `T1_NEW`, [docs/09](09-transformers-magnetics.md) |
| The six pots | none | **five are never reused**, VOLUME may be: see below | `POT_...` on the parts list |
| Input jacks (3) | does the tip spring hold the plug? Is there a third lug with 0 Ω to the tip lug, open as soon as a plug is in? | the plug sits firmly, the contact is clean | switched jacks. Without that contact they work too, but an empty input is not silent: [docs/03](03-wiring-harness.md#input-jacks) |
| Footswitch with its DIN cable | press one button after the other: which two pins of the plug close? Write it down | all three buttons switch reliably | |
| Loudspeaker (10" Gold Bulldog) | ohmmeter; push the cone gently and evenly | about 3 to 3.5 Ω: that is a loudspeaker of 4 Ω, the original's value. One of 8 Ω reads 6 to 7 Ω and works as well. It moves freely, no rubbing, no tears | one with 4 or 8 Ω |
| Reverb tank | ohmmeter at the INPUT socket | **about 200 Ω**; the springs hang freely. Anything from under 1 Ω to about 60 Ω is the wrong type | `REV1_NEW`, [docs/09](09-transformers-magnetics.md#reverb-tank) |
| MRB inductor | ohmmeter | 50 to 100 Ω | `L1_NEW`, two in series, [docs/09](09-transformers-magnetics.md#mrb-inductor) |
| Power switch | ohmmeter, switch it ten times | 0 Ω closed, open when off, every time | one for the mains voltage |
| Fuse holder, cord entry | [docs/03](03-wiring-harness.md#fuse-and-cord-entry-two-ways-your-choice) | not cracked, not loose | `MAINS_A` or `MAINS_B` |
| Chassis, panels, knobs | [docs/07](07-chassis-measurement.md) | no cracks, no deep rust | |
| Heatsink bracket of the old output transistors | [docs/05](05-thermal-placement.md) | flat back, room for the board, and it stays cool enough | `HS_LM1875` |

**The pots.** Every control keeps its name, its hole and its function. The values of the old pots belong to the old circuit, though
(errata #68; the original's values are those of the [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf)):

| Control | Original | Needed here | What the old one would do here (simulated) |
|---|---|---|---|
| VOLUME | 10k | 250k audio | it works; only the bright capacitor `C_treble` does nothing then |
| BASS | 10k | 250k linear | [−3.1](../spice/results/sweep_tonestack.txt "original_pot=bass at=down | 100 Hz=") to [+2.3 dB](../spice/results/sweep_tonestack.txt "original_pot=bass at=up | 100 Hz=") at 100 Hz instead of −7.2 to +5.1 |
| TREBLE | 10k | 250k linear | [−1.3](../spice/results/sweep_tonestack.txt "original_pot=treble at=down ... 10 kHz=") to [+2.7 dB](../spice/results/sweep_tonestack.txt "original_pot=treble at=up ... 10 kHz=") at 10 kHz instead of −16.2 to +5.9 |
| REVERB | 3k | 100k audio | [24.7 dB](../spice/results/ac_reverb_recovery.txt "pot_3k ... to BLEND=") of gain behind the springs instead of 35.0: 10 dB less reverb, 13 dB less at 100 Hz |
| SPEED | 50k | 250k linear, two on one shaft | the tremolo needs both halves; the old pot has one |
| DEPTH | 1M | 100k linear | half way [0.4 dB](../spice/results/tran_tremolo_depth.txt "original_pot depth_pot=0.5 | ... DEPTH=") of tremolo instead of 3: everything happens in the last twentieth of the travel |

**Before you order them, compare the shafts.** The five from Digi-Key on the parts list have a 6 mm shaft and need a 7.5 mm hole. If your
knobs want 1/4 inch (6.35 mm), take the types under "alternatives": Taiwan Alpha, 7 mm hole, from the shop that has the SPEED pot.

**Not reused:** the original circuit board, the driver and reverb transformers (T2, T3), every electrolytic capacitor, the
line-reverse switch with its capacitor, a mains cord with two cores.

## What it costs

US dollars, prices of 23 and 24 December 2026, before shipping and duty. For the SMD board:

| | |
|---|---:|
| assembly by JLCPCB with its parts, two / five of the five boards ([docs/04](04-jlcpcb-fabrication.md)) | 35 / 47 |
| five bare boards: an estimate, the quote decides | 35 to 60 |
| what you buy and solder for one amplifier: heatsink, six pots and one VTL5C1 included, wire, brackets and grease not | 94 |
| mains side, way A or B, without cord and small parts | 6 or 8 |
| **first amplifier, when the other originals can stay** | **about 170 to 210** |
| if they cannot: transformer 20, two inductors 40, tank 33 euros | |
