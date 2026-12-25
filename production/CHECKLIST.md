# Checklist: before you pay, when the parcels arrive, before the first power-up

For the board that JLCPCB assembles. What to click, file by file: [`smd/README.md`](smd/README.md). Limits of the boards and
costs: [docs/04](../docs/04-jlcpcb-fabrication.md). The first tests, in their order: [`BRING-UP.md`](BRING-UP.md).

No board of this design has been built yet. Have two of the five boards assembled and finish one before you fit parts to the other.

## What the tools have checked already

The circuit against the data sheets, the board against the circuit and against JLCPCB's limits, polarity marks, hole sizes,
ground system, order package, parts lists and simulations. The result of the last complete run is
[`kicad/reports/verify-smd.txt`](../kicad/reports/verify-smd.txt). They cannot see your chassis, your transformer, whether a shop's
order number belongs to the part, or what is really in the parcel. That is what this list is for.

## Before you pay for the boards

- [ ] **The package is the checked one.** The last line of `kicad/reports/verify-smd.txt` says that all checks passed, and
      `sha256sum production/smd/cambridge_reverb_smd-gerbers.zip` prints the number that stands beside this file name in the first lines of
      the report. The word FAIL or INCOMPLETE there, or a zip whose name ends in `-NOT-VERIFIED`: do not order; run
      `kicad/gen/build.sh smd --no-route`. It makes the package of this board again and checks it; if a check fails, the last lines name it.
- [ ] **The parts that JLCPCB fits are in stock, and the order numbers are right:** `python3 kicad/gen/jlc_parts.py --check` asks JLCPCB about
      each of them. Replacements for the scarce ones are in `smd/README.md`.
