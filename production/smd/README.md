# Order package: mixed SMD/THT board (`kicad/smd/`, 170 × 105 mm, 4 layers)

Every file here, this one too, is written by `kicad/gen/fab_jlcpcb.py` and `gen_bom.py`: do not edit them.
`python3 kicad/gen/verify.py smd` makes them once more and fails if one is not what the board gives now.
Rebuild everything with `kicad/gen/build.sh smd`. A zip whose name ends in `-NOT-VERIFIED` has not passed the last check, or nobody has run it yet: do not order from it.

**No board of this design has been built or measured yet.** Finish and test one (`production/BRING-UP.md`) before you fit parts to the others.

| File | What it is | Where it goes |
| --- | --- | --- |
| `cambridge_reverb_smd-gerbers.zip` | 13 files: `F_Cu` (signal + ground pour), `In1_Cu` (ground plane), `In2_Cu` (signal), `B_Cu` (ground plane), mask, paste, silkscreen, `Edge_Cuts`, plated and unplated Excellon drill | "Add gerber file" |
| `bom-jlcpcb.csv` | Assembly BOM: 33 lines, 126 parts, an LCSC part number on every line | PCB Assembly, "Add BOM File" |
| `cambridge_reverb_smd-cpl.csv` | Placement file: 126 parts, all on the top side; parts that are not fitted are left out | PCB Assembly, "Add CPL File" |
| `cambridge_reverb_smd-assembly.pdf` | Drawing of the parts you solder, with name and value; crossed out = do not fit | print it |
| `cambridge_reverb_smd-assembly-smd.pdf` | The same for the parts JLCPCB places | for measuring and fault finding |
| `cambridge_reverb_smd-view-*.svg` | `top`, `bottom` (seen from below), and each copper layer (seen from above) | compare with JLCPCB's Gerber viewer |
| `cambridge_reverb_smd-fab-summary.json` | Sizes, counts, KiCad version, checksums | used by `verify.py` |

## Step by step

1. Open cart.jlcpcb.com/quote and add `cambridge_reverb_smd-gerbers.zip`.
2. Set the options of the table below.
3. Switch on "PCB Assembly", set its options, go on.
4. Add `bom-jlcpcb.csv` and the placement file.
5. List of parts: every line must be found and in stock. Leave none out.
6. Placement preview: see that all parts lie on the board, nothing more. **Do not change the placement file because a part looks turned here**: JLCPCB calls this picture "for reference only".
7. Pay. Then wait for their two e-mails: see "After you have paid".

## Order options

Names as on JLCPCB's page on 2026-12-24; some are shown only after the zip is uploaded.

| Option | Choose |
| --- | --- |
| Base Material / Layers / Dimensions | FR-4 / 4 / 170 × 105 mm |
| PCB Qty | 5 |
| Different Design / Delivery Format | 1 / Single PCB |
| PCB Thickness | 1.6 mm |
| PCB Color | Green |
| Surface Finish | LeadFree HASL, about $5.50 more than the preset with lead (ENIG works too and costs more) |
| Outer Copper Weight | 1 oz |
| Inner Copper Weight | 0.5 oz, the default |
| Specify Stackup | Yes: a window opens. Choose the next line in it, then "Confirm" (no extra charge) |
| Layer Stackup | **JLC04161H-7628**, what they take for 1.6 mm anyway. The ground rules are made for its 0.21 mm prepreg: no other stack-up |
| Layer Sequence | L1 = `F_Cu`, L2 = `In1_Cu`, L3 = `In2_Cu`, L4 = `B_Cu` |
| Via Covering | Plugged: preset for 4 layers, no extra charge ("Tented" is grey there). Not Untented |
| Min via hole size/diameter | the class with 0.3 mm / 0.4 mm or larger, no extra charge (smallest here: 0.4 mm / 0.8 mm) |
| Mark on PCB | **Remove Mark**. (The text JLCJLCJLCJLC as a place for the order number ended in May 2026; there is none on this board) |
| Electrical Test | Flying Probe Fully Test |
| Gold Fingers / Castellated Holes | No / No |
| Confirm Production file | **Yes** ($1.05), and also **"Do not confirm automatically"**: else they go on by themselves after 48 hours |
| Product Description | for the customs: whatever comes nearest to an audio amplifier |
| PCB Assembly | on |
| PCBA Type | Economic |
| Assembly Side | Top Side |
| PCBA Qty | 2: nobody has tested this design yet (5 only if you want to use them all: see "What it costs") |
| Tooling holes | Added by JLCPCB |
| Parts Selection | By Customer: the files name every part. (By JLCPCB costs a fee, and they choose) |
| Confirm Parts Placement | **Yes** ($0.45), and also **"Do not confirm automatically"**: else they go on by themselves after 72 hours |

