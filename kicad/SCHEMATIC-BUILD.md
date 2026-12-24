# The schematic: how it is made, how to read it, what to leave alone

Both boards have the same circuit. It is written down in `gen/gen_kicad.py`: every part with its value, its footprint
and the net on each pin. The drawings, the boards and the parts lists are made from that file. The circuit has been
checked by rules and in simulation; nothing has been built or measured yet.

| | SMD board (`smd/`) | THT board |
|---|---|---|
| parts + test points | 173 + 29 | 167 + 28 |
| nets / pins | 94 / 425 | 93 / 412 |
| KiCad's rule check (ERC, KiCad 8.0.9) | 0 messages | 0 messages |

The present count stands in `reports/verify-smd.txt` and `reports/verify-tht.txt`. Not fitted, and crossed out on the
sheets: `JP_BR`, `C_s1`, `C_s2`, `C_mrb_450`.

## Files

| file | written by |
|---|---|
| `gen/gen_kicad.py` | hand. This is the circuit |
| `cambridge_reverb.kicad_sch` + 8 pages; `smd/cambridge_reverb_smd.kicad_sch` + 8 pages | `python3 kicad/gen/gen_kicad.py --profile tht` or `--profile smd` |
| `symbols/cr_primitives.kicad_sym` (resistor, capacitor, op-amp ...) | the same script |
| `symbols/cambridge_reverb.kicad_sym` (vactrol, reverb tank, footswitch) | hand |
| `cambridge_reverb.kicad_pro` | hand: design rules, widths of the net classes, which tests are on. The script renews the list of pages and which net belongs to which class |
| `smd/cambridge_reverb_smd.kicad_pro`, `.kicad_dru`, `smd/sym-lib-table`, `smd/fp-lib-table` | `gen_kicad.py --profile smd`, from the files one level up |
| `power_amp_classa.kicad_sch`, `.kicad_pro` (an exploration, on neither board) | `python3 kicad/gen/gen_classa.py` |

The same circuit gives the same files, byte for byte, on every run. The script ends with exit code 1 and a list when
something is wrong: a net with a single pin, a reference used twice, two nets on one point, a wire that ends in
nothing, a text or a symbol on top of another one or outside the page. It still writes the sheets, so that you can
look at the place. Do not use them.

## Reading the sheets

Open `smd/cambridge_reverb_smd.kicad_pro` (or `cambridge_reverb.kicad_pro`) in KiCad 8. For paper:

```
kicad-cli sch export pdf -o schematic.pdf kicad/smd/cambridge_reverb_smd.kicad_sch     # 9 pages, A3
```

- **Page 1** shows the signal path. Every block is one of the other pages: double-click it.
- A **flag** carries the name of a net. An arrow that points out: this page makes the signal. An arrow that points in:
  it comes from another page. A plain box: the net stays on this page. The numbers in brackets are the other pages it
  goes to. A net has the same name on every page and on the board.
- `GND` (triangle), `PGND` (three bars), `+17V` and `+33V5` have symbols of their own and are the same net everywhere.
- A diamond (`PWR_FLAG`) is no part. It tells the rule check where a supply enters.
- Pages 2 to 8 have a table "TEST POINTS": the word printed on the board, the net, the DC voltage to expect against
  `GND`, and in brackets what is still normal.
- The title block says which board the sheet belongs to. The two sets look alike; the parts lists do not.

| page | what is on it |
|---|---|
| 1 Overview | the signal path |
| 2 Power Supply | transformer, rectifier, reservoir `C_main`, the fuses F1 and F2; LM317 for +17 V; the mid-rails `VBIAS_R` and `VBIAS_T` |
| 3 Preamp | two JFET stages |
| 4 Tone Stack | IC3 (TL074): input buffer, bass, treble, mid cut, make-up gain; volume; a mid-rail of its own, `VBIAS_3`; the tap for IN3 |
| 5 Reverb | IC1 (TL072): tank driver and dry / wet summer; tank; recovery stage |
| 6 Tremolo | IC2 (TL072): oscillator (LFO) and output buffer; depth, LED driver, vactrol |
| 7 MRB | the feedback of the output buffer: gain 1, or a boost at 620 Hz while the pedal's button is pressed |
| 8 Power Amp | LM1875; the mute that keeps the loudspeaker quiet at switch-on and switch-off, with its mains detector |
| 9 Switching / I-O | input jacks, footswitch socket, loudspeaker, the point where the grounds meet |

## In KiCad: what you may do and what not

Look, measure and print as much as you like. Opening the project changes none of its files: KiCad puts a `.kicad_prl`
with the window settings beside them, which git ignores.

**Do not change the circuit in KiCad.** The boards and the parts lists are made from the script, not from the
drawings, and its next run overwrites the drawings.

**Never annotate.** `R_fb`, `IC_PA`, `Q_rec` are fixed names: they are printed on the board and used in the parts
lists, the documents and the simulations. KiCad calls a name without a number at its end "not annotated" and offers to
change it. That would rename more than a hundred parts (`R_fb` would become `R_fb1`).

