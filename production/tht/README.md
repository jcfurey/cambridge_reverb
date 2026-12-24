# Order package: hand-soldered (THT) board (`kicad/`, 190 × 115 mm, 4 layers)

Every file here, this one too, is written by `kicad/gen/fab_jlcpcb.py --profile tht`: do not edit them.
`python3 kicad/gen/verify.py tht` makes them once more and fails if one is not what the board gives now.
Rebuild everything with `kicad/gen/build.sh tht`. A zip whose name ends in `-NOT-VERIFIED` has not passed the last check, or nobody has run it yet: do not order from it.

**This is not the board that is meant to be ordered** (that is `production/smd/`): it is the same circuit on a larger board for anyone who
wants to solder everything by hand. Nothing of it has been built or measured either.

There is no parts list or placement file for JLCPCB: no part of this board is placed by a machine.

| File | What it is | Where it goes |
| --- | --- | --- |
| `cambridge_reverb_tht-gerbers.zip` | 13 files: `F_Cu` (signal + ground pour), `In1_Cu` (ground plane), `In2_Cu` (signal), `B_Cu` (ground plane), mask, paste, silkscreen, `Edge_Cuts`, plated and unplated Excellon drill | "Add gerber file" |
| `cambridge_reverb_tht-assembly.pdf` | Drawing of the parts you solder, with name and value; crossed out = do not fit | print it |
| `cambridge_reverb_tht-view-*.svg` | `top`, `bottom` (seen from below), and each copper layer (seen from above) | compare with JLCPCB's Gerber viewer |
| `cambridge_reverb_tht-fab-summary.json` | Sizes, counts, KiCad version, checksums | used by `verify.py` |

## Step by step

1. Open cart.jlcpcb.com/quote and add `cambridge_reverb_tht-gerbers.zip`.
2. Set the options of the table below.
3. Pay. Then wait for their e-mail: see "After you have paid".

## Order options

Names as on JLCPCB's page on 2026-12-24; some are shown only after the zip is uploaded.

| Option | Choose |
| --- | --- |
| Base Material / Layers / Dimensions | FR-4 / 4 / 190 × 115 mm |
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

Leave everything that is not named here as it is preset.

Holes: 445 plated pads + 422 vias, 4 unplated. Smallest track 0.3 mm, copper 0.5 mm away from the outline: nothing that costs extra. No impedance
control, no blind or buried vias, no via in a pad, no edge plating.

## After you have paid

The file is in "Order History" when JLCPCB's engineers have made it.

- **"Confirm Production File".** Download it: the pictures on the page are for reference only. The folder `ok` in it holds their Gerber files, which are what gets made.
  Open them in a Gerber viewer and compare them with `cambridge_reverb_tht-view-*.svg`: outline, all four copper layers, holes, printed words.

## What you solder

