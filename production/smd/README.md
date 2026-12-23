# Order package: mixed SMD/THT board (`kicad/smd/`, 170 × 105 mm, 4 layers)

Every file here, this one too, is written by `kicad/gen/fab_jlcpcb.py` and `gen_bom.py`: do not edit them.
`python3 kicad/gen/verify.py smd` makes them once more and fails if one is not what the board gives now.
Rebuild everything with `kicad/gen/build.sh smd`. A zip whose name ends in `-NOT-VERIFIED` is left by a build that failed its last check: do not order from it.

**No board of this design has been built or measured yet.** Finish and test one (`production/BRING-UP.md`) before you fit parts to the others.

| File | What it is | Where it goes |
| --- | --- | --- |
| `cambridge_reverb_smd-gerbers.zip` | 13 files: `F_Cu` (signal + ground pour), `In1_Cu` (ground plane), `In2_Cu` (signal), `B_Cu` (ground plane), mask, paste, silkscreen, `Edge_Cuts`, plated and unplated Excellon drill | "Add gerber file" |
| `bom-jlcpcb.csv` | Assembly BOM: 32 lines, 112 parts, an LCSC part number on every line | PCB Assembly, "Add BOM File" |
| `cambridge_reverb_smd-cpl.csv` | Placement file: 112 parts, all on the top side; parts that are not fitted are left out | PCB Assembly, "Add CPL File" |
| `cambridge_reverb_smd-assembly.pdf` | Drawing of the parts you solder, with name and value; crossed out = do not fit | print it |
| `cambridge_reverb_smd-assembly-smd.pdf` | The same for the parts JLCPCB places | for measuring and fault finding |
| `cambridge_reverb_smd-view-*.svg` | `top`, `bottom` (seen from below), and each copper layer (seen from above) | compare with JLCPCB's Gerber viewer |
| `cambridge_reverb_smd-fab-summary.json` | Sizes, counts, KiCad version, checksums | used by `verify.py` |

## Order options

Names as on the public page cart.jlcpcb.com/quote on 2026-12-23. (\*) = shown only after a Gerber file is uploaded, so the wording there could
not be checked: go by the meaning.

| Option | Choose |
| --- | --- |
| Base Material / Layers / Dimensions | FR-4 / 4 / 170 × 105 mm |
| PCB Qty | 5 |
| PCB Thickness | 1.6 mm |
| PCB Color | Green |
| Surface Finish | LeadFree HASL (ENIG works too and costs more) |
| Outer Copper Weight | 1 oz |
| Inner Copper Weight (\*) | 0.5 oz, the default |
| Layer Stackup (\*) | **JLC04161H-7628**, the default for 1.6 mm. The ground rules are made for its 0.21 mm prepreg: no other stack-up |
| Layer Sequence (\*) | L1 = `F_Cu`, L2 = `In1_Cu`, L3 = `In2_Cu`, L4 = `B_Cu` |
| Via Covering (\*) | Tented |
| Min via hole size/diameter | the class with 0.3 mm / 0.4 mm or larger, no extra charge (smallest here: 0.4 mm / 0.8 mm) |
| Mark on PCB | **Remove Mark**. (The text JLCJLCJLCJLC as a place for the order number ended in May 2026; there is none on this board) |
| Electrical Test | Flying Probe Fully Test |
| Gold Fingers / Castellated Holes | No / No |
| Confirm Production file | Yes: you see their finished files first. Answer within 48 hours, after that they start on their own |
| PCB Assembly | on |
| PCBA Type (\*) | Economic |
| Assembly Side (\*) | Top Side |
| PCBA Qty (\*) | 2 or 5: see "What it costs" |
| Tooling holes (\*) | Added by JLCPCB |
| Confirm Parts Placement | **Yes** ($0.45): they wait until you have approved the placement picture |

Holes: 193 plated pads + 453 vias, 4 unplated. Smallest track 0.3 mm, copper 0.5 mm away from the outline: nothing that costs extra. No impedance
control, no blind or buried vias, no via in a pad, no edge plating.

## Before you pay: three things only you can check