Leave everything that is not named here as it is preset.

Holes: 197 plated pads + 437 vias, 4 unplated. Smallest track 0.3 mm, copper 0.5 mm away from the outline: nothing that costs extra. No impedance
control, no blind or buried vias, no via in a pad, no edge plating.

## Before you pay: two things only you can check

1. **Stock and part numbers.** `python3 kicad/gen/jlc_parts.py --check` asks JLCPCB again, for each line: is it the right part, is it in stock?
   On 2026-12-24 every line was in stock; the lowest was MMBFJ113 N-JFET SOT-23
   (`C891686`) with 10967 pieces, five boards need 12. Replacements of the same value, size and voltage, in stock on that day:
   - 1N4148W diode 75 V 150 mA SOD-123: `C2099` (1N4148W)
   - H5VND5B ESD diode, 5 V, 20 pF, bidirectional, SOD-523: `C42413899` (H5VND5BA)
   - 100nF 50V C0G 5% 1206: `C97946` (GRM31C5C1H104JA01L)
   - 22nF 50V C0G 5% 1206: `C7500389` (CC1206JRNPO9BN223)
2. **The chassis.** The board needs 170 × 105 mm, 54 mm of height with 10 mm standoffs, and behind the edge with `IC_PA` a strip of 34 × 185 mm for the heatsink,
   86 mm high with the air below it (smaller ones: `docs/05`). Nobody has measured the chassis or the original board yet: `docs/07-chassis-measurement.md`.

## What it costs

Assembly and its parts: about **$47 for five boards** at the prices of 2026-12-24 (fees $24.51, parts $22.71 with JLCPCB's minimum
quantities and losses; `python3 kicad/gen/jlc_cost.py`). **Not included:** the bare boards, shipping and duty, and the parts you buy and solder yourself (bom/bom-smd-grouped.csv).
The bare boards are about $35 to 60 for five (an estimate, no quote). For an address in the USA JLCPCB also collects the import fees in advance.
JLCPCB makes at least five boards but assembles as few as two of them: then about $35. For a design that nobody has tested yet two are enough to begin with;
the other three may come back with tin on their pads (they can go through the same oven), so order five if you want to use them all.
4 of the 33 lines are "extended" parts ($3.07 loading fee each per order): 100nF 50V C0G 5% 1206, 22nF 50V C0G 5% 1206, MMBF5457 N-JFET SOT-23, MMBFJ113 N-JFET SOT-23.

## After you have paid

Both files are in "Order History" when JLCPCB's engineers have made them. An order whose production has begun cannot be cancelled.

- **"Confirm Production File".** Download it: the pictures on the page are for reference only. The folder `ok` in it holds their Gerber files, which are what gets made.
  Open them in a Gerber viewer and compare them with `cambridge_reverb_smd-view-*.svg`: outline, all four copper layers, holes, printed words.
  Two or three more unplated holes of 1.15 mm near the corners, in this file or only on the finished boards, are right: JLCPCB's tooling holes for the assembly.
  None may sit on a track.
- **"Confirm Parts Placement".** This, not the preview, is what the boards are assembled from. Look at each of these parts, not only at the first of a kind:
  - `D_mrb`, `D_det`, `D_ref`, `D1`, `D2`: "−" (the cathode) at the `K` of the silkscreen. `D1`'s cathode is on +33V5, `D2`'s on the amplifier's output: turned round they short the supply.
  - `Q1`, `Q2`, `Q_rec`, `Q_trem`, `Q_mrb`, `Q_mute`, `Q_unmute`: the single pin on the single pad.
  - `D_in`, `D_fst`: along their two pads; the direction does not matter.

  If one is wrong choose "No, modification needed" and write what is right, for example: D1, cathode at the K. The angles in the placement file were worked out from
  JLCPCB's own library drawings (2026-12-23). Where file and silkscreen disagree JLCPCB follows the silkscreen, and here both say the same.

## What JLCPCB places, and what you solder