- **Never fitted unless you know why:** `C_mrb_450`, `C_s1`, `C_s2`, `JP_BR`. The capacitors are voicing options (`kicad/PCB-NOTES.md`).
  `JP_BR` stays **open** with a centre-tapped transformer (the original has one): fitted, it shorts half the winding (errata #26).
- **You solder 159 parts** and the wire links `R_spk_rtn` and `R_gnd`, then the wires to the labelled pads (controls, jacks, transformer, tank,
  footswitch, loudspeaker, and the inductor `L1`, which is mounted beside the board). Shopping list: `bom/bom-grouped.csv`; one row per part with remarks: `bom/bom.csv`.
  The 28 test points take a header pin or a loop of wire if you want one.

| What | Where |
| --- | --- |
| Resistor 1/4 W 1 %, metal film | `R_b1`, `R_b2`, `R_bias1`, `R_bias2`, `R_bias3`, `R_c`, `R_d1`, `R_d2`, `R_det1`, `R_det2`, `R_drv1`, `R_drv2`, `R_drv3`, `R_drvbias`, `R_drvser`, `R_drymix`, `R_e`, `R_fb`, `R_foot`, `R_fx_pad`, `R_g1`, `R_g2`, `R_gL`, `R_gain`, `R_gg`, `R_ina`, `R_inb`, `R_j1`, `R_j2`, `R_j3`, `R_j4`, `R_jb`, `R_lfo_fb1`, `R_lfo_fb2`, `R_lfo_ser`, `R_lfo_sh`, `R_lp`, `R_mid`, `R_midb`, `R_mixfb`, `R_mixp`, `R_mk1`, `R_mk2`, `R_mrb_f`, `R_mrb_fs`, `R_mrb_g`, `R_mrb_pu`, `R_mrb_s`, `R_mute`, `R_obuf_b`, `R_pre`, `R_qb`, `R_rec1`, `R_rec2`, `R_rec_bias`, `R_reg1`, `R_reg2`, `R_rf1`, `R_rf2`, `R_rf3`, `R_s1`, `R_s2`, `R_spk_bl`, `R_tb`, `R_tg`, `R_trem1`, `R_unmute`, `R_vb31`, `R_vb32`, `R_vbr1`, `R_vbr2`, `R_vbt1`, `R_vbt2`, `R_wetmix` |
| Film capacitor (polyester) | `C101`, `C102`, `C103`, `C104`, `C_byp1`, `C_byp3`, `C_byp4`, `C_byp5`, `C_cpl12`, `C_cpl_out`, `C_drymix`, `C_in_pa`, `C_in_pre`, `C_j1`, `C_j2`, `C_lfo1`, `C_lfo2`, `C_mrb_600`, `C_mrb_ctl`, `C_obuf_in`, `C_reg_out2`, `C_res`, `C_rev2`, `C_rev4`, `C_tout`, `C_wetmix`, `C_zobel` |
| Electrolytic capacitor | `C_adj`, `C_bref`, `C_byp2`, `C_det`, `C_dpt`, `C_drv`, `C_filt1`, `C_filt2`, `C_foot`, `C_gain`, `C_main`, `C_out`, `C_pre`, `C_rec_byp`, `C_reg_in`, `C_reg_out1`, `C_rev1`, `C_vb3`, `C_vbr`, `C_vbt` |
| Ceramic capacitor C0G | `C_gg`, `C_j3`, `C_j4`, `C_lp`, `C_mixfb`, `C_mrb_f`, `C_pres`, `C_rf1`, `C_rf2`, `C_rf3`, `C_treble` |
| Diode 1 A 1000 V, DO-41 | `D1`, `D2`, `D_det`, `D_ref` |
| N-channel JFET, SOT-23 + Adapter board SOT-23 to TO-92, pins in the order 1-2-3 | `Q1`, `Q2`, `Q_rec` |
| Dual JFET-input op-amp, DIP-8 + Socket DIP-8, machined pins | `IC1`, `IC2` |
| LED 3 mm, plain red | `LED_lim`, `LED_rate` |
| N-channel JFET for switching, TO-92 | `Q_mrb`, `Q_mute` |
| NPN transistor, TO-92 | `Q_trem`, `Q_unmute` |
| Adjustable regulator, TO-220 | `U1` |
| Bridge rectifier 4 A 1000 V, KBP | `BR1` |
| Ceramic capacitor X7R | `C_dc_blk` |
| Diode 75 V 0.15 A, DO-35 | `D_mrb` |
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
- `R_spk_rtn` (1 mm, with an insulating sleeve, errata #65) and `R_gnd` (0.6 mm) are wire links, one behind the other: if either is missing, no supply rail comes up although `C_main` is charged.
  Before the first power-up there must be 0 ohm between a `GND` test point and the `CT` pad of `T1`. Never add another ground link (errata #32).
- `R_27V` belongs 5 to 10 mm above the board (it gets hot if something behind it is shorted); `C_reg_in` and `C_reg_out1` are aluminium capacitors, not tantalum (errata #51).
- `Q1`, `Q2`, `Q_rec` exist in SOT-23 only: solder them to small adapter boards first; pads 1-2-3 = drain - source - gate.
- Wiring, chassis bond, mains side: `docs/03`. Heatsink: `docs/05`. The first tests, in their order: `production/BRING-UP.md`.