1. **The placement picture.** JLCPCB shows every part with its pin-1 or cathode mark.
   - `D1`, `D2`: cathode bar at the `K` of the silkscreen (`D1`'s cathode is on +33V5, `D2`'s on the amplifier's output). Turned round they short the supply.
   - `Q1`, `Q2`, `Q_rec`, `Q_trem`: the single pin on the side of the single pad.
   - `D_in`, `D_fst`: along their two pads; the direction does not matter.

   The angles in the placement file were worked out from JLCPCB's own library drawings (2026-12-23), except for `D_in` and `D_fst`, whose drawing
   could not be read. JLCPCB's engineers may ask about an angle: answer from this list.
2. **Stock.** `python3 kicad/gen/jlc_parts.py --check` asks JLCPCB again. On 2026-12-23 every line was in stock; the lowest was MMBF5457 N-JFET SOT-23
   (`C2830807`) with 39329 pieces, five boards need 20. Replacements of the same value, size and voltage, in stock on that day:
   - H5VND5B ESD diode, 5 V, 20 pF, bidirectional, SOD-523: `C42413899` (H5VND5BA)
   - 100nF 50V C0G 5% 1206: `C97946` (GRM31C5C1H104JA01L)
   - 22nF 50V C0G 5% 1206: `C7500389` (CC1206JRNPO9BN223)
3. **The chassis.** 170 × 105 mm is smaller than the 190 × 115 mm of the original board, but nobody has measured the actual chassis yet (errata #9).

## What it costs

Assembly and its parts: about **$44 for five boards** at the prices of 2026-12-23 (fees $21.19, parts $22.33 with JLCPCB's minimum
quantities and losses; `python3 kicad/gen/jlc_cost.py`). **Not included:** the bare boards, shipping and duty, and the parts you buy and solder yourself (bom/bom-smd-grouped.csv).
JLCPCB makes at least five boards but assembles as few as two of them: then about $32. For a design that nobody has tested yet two are enough to begin with.
3 of the 32 lines are "extended" parts ($3.07 loading fee each per order): 100nF 50V C0G 5% 1206, 22nF 50V C0G 5% 1206, MMBF5457 N-JFET SOT-23.

## What JLCPCB places, and what you solder

- **JLCPCB places 112 parts**, all on the top side: every 0805 and 1206 resistor and capacitor, the diodes `D1`, `D2`, `D_in`, `D_fst` and the transistors `Q1`, `Q2`, `Q_rec`, `Q_trem`.
- **Never fitted unless you know why:** `C_mrb_450`, `C_mrb_750`, `C_s1`, `C_s2`, `JP_BR`. The capacitors are voicing options (`kicad/PCB-NOTES.md`).
  `JP_BR` stays **open** with a centre-tapped transformer (the original has one): fitted, it shorts half the winding (errata #26).
- **You solder 37 parts** and the wire link `R_spk_rtn`, then the wires to the labelled pads (controls, jacks, transformer, tank,
  footswitch, loudspeaker). Shopping list: `bom/bom-smd-grouped.csv`; one row per part with remarks: `bom/bom-smd.csv`.
  The 29 test points take a header pin or a loop of wire if you want one.

| What | Where |
| --- | --- |
| Electrolytic capacitor | `C_adj`, `C_bref`, `C_byp2`, `C_dpt`, `C_drv`, `C_filt1`, `C_filt2`, `C_gain`, `C_main`, `C_out`, `C_pre`, `C_rec_byp`, `C_reg_in`, `C_reg_out1`, `C_rev1`, `C_vb3`, `C_vbr`, `C_vbt` |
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

- `VTL1`: pad 1 (silkscreen `K`) = LED cathode, pad 2 = anode. The Xvive part is marked LED+ at the **anode**: that lead goes to pad 2. Check with a diode tester (errata #56).
- `IC_PA`: tab = power ground. Insulate it from heatsink and chassis (pad **and** shoulder washer), then check with a meter.
- `U1`: tab = +17 V. It stands free on the board and must touch nothing.
- `R_spk_rtn` is a wire link (1 mm): without it no supply rail comes up although `C_main` is charged.
  Before the first power-up there must be 0 ohm between a `GND` test point and the `CT` pad of `T1`. Never add another ground link (errata #32).
- `R_27V` belongs 5 to 10 mm above the board (it gets hot if something behind it is shorted); `C_reg_in` and `C_reg_out1` are aluminium capacitors, not tantalum (errata #51).
- Wiring, chassis bond, mains side: `docs/03`. Heatsink: `docs/05`. The first tests, in their order: `production/BRING-UP.md`.