- [ ] **The chassis is measured** ([docs/07](../docs/07-chassis-measurement.md)):
  - Board 170 × 105 mm, four 3.2 mm holes for M3 on a rectangle of 160 × 95 mm, 5 mm in from the edges. (Hand-soldered board: 190 × 115 mm,
    holes 180 × 105 mm.) For a drilling template print `smd/cambridge_reverb_smd-assembly.pdf` at 62.5 % (it is drawn 1.6 : 1) and check
    the 160 mm with a ruler.
  - Height: `C_main` stands 42 mm above the board, with 10 mm standoffs 54 mm above the floor of the chassis.
  - Behind the edge with `IC_PA`: a strip 34 mm deep and 185 mm long for the heatsink, which stands 86 mm high with the air below it.
    Less room: choose a smaller one before you order ([docs/05](../docs/05-thermal-placement.md#the-heatsink-of-the-lm1875)).
- [ ] **The old transformer is good** ([docs/03](../docs/03-wiring-harness.md#transformer)), all tested with the plug out: it is made for your mains
      voltage, it has a centre tap (ohmmeter), and it has passed an insulation test at 500 V: primary to secondary and both to the core at least
      10 MΩ. If you have no insulation tester, let someone test it, or order the AS-0524. **Do not connect it to the mains yet:** its voltage is
      measured when the new mains side is finished. The board is the same for both transformers; `JP_BR` stays open (errata #26).
- [ ] **The new pots fit your panel and your knobs:** hole 7.5 mm, shaft 6 mm; for knobs with a 1/4 inch hole take the alternatives in the parts list
      ([docs/08](../docs/08-verified-bom.md)). The original's values do not fit this circuit.
- [ ] **The other old parts that stay have passed the checks** in [docs/08](../docs/08-verified-bom.md): reverb tank, loudspeaker, MRB inductor,
      jacks, pedal. What fails is ordered now as well: group "only if the original part is missing or unfit" of the parts list. Jacks, loudspeaker
      and pedal are not on it: they have to fit your panel and cabinet.
- [ ] **Options that are easy to get wrong:** Mark on PCB = Remove Mark; stack-up JLC04161H-7628 (set "Specify Stackup" to Yes first) with 0.5 oz inner
      copper; PCBA Economic, Top Side, 2 pieces; Confirm Production file and Confirm Parts Placement = Yes, **both with "Do not confirm automatically"**.
- [ ] **JLCPCB's Gerber viewer** shows the same as the six pictures `smd/cambridge_reverb_smd-view-*.svg`, layer by layer.
- [ ] **The placement preview** is for reference only: see that all parts lie on the board, nothing more. Do not change the placement file because
      a part looks turned here.
- [ ] **The parts you solder** are ordered from [`bom/bom-smd-grouped.csv`](../bom/bom-smd-grouped.csv). Begin with the VTL5C1 and buy two: no large distributor
      has it, the list names two dealers, and there is no replacement for it. The heatsink comes from the shop of HeatsinkUSA, cut to length: order it when the
      chassis is measured. Before you pay, compare the maker's part number of every line in
      the shopping cart with the list; the LM1875 needs exactly the ending that stands there.

## After you have paid

The files that count are made by JLCPCB's engineers after the order. An e-mail tells you when they lie in "Order History". Without "Do not confirm
automatically" JLCPCB goes on by itself: 48 hours after the production file is ready, 72 hours after the placement file is ready.

- [ ] **Confirm Production File:** download it, open the Gerber files of its folder `ok` in a Gerber viewer, and compare them with the six pictures
      once more. Two or three more unplated holes of 1.15 mm near the corners, here or only on the finished boards, are right: JLCPCB's tooling
      holes for the assembly. None may sit on a track.
- [ ] **Confirm Parts Placement:** the boards are assembled from this picture. `D1`, `D2`, `D_ref`, `D_det` and `D_mrb`: the "−" (cathode) at the `K`.
      `Q1`, `Q2`, `Q_rec`, `Q_trem`, `Q_mute`, `Q_unmute` and `Q_mrb`: the single pin on the single pad. The direction of `D_in` and `D_fst` does not matter. If one is wrong, choose "No, modification needed"
      and write what is right.

## When the parts arrive

- [ ] `IC_PA`: the leads stand in two rows, 4.0 mm apart.
- [ ] `VTL1`: which lead is marked `+`? That is the anode of the LED. The bevelled corner of the case does not tell you (errata #56). No mark, or only
      a coloured dot: find the anode with a diode tester. Then 9 V through 1 kΩ into the LED: the cell falls from above 1 MΩ to about 1 kΩ.
- [ ] SPEED pot: the resistance of *both* halves rises when you turn it the same way. If one rises and one falls, it is a balance pot: wrong part.
- [ ] Lead spacing: `C_main` 7.5 mm (can 18 mm), `C_out` 7.5 mm (16 mm), `C_filt1` and `C_filt2` 5.0 mm (12.5 mm).
- [ ] `LED_rate` and `LED_lim` are plain red: 1.6 to 1.9 V on the diode tester, the black probe on the shorter lead (the cathode, `K`).
- [ ] Fuses: `F1` on the board T1.6A; mains fuse T800 mA at 120 V (T400 mA at 230 V).

## When the boards arrive

- [ ] Look and measure, before you solder: [BRING-UP](BRING-UP.md), step 1. Boards that were not assembled may come with tin on their pads: no fault.

## Before the first power-up

- [ ] All holes in the chassis are drilled, those for the heatsink too, and every chip of metal is out
      ([docs/05](../docs/05-thermal-placement.md#order-of-work)).
- [ ] Mains side finished and tested without the board, as in [docs/03](../docs/03-wiring-harness.md#test-it-before-the-board-is-connected): three-core cord,
      earth on its own stud, fuse in the line wire, line-reverse switch and its capacitor removed. The transformer gives at most 26 V AC from each
      end to the tap at 120 V mains, with nothing connected. If it gives more, order the AS-0524.
- [ ] Hand parts soldered and measured again: 0 Ω between `GND` and `PGND` ([BRING-UP](BRING-UP.md), step 2).
- [ ] Heatsink here, its fins painted matt black, with the two angle brackets that fasten it to the chassis (`HS_FIX`), the insulating kit, the longer
      screw for the LM1875 (`SCR_LM1875`) and thermal grease
      ([docs/05](../docs/05-thermal-placement.md)). The LM1875 never runs without it.
- [ ] At hand: load resistor, series lamp in a covered holder, terminal strip, safety glasses, and a lead for the test tone (3.5 mm plug, 1 kΩ,
      220 Ω, 6.3 mm plug). Only the load resistor is on the parts list. Wear the glasses when you switch on for the first time: an electrolytic capacitor that
      is turned round can burst. Then [BRING-UP](BRING-UP.md), step 3.

## Only you can decide or do this

- [ ] Mains side: inlet with a fuse drawer, or the original cord entry with a panel fuse holder (`MAINS_A` or `MAINS_B` in the parts list,
      and the small parts `MAINS_SMALL`).
- [ ] Third input jack: a guitar input like the other two, wired to them and not to the board ([docs/03](../docs/03-wiring-harness.md#input-jacks)).
- [ ] The wiring keeps to the ground-loop rules in [docs/03](../docs/03-wiring-harness.md).
- [ ] **Before anybody plays:** the socket has a working earth (a plug-in socket tester shows it), and there is less than 0.5 Ω from the earth pin of
      the plug to the sleeve of input 1 ([BRING-UP](BRING-UP.md), step 7). The insulation of the LM1875's tab was measured earlier in that step, before
      the jacks went into the panel. Now the meter shows 0 Ω from tab to chassis in any case.