| in KiCad 8.0.9 | |
|---|---|
| open, zoom, search, print, export a PDF | yes. The line "created by an older version of KiCad ... converted ... when saved" is harmless |
| click a part in the schematic and find it on the board | yes: it is marked there |
| rule check in the schematic window (Inspect > Electrical Rules Checker) | yes. A yellow line says that the schematic is not annotated, and one entry says `Item not annotated: C_adj?`. Both are expected. **Anything else is a real fault.** `kicad-cli sch erc` shows 0 messages |
| rule check in the board window (Inspect > Design Rules Checker) | yes: 0 errors, 0 unconnected. Leave "Test for parity between PCB and schematic" off: KiCad then wants to annotate first |
| compare board and schematic | on the command line: `kicad-cli pcb drc --schematic-parity --severity-all kicad/smd/cambridge_reverb_smd.kicad_pcb`. `gen/verify.py` does it too. In the windows: see below |
| Tools > Annotate Schematic | **no** |
| Update PCB from Schematic (F8) | **no**: it insists on annotating first and then renames those parts on the board. It adds and removes nothing |
| Update Schematic from PCB | **no** (not tried) |
| Update / Change Footprints from Library (board window) | **no** (not tried): the boards leave out the copper that a through-hole pad has no use for on the inner layers, and this would bring it back |
| save a sheet | not needed. If it happened: the circuit is unchanged, all sheets are in KiCad 8's own format, `gen/verify.py` still passes (tried with both boards), and the next build writes them back |

To compare board and schematic in the windows without annotating:

1. Write a netlist: `kicad-cli sch export netlist -o board.net kicad/smd/cambridge_reverb_smd.kicad_sch`.
2. In the board window: File > Import > Netlist. Choose "Link footprints using component tstamps (unique ids)", then
   "Load and Test Netlist".
3. Read the list, then close the window without updating the board. No line with "Change", "Reconnect" or "Add" means:
   no difference.

`kicad-cli` prints "Warning: schematic has annotation errors" for these schematics. The reason is the same, the names
without a number; nothing is wrong. All of this is about KiCad 8.0.9. No other version was tried.

## Changing the circuit

Change `gen/gen_kicad.py` and follow the steps in `README.md`, "Changing something". A part is one line: symbol,
reference, value, place on the page (in steps of 2.54 mm), net on each pin. The script draws the wires and the flags.
If it says that two texts collide, move the part by a step or two.

## Numbering of pins

- Diodes and LEDs: pin 1 = cathode (pad 1 of KiCad's footprints).
- Pots: 1 = counter-clockwise end, 2 = wiper, 3 = clockwise end.
- Vactrol: 1 = LED cathode, 2 = LED anode, 3 and 4 = the photocell. A lead marked `+` or `LED+` is the anode. The
  bevelled corner of the case is no guide (errata #56).
- JFETs: 1 = drain, 2 = source, 3 = gate.
- LM1875: 1 = + input, 2 = − input, 3 = ground, 4 = output, 5 = supply. LM317: 1 = adjust, 2 = output and tab, 3 =
  input.

`gen/verify.py` checks all of them on the finished board: function, place, hole size and the mark on the silkscreen.

## Decisions worth knowing

- **Mid-rails.** The op-amps run from a single 17 V supply, so their inputs rest at 8.5 V. Three dividers, each two
  4.7 k with 47 uF, supply it: `VBIAS_R` (reverb and output buffer), `VBIAS_3` (tone stack) and `VBIAS_T` for the
  tremolo oscillator alone, because the oscillator moves it by
  [0.2 to 1.0 V](../spice/results/sweep_lfo_speed.txt "250k_lin rotation=... VB_T=") (errata #37). The recovered notes
  have none.
- **Dry / wet summer** in IC1-B: output = −(1.8 x dry + 6 x wet). Dry is always on, wet comes from the REVERB control.
  It rests at 8.5 V and clips at [1.5](../spice/results/tran_reverb_mixer.txt "dry=4 V pk at TONE_OUT | BLEND") and
  [15.5 V](../spice/results/tran_reverb_mixer.txt "dry=4 V pk at TONE_OUT | BLEND 1.5 .."), simulated.
- **Output buffer** in IC2-B, between the tremolo and the power amplifier. Its feedback is the MRB (errata #67).
- **Footswitch** (errata #27): each button closes its line to ground. `FS_REV` closed = reverb off, `FS_TREM` closed =
  tremolo off, `FS_MRB` closed = MRB **on**.
- **Rectifier** (errata #26): the centre tap goes to `PGND`. The bridge's minus pin is on a net of its own, `BR_NEG`.
  `JP_BR` links it to `PGND` only for a transformer with a single 24 V winding and no tap; then the `CT` pad stays
  empty.
- **Separate grounds** (errata #32): signal ground, power ground, the loudspeaker's return and the shield of the
  tank's cable are nets of their own. `PCB-NOTES.md`, "Grounds", says where they meet.
- **IN3** is a tap behind the volume control, neither a guitar input nor an effects return (errata #63). Leave it
  unwired, or use it as a line output into 100 k or more.
- **Order of the effects** (reverb, tremolo, MRB, power amplifier): an assumption where the recovered notes say
  nothing. In the original the MRB sits at the tone controls, in front of VOLUME. As long as nothing distorts, the order makes no
  difference.
- **Tone stack**: designed for this rebuild (errata #20). The values of the original module 25-5274-2 were never
  found.
