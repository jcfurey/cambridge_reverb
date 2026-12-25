# The two boards

One circuit, two printed circuit boards. Nobody has built or measured one yet.

| | SMD board | THT board |
|---|---|---|
| For | ordering: JLCPCB fits the small parts, you solder the rest | soldering everything by hand |
| File | `smd/cambridge_reverb_smd.kicad_pcb` | `cambridge_reverb.kicad_pcb` |
| Size | 170 x 105 mm | 190 x 115 mm |
| Mounting holes, 3.2 mm | 5 mm in from the corners: 160 x 95 mm apart | the same: 180 x 105 mm apart |
| Order package | `../production/smd/README.md` | `../production/tht/README.md` |
| Result of all checks | `reports/verify-smd.txt` | `reports/verify-tht.txt` |

The circuit is the same but for this:

| SMD board | THT board |
|---|---|
| `D_in` and `D_fst` protect the input and the tremolo line of the pedal against static | not there |
| chassis pads `J_CHS` | use the `GND` test point beside `+33V5` |
| test point `PGND` | use the pad `CT` of `T1` |
| `R_reg2` + `R_reg2b`, two of 1.5 k | `R_reg2`, one of 3 k |
| `C_mrb_600`, `C_mrb_600b`, `C_mrb_600c`, three of 22 nF: MRB peak at 617 Hz | `C_mrb_600`, one of 68 nF: 608 Hz |

How to rebuild, check or change the boards: `README.md`. Earlier layouts, and why they were given up:
`../docs/errata.md`.

## Where the parts are

Seen from the component side:

```
 o                                                 [LM1875]                      o
     INPUT, PREAMP      | TREMOLO, MRB            | POWER AMP     | POWER SUPPLY
     Q1  Q2             | IC2  VTL1  L1           | C_out         | C_filt1  C_filt2
    --------------------+-------------------------+---------------| R_27V  F2
     TONE               | REVERB                  | +17 V         | C_main
     IC3                | IC1  Q_rec              | U1            | F1  BR1
 o   pots, MID CUT        tank, pedal               loudspeaker     transformer   o
```

- **All wires go to the bottom edge.** Two exceptions on the SMD board: the three input groups stand along the left
  edge, and `J_CHS` in the supply block.