- **JLCPCB places 126 parts**, all on the top side: every 0805 and 1206 resistor and capacitor, the diodes `D_mrb`, `D_det`, `D_ref`, `D1`, `D2`, `D_in`, `D_fst` and the transistors `Q1`, `Q2`, `Q_rec`, `Q_trem`, `Q_mrb`, `Q_mute`, `Q_unmute`.
- **Never fitted unless you know why:** `C_mrb_450`, `C_s1`, `C_s2`, `JP_BR`. The capacitors are voicing options (`kicad/PCB-NOTES.md`).
  `JP_BR` stays **open** with a centre-tapped transformer (the original has one): fitted, it shorts half the winding (errata #26).
- **You solder 39 parts** and the wire link `R_spk_rtn`, then the wires to the labelled pads (controls, jacks, transformer, tank,
  footswitch, loudspeaker, and the inductor `L1`, which is mounted beside the board). Shopping list: `bom/bom-smd-grouped.csv`; one row per part with remarks: `bom/bom-smd.csv`.
  The 29 test points take a header pin or a loop of wire if you want one.

| What | Where |
| --- | --- |
| Electrolytic capacitor | `C_adj`, `C_bref`, `C_byp2`, `C_det`, `C_dpt`, `C_drv`, `C_filt1`, `C_filt2`, `C_foot`, `C_gain`, `C_main`, `C_out`, `C_pre`, `C_rec_byp`, `C_reg_in`, `C_reg_out1`, `C_rev1`, `C_vb3`, `C_vbr`, `C_vbt` |
| Resistor 1/4 W 1 %, metal film | `R_rec2`, `R_s1`, `R_s2` |
| Dual JFET-input op-amp, DIP-8 + Socket DIP-8, machined pins | `IC1`, `IC2` |
| LED 3 mm, plain red | `LED_lim`, `LED_rate` |
| Adjustable regulator, TO-220 | `U1` |
| Bridge rectifier 4 A 1000 V, KBP | `BR1` |
| Ceramic capacitor C0G | `C_treble` |
| Film capacitor (polyester) | `C_zobel` |
| Fuse 5 x 20 mm, 1.6 A slow, 250 V + Fuse clip for 5 x 20 mm fuses, solder pins | `F1` |
| Optocoupler LED + photocell | `VTL1` |
| Power amplifier, TO-220-5 with formed leads | `IC_PA` |
| Quad JFET-input op-amp, DIP-14 + Socket DIP-14, machined pins | `IC3` |
| Resettable fuse 0.10 A / 0.20 A, 60 V | `F2` |
| Resistor, flameproof wirewound, fusing | `R_27V` |
| Resistor, metal film, flameproof and FUSIBLE, 0.5 W | `R_zobel` |
| Resistor, metal oxide, flameproof | `R_bleed` |

Mistakes that would cost parts:

- `VTL1`: the lead marked `+` goes to the `+` of the silkscreen (pad 2, anode); `K` is the cathode. **Do not go by the bevelled corner of the case**: some
  parts have it at +, others at −. No mark, or only a coloured dot: find the anode with a diode tester first (errata #56).
- `LED_lim`, `LED_rate`: the shorter lead = cathode = `K`. It may be only 1 mm shorter, and the type on the list has no flat side: check with a diode tester.
- `F1`: one end of each clip has a narrow strip that stops the fuse. This end points outwards. Solder both clips with a fuse inserted (errata #65).
- `IC_PA`: tab = power ground. Insulate it from heatsink and chassis (pad **and** shoulder washer), then check with a meter. The heatsink is fastened to the chassis
  before the IC is soldered: the leads must not carry it.
- `U1`: tab = +17 V. It stands free on the board and must touch nothing.
- `R_spk_rtn` is a wire link (1 mm copper, with an insulating sleeve: it crosses other tracks, errata #65). Without it no supply rail comes up although `C_main` is charged.
  Before the first power-up there must be 0 ohm between a `GND` test point and the `CT` pad of `T1`. Never add another ground link (errata #32).
- `R_27V` belongs 5 to 10 mm above the board (it gets hot if something behind it is shorted); `C_reg_in` and `C_reg_out1` are aluminium capacitors, not tantalum (errata #51).
- Wiring, chassis bond, mains side: `docs/03`. Heatsink: `docs/05`. The first tests, in their order: `production/BRING-UP.md`.
