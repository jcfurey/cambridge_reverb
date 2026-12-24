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
parts list, group "only if the original part is missing or unfit"; `MAINS_A`, `MAINS_B`, `HS_LM1875` and the SPEED pot
in the groups before it. Jacks, loudspeaker, power switch and pedal are on no list: they have to fit your panel and
cabinet.

| Part | Check | Keep it if | Otherwise |
|---|---|---|---|
| **Power transformer T1** | windings and insulation at 500 V; later the voltage: [docs/03, "Transformer"](03-wiring-harness.md#transformer) | made for your mains voltage; centre tap; insulation at least 10 MΩ; 24 to 25 V AC from each end to the tap without load, **at most 26 V** at 120 V mains | `T1_NEW`, [docs/09](09-transformers-magnetics.md) |
| VOLUME pot | see below | 50k to 250k, audio taper | `POT_VOL_NEW`, 250k audio |
| REVERB pot | see below | 25k to 250k, audio taper | `POT_REV_NEW`, 100k audio |
| BASS and TREBLE pots | see below | 250k, linear | `POT_TONE_NEW`, 250k linear: the tone network is made for this value |
| DEPTH pot | see below | 100k, linear | `POT_DPT_NEW`, 100k linear |
| SPEED pot | none | **it is never reused** (errata #19) | the dual pot 250k linear on the parts list, `POT_SPD_A` / `POT_SPD_B` |
| Input jacks (3) | does the tip spring hold the plug? Is there a third lug with 0 Ω to the tip lug, open as soon as a plug is in? | the plug sits firmly, the contact is clean | switched jacks. Without that contact they work too, but an empty input is not silent: [docs/03](03-wiring-harness.md#input-jacks) |
| Footswitch with its DIN cable | press one button after the other: which two pins of the plug close? Write it down | all three buttons switch reliably | |
| Loudspeaker (10" Gold Bulldog) | ohmmeter; push the cone gently and evenly | about 6 to 7 Ω, moves freely, no rubbing, no tears | one with 8 Ω |
| Reverb tank | ohmmeter at the INPUT socket | **about 200 Ω**; the springs hang freely. Anything from under 1 Ω to about 60 Ω is the wrong type | `REV1_NEW`, [docs/09](09-transformers-magnetics.md#reverb-tank) |
| MRB inductor | ohmmeter | 50 to 100 Ω | `L1_NEW`, two in series, [docs/09](09-transformers-magnetics.md#mrb-inductor) |
| Power switch | ohmmeter, switch it ten times | 0 Ω closed, open when off, every time | one for the mains voltage |
| Fuse holder, cord entry | [docs/03](03-wiring-harness.md#fuse-and-cord-entry-two-ways-your-choice) | not cracked, not loose | `MAINS_A` or `MAINS_B` |
| Chassis, panels, knobs | [docs/07](07-chassis-measurement.md) | no cracks, no deep rust | |
| Heatsink bracket of the old output transistors | [docs/05](05-thermal-placement.md) | flat back, room for the board, and it stays cool enough | `HS_LM1875` |

**The pots.** Ohmmeter on the two outer lugs: that is the value. Then turn the knob to the middle and measure from the
wiper to lug 1: about half of the value is linear, 10 to 20 % is audio taper. Turn it slowly from end to end: the
reading must not jump.

- A VOLUME pot of 1M works almost only in the last tenth of its travel, and sounds very bright below that.
- A REVERB pot of 500k or 1M has nearly all of the reverb in the last tenth. One of 10k costs 4 dB of reverb.

**Not reused:** the original circuit board, the driver and reverb transformers (T2, T3), every electrolytic capacitor, the
line-reverse switch with its capacitor, a mains cord with two cores.

## What it costs

US dollars, prices of 23 and 24 December 2026, before shipping and duty. For the SMD board:

| | |
|---|---:|
| assembly by JLCPCB with its parts, two / five of the five boards ([docs/04](04-jlcpcb-fabrication.md)) | 35 / 47 |
| five bare boards: an estimate, the quote decides | 35 to 60 |
| what you buy and solder for one amplifier: heatsink, controls and one VTL5C1 included, wire and brackets not | 72 |
| mains side, way A or B, without cord and small parts | 6 or 8 |
| **first amplifier, when all originals can stay** | **about 150 to 190** |
| if they cannot: transformer 20, two inductors 40, tank 33 euros, five pots 16 | |