- **The LM1875 stands at the top edge.** The back of its tab is half a millimetre outside the edge, so that a heatsink
  with a flat back can stand beside the board and touch it: `HS_LM1875` in the parts list,
  `../docs/05-thermal-placement.md`. The tab is power ground and must be insulated from the heatsink. The pins stand
  in two rows, 4 mm apart, as TI delivers the part (errata #44).
- `C_byp1`, `C_byp2`, the feedback parts and the Zobel network stand in a fixed block round the LM1875, directly at
  its pins.
- **`U1`, the LM317, stands free** and needs no heatsink. Its tab is +17 V: it must touch nothing.
- The supply current runs upwards through its block: `T1`, `BR1`, `F1`, `C_main`, `F2`, `R_27V`, `C_filt1`, `C_filt2`.
  Mount `R_27V` 5 to 10 mm above the board; it gets hot if something behind it is shorted.
- `L1` is only two pads, for the wires of a coil that is mounted beside the board.
- `C_main` is the tallest part: 42 mm above the board.
- The three bare round spots on the SMD board are marks for JLCPCB's machine. Leave them free.

## Size and mounting holes

**Do not expect the holes of the original board to match.** Nobody has measured the original or the chassis. Measure before you
order (`../docs/07-chassis-measurement.md`), then drill the chassis for the board, use an adapter plate, or change the
board. Leave 34 mm behind the top edge for the heatsink on the parts list. It is 185 mm wide and stands 86 mm high;
`../docs/05-thermal-placement.md` names smaller ones.

The parts fit on these sizes, and on larger ones:

| Board | Sizes, width x height in mm |
|---|---|
| SMD | 163 x 105, **170 x 105** (103 is enough), 175 x 99, 200 x 94, 210 x 92 |
| THT | **190 x 115**, 218 x 110, 234 x 104 |

The SMD board cannot be narrower than 163 mm, the THT board not narrower than 190 mm. 155 x 90 mm is too small for
both. Only the two sizes in bold have been routed; for the others the parts were placed and no more.

To change the size, set `BW` and `BH` in `PROFILES` of `gen/gen_pcb.py`; for other mounting holes add
`HOLES=[(x, y), (x, y), (x, y), (x, y)]`, in millimetres from the top left corner. If the parts do not fit, the script
stops, names the nearest sizes that do, and leaves the old board as it is. It also stops if a part stands on a hole.
The other steps are in `README.md`, "Changing something".

## Four layers

| Layer | What is on it |
|---|---|
| `F.Cu` | parts, traces, and signal ground in between |
| `In1.Cu` | ground plane |
| `In2.Cu` | traces |
| `B.Cu` | ground plane; you solder on this side |

- Stack-up JLC04161H-7628, 1.6 mm thick: outer copper 35 um, inner copper 15 um. Every trace lies 0.21 mm from a
  ground plane. Another stack-up changes that: do not accept one.
- There is no trace on the two planes. If you change copper by hand, keep it so.
- Signal ground on `F.Cu` stays 0.5 mm away from every trace, 1.0 mm from the sensitive ones (class HiZ below).
- Ground vias join the planes: one beside every SMD ground pad, one every 5 mm along the edge, the rest on a grid of
  7.5 mm.
- On the component side no foreign trace runs between the pins of a part. The exceptions are parts whose pins are all on
  power or ground nets (classes HighCurrent and Power below), the bypass capacitors among them: on the SMD board
  `BUFIN` passes between the pads of `C_byp3`, and `AC_OK` under `BR1` and `F1`.
- A few tracks are laid by rule and locked before the autorouter starts, because its own ways were too long: on the SMD board
  the two from the transformer to the rectifier, on the THT board +17 V from `C_byp3` to `IC3`. They stand in `FIXED_WAYS` in
  `gen/gen_pcb.py`.
- The ground pins of leaded parts are joined to one plane only, `In1.Cu`, through narrow spokes, so that a hand iron can
  heat them.
- On the outer sides there is no copper within 3.8 mm of the centre of a mounting hole. A screw head cannot touch
  ground. No foreign copper lies under the bare metal clips of `F1` either (errata #65).

## Net classes

Width / clearance / via (hole), in mm:

| Class | Nets | SMD board | THT board |
|---|---|---|---|
| HighCurrent | transformer and bridge, `VRAW`, `+33V5`, `PA_OUT`, `ZOB`, loudspeaker, `PGND` | 1.5 / 0.25 / 1.2 (0.6) | 1.5 / 0.3 / 1.6 (1.0) |
| Power | `GND`, `+17V`, `+17V_PRE`, `VREG_IN`, `+33V5_F` | 0.5 / 0.25 / 0.8 (0.4) | 1.0 / 0.3 / 1.4 (0.8) |
| TankDrive | `R_DRVO`, `TKDRV`, `TANK_IN` | 0.5 / 0.2 / 0.8 (0.4) | the same |
| HiZ | JFET gates, tone network, tank return, inputs of the op-amps | 0.3 / 0.25 / 0.8 (0.4) | 0.3 / 0.3 / 0.8 (0.4) |
| Default | all others | 0.5 / 0.2 / 0.8 (0.4) | the same |

The list of nets is `NET_CLASSES` in `gen/gen_kicad.py`. The width is what the autorouter starts with; where there is
no room a trace may be thinner, but in HighCurrent and Power never under 0.5 mm. Six rules in
`cambridge_reverb.kicad_dru` go further than KiCad's classes can:

| Rule | SMD board | THT board |
|---|---|---|
| HighCurrent to every signal trace | 0.4 mm | 0.6 mm |
| TankDrive to the way back from the tank | 0.6 mm | 0.8 mm |
| ground on `F.Cu` to HiZ | 1.0 mm | 1.0 mm |
| lettering to a pad | 0.15 mm | 0.15 mm |
| HighCurrent, Power: smallest width (two rules) | 0.5 mm | 0.5 mm |

## Grounds

There are four ground nets. They are joined in one chain and nowhere else:

```
PGND ---- R_spk_rtn ---- SPK_N ---- R_gnd ---- GND ---- R_tg, 10 ohm ---- TANK_G
power     you solder     loud-      0 ohm      signal                     shield of the
ground    this link      speaker -             ground                     tank's input cable
```

What is on each net, and how the chassis is connected: `../docs/03-wiring-harness.md`, "Star grounding" and the wiring
rules after it. In copper it looks like this:

- The planes and the ground on `F.Cu` are `GND`, signal ground. `PGND` and `SPK_N` are ordinary traces.
- The charging pulses of `C_main` have a trace of their own, from `CT` straight to the minus pad of `C_main`. Nothing
  else is connected along it (errata #43).
- `R_gnd` is a 0 ohm part that JLCPCB fits. On the THT board it is a wire link: a cut-off resistor lead will do.
  `R_spk_rtn` is a link of 1 mm wire in an insulating sleeve on both boards: it crosses other copper (errata #65).
- **Do not add another link between these nets**, on the board or in the wiring. Hum and feedback would come back.

## Names on the board

Every part has its name printed beside it, and each name stands nearer to its own part than to any other. The wiring
pads say what goes to them (`T`, `S`, `CCW`, `W`, `CW`, `AC`, `CT`): the list is in `../docs/03-wiring-harness.md`,
"Pads". Test points carry a short name of the net instead of `TP_...`.

## Which parts are SMD

On the SMD board JLCPCB fits all chip resistors and capacitors, the diodes and the transistors. You solder the rest
(list in `../production/smd/README.md`). A few small parts stay through-hole for a reason:

| Part | Why |
|---|---|
| `R_s1`, `R_s2`, `R_rec2` | they are exchanged if a JFET is outside the usual range; normally they stay 2.2 k (errata #52) |
| `C_treble` | to taste |
| `R_zobel`, `C_zobel` | a fusible resistor and a film capacitor |
| electrolytics | a standing can needs less room than an SMD one |
| op-amps | in sockets |

## Build options

Build the board as listed first, and test it.

**Voicing, `C_s1` and `C_s2`** (10 uF / 25 V, normally not fitted). They short the source resistors of the preamp for
the signal: more gain, sooner distorted. All values are simulated:

| Fitted | Gain of the preamp | Distortion at 0.1 / 0.2 / 0.3 V peak | Full output from about | Character |
|---|---:|---:|---:|---|
| neither | [20.7 dB](../spice/results/tran_preamp_headroom.txt "build=as_built in=0.1 V ... gain=") | 0.5 / 1.1 / 1.8 % | 69 mV peak | clean |
| `C_s1` | [32.6 dB](../spice/results/tran_preamp_headroom.txt "build=cs1_only in=0.02 V ... gain=") | 1 / 14 / 22 % | 17 mV | breaks up with humbuckers or hard picking |
| both | [44.4 dB](../spice/results/tran_preamp_headroom.txt "build=both_caps in=0.02 V ... gain=") | 35 / 43 / 51 % | 5 mV | overdriven at any level: 8 % already at 20 mV |

The DC voltages stay the same. With both fitted, a loud note drives the inputs of `IC3` down to 3.2 V. TI promises
that the TL074 works from 4 V up; a typical one does from 3 V. If loud notes crackle, try another TL074.

**Bright capacitor, `C_treble`**: 470 pF as listed, 100 pF to 1 nF to taste, or none.

**The MRB, tone and strength**:

| Change | Boost | Peak at |
|---|---|---|
| none | [13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") | [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") |
| `C_mrb_450`: fit 56 nF | [13.7 dB](../spice/results/ac_mrb.txt "position_450 ... pressed - open: best=") | [454 Hz](../spice/results/ac_mrb.txt "position_450 ... pressed - open: ... dB at") |
| `C_mrb_600c`: take it out (THT board: `C_mrb_600` 47 nF, 735 Hz) | [13 dB](../spice/results/ac_mrb.txt "position_750 ... pressed - open: best=") | [755 Hz](../spice/results/ac_mrb.txt "position_750 ... pressed - open: ... dB at") |
| `R_mrb_f` 3.3 k | [11 dB](../spice/results/ac_mrb.txt "option_rf_3.3k ... pressed - open: best=") | 617 Hz |
| `R_mrb_f` 2.2 k | [8.6 dB](../spice/results/ac_mrb.txt "option_rf_2.2k ... pressed - open: best=") | 617 Hz |

`JP_BR` is not an option of taste. It belongs to a transformer **without** centre tap, and with a centre tap it shorts
the winding: `../docs/03-wiring-harness.md`, "Transformer and `JP_BR`".

## Test points

Each is a 2.0 mm pad with a 1.0 mm hole: solder in a header pin or a loop of bare wire. They stand in rows beside
their block, and every block has its own `GND`.

This table is for looking things up. In which order to measure, and what to do about a wrong value:
`../production/BRING-UP.md`. All values are simulated (`../spice/results/full_amp.txt`).

- **DC** is measured without a signal, at least ten seconds after switching on, black lead on `GND`, with the
  loudspeaker or the load resistor connected. The value is for 120 V mains, in brackets for 108 and 132 V.
- **Signal** is the peak value with 1 kHz, 10 mV peak (7 mV on a meter) at input 1: VOLUME full, BASS and TREBLE half
  way, REVERB 0, MID CUT open, MRB off, tremolo switched off at the pedal (link `TRM` to `G` at `FS1`). With DEPTH at
  0 instead, everything from `TREM` on is 1.3 dB less. A multimeter on AC shows 0.7 times the peak value. Within 20 %
  is good; J113 transistors (THT board) give up to 1.4 times as much.

| Print | What it is | DC | Remark | Signal, peak |
|---|---|---|---|---|
| `VRAW` | rectifier, in front of `F1` | 33.2 V (29.7 / 36.7) | the same as `+33V5` within 0.1 V | |
| `+33V5` | supply of the LM1875 | [33.2 V](../spice/results/full_amp.txt "dc.120V.+33V5 =") (29.7 / 36.7) | 29.9 V at full power | |
| `VREG` | input of `U1` | [30.7 V](../spice/results/full_amp.txt "dc.120V.VREG_IN =") (27.2 / 34.2) | 2 to 3 V below `+33V5` | |
| `+17V` | supply of all small stages | [17.0 V](../spice/results/full_amp.txt "dc.120V.+17V =") | right from 16.4 to 17.7 V | |
| `VB_3`, `VB_R` | half of +17 V, for `IC3`; for `IC1` and `PA_IN` | 8.5 V | right from 8.2 to 8.9 V | |
| `VB_T` | the same for the tremolo | 8.5 V | the oscillator moves it by up to 1.0 V: normal | |
| `Q1D` | drain of `Q1`, first stage | [12.0 V](../spice/results/full_amp.txt "dc.120V.Q1D =") | right from 8.5 to 14 V | 34 mV |
| `Q2D` | drain of `Q2`, second stage | 12.0 V | right from 8.5 to 14 V | 108 mV |
| `PRE` | output of the preamp | 8.5 V | a 10 M meter shows 8.3 V | 108 mV |
| `TMK` | output of the tone stage | 8.5 V | a quarter of the signal at `PRE` is right | 27 mV |
| `TONE` | wiper of VOLUME | 0 V | | 107 mV |
| `TK_IN` | into the reverb tank | 0 V | | 1.0 V |
| `TK_OUT` | back from the tank | 0 V | the signal is a guess: it depends on the tank | about 2 mV |
| `QRD` | drain of `Q_rec`, reverb return | 12.0 V | right from 8.5 to 14 V; signal from the same guess | about 27 mV |
| `BLEND` | dry signal and reverb together | 8.5 V | | 193 mV |
| `LFO` | tremolo oscillator | moves between about 5.6 and 11.4 V | with SPEED at its slowest once in 1.7 s | |
| `TREM` | behind the tremolo | 8.5 V | | 176 mV |
| `MRB` | control line of the MRB | 17 V | with the pedal's button pressed [0.8 V](../spice/results/full_amp.txt "mrb.pressed.MRB_CTL =") | |
| `PA_IN` | input of the power amplifier | 8.5 V | | 88 mV |
| `PA_B` | pin 1 of the LM1875 | [15.7 V](../spice/results/full_amp.txt "dc.120V.PA_BIAS =") (14.0 / 17.5) | half of `VREG_IN` | 78 mV |
| `PA_OUT` | output, pin 4 | [17.2 V](../spice/results/full_amp.txt "dc.120V.PA_OUT =") (15.3 / 19.1) | a little above half of `+33V5` | 1.80 V |
| `SPK` | loudspeaker, behind `C_out` | 0 V | below 0.05 V | [1794 mV](../spice/results/full_amp.txt "sig.SPK_P =") |
| `PGND` | power ground (SMD board) | 0 V | −32 V means that `R_spk_rtn` is missing | |

**Points that need something connected**

- `SPK`: without a load `C_out` charges through `R_spk_bl` only. The meter then shows
  [5 V](../spice/results/full_amp.txt "switch.no_loudspeaker.SPK_after_1s =") after one second and 0.7 V after ten.
  That is no fault.
- `TK_IN`, `TK_OUT`: only with the tank connected. Without it they float.

**What your instrument changes**

- `PRE` and `PA_B` sit behind large resistors. A 10 M multimeter hardly matters. An oscilloscope probe set to 1:1
  (1 M) shows about 7.1 V at `PRE` and 2.5 V too little at `PA_B`. Both are right; use 10:1.
- Put the probe's ground clip on a `GND` point only. On `PGND` or `LS1` − it is a second link between the grounds.

## What the checks measured

The check program (`gen/verify.py`, "the gate") measures the finished copper each time. The numbers change with every
new layout, so they stand in the reports (`-smd` and `-tht`):

| Question | Report | What to expect |
|---|---|---|
| How much hum do supply and ground currents put on the loudspeaker? | `reports/ground-smd.md` | without a signal less than 0.1 mV with a typical LM1875, about 3 mV with one that only just meets its data sheet |
| Are there closed loops? Does anything share the trace of the charging pulses? How near are the bypass capacitors? What does a wiring mistake cost? | `reports/loops-smd.md` | no loop, nothing shared |
| Do the tracks meet the middle of their pads? What does a supply trace lose? | `reports/offsets-smd.md` | a few millivolts on +17 V |
| Are the planes whole? What does stray capacitance take from the treble? | `reports/rf-smd.md` | no point further than about 15 mm from a ground via |
| Does one trace disturb another? | `reports/crosstalk-smd.md` | the worst pairs, each with its limit |

All of this is calculated from the board file. Nothing was measured on a real board.
