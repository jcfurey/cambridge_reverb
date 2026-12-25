# Changelog

All notable design work on this project. Parts correspond to the structured
deliverables produced during the design phase.

### A larger heatsink (2026-12-24)
**Boards and circuit have not changed.** Limiting the output would hardly cool the LM1875: it is hottest at about half power, not at full power. A
larger heatsink does.

- **`HS_LM1875`** is now 185 × 76 mm and 33 mm deep, cut to length, about 1.7 K/W with its fins painted black. The 641K had 2.4 to 2.7. The worst
  steady tone into the original loudspeaker heats the chip to [111 °C](spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=13.4 W ... C=96 /") instead of [122 °C](spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=13.4 W ... C=106.7 /") in air of 40 °C. At 132 V mains, in air of
  55 °C, it is [141 °C](spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=16.2 W ... C=110.9 / 125.9 /") instead of [154 °C](spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=16.2 W ... C=123.8 / 138.8 /"): below the limit of 150 °C now.
- **It needs more room:** 34 mm behind the board instead of 26, 185 mm of width instead of 105, and 10 mm of air below the fins. For a tight chassis
  [docs/05](docs/05-thermal-placement.md#the-heatsink-of-the-lm1875) names shorter pieces and the 641K, for builders outside the USA another type.
- **New on the parts list:** a longer screw for the LM1875 (`SCR_LM1875`). The brackets (`HS_FIX`) now have a size.
- **Corrected:** a heatsink is judged after half an hour of loud playing. After ten minutes, as the documents had it, a large one is only half warm.
- `tran_thermal_lm1875` calculates with the new heatsink too, and with 6 W, loud music into 4 Ω.

### Pots, loudspeaker and pedal plug after the factory's schematic (2026-12-24)
**Errata #68. The boards have not changed, the parts list and the documents have.** The [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf)
gives what these documents had only assumed.

- **Pots:** every control keeps its name, place and function. The values of the old pots belong to the old circuit, so BASS, TREBLE,
  REVERB and DEPTH are bought new now, like SPEED before; VOLUME (new on the list as well) may stay. `POT_REV` is "100k log" in the schematic, not "reuse".
- **The original loudspeaker has 4 Ω.** That gives [13.3 W](spice/results/full_amp.txt "power4.120V.sustained =") instead of
  [9.0 W](spice/results/full_amp.txt "power.120V.sustained =") into 8 Ω, and 13.4 W of heat instead of 8.3: heatsink 2.5 K/W or better, with mica and grease
  (the parts list had a kit with a silicone pad).
- **The socket AUXILIARY SPEAKER stays unwired:** two loudspeakers of 4 Ω in parallel are too little for the LM1875.
- **Third input jack:** it stays the guitar input it was, wired to the other two jacks. The pad `J_IN3` on the board is still a tap, not an input.
- **Pedal:** pin 1 of the original plug is tremolo, 3 reverb, 4 MRB, 6 the common. The sheet's "pins 4 to 6" were the pads on the board.
- New cases in `spice/`: the original's pots in `sweep_tonestack`, `ac_reverb_recovery` and `tran_tremolo_depth`; 4 Ω in `ac_power_amp_lm1875` and
  `tran_thermal_lm1875`.
- `verify.py`: 272 rows for the SMD board, 265 for the THT board (`gate_selftest.py`: 202 and 190 faults).

### The MRB button boosts again, as in the original (2026-12-24)
**Errata #67. Circuit and both boards have changed.** The pedal's MRB button makes the middle
[13.4 dB](spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") louder, around [617 Hz](spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at"), and nothing quieter. Until now it was
a filter that took a chord down by 12.6 dB. The original's button did [14.4 dB](spice/results/ac_mrb_original.txt "controls_half ... best=") at 597 Hz,
simulated from the factory's schematic of the V1031. Simulated, not measured.

- **How:** `L1` and `C_mrb_600` stand in the feedback of the output buffer IC2-B; a J113 (`Q_mrb`) shorts them out while the
  button is not pressed. The pedal's MRB line carries DC only.
- **New parts:** `Q_mrb`, `D_mrb` (1N4148), `R_mrb_f` 4.7 k, `R_mrb_s` 1 k, `R_mrb_g` 1 M, `R_mrb_pu` 220 k, `R_mrb_fs` 10 k,
  `C_mrb_f` 100 pF, `C_mrb_ctl` 100 nF. **Gone:** `C_mrb_in`, `R_mrb_ser`, `C_mrb_out`, `R_mrb_b`, `R_fs_mrb`, `C_mrb_750`.
- The option `C_mrb_450` is 56 nF now, beside the others: 454 Hz.
- **The mute has a transistor instead of a zener diode** (errata #66): `Q_unmute` (2N3904, the type of `Q_trem`) and `R_unmute` 10 k are new, `D_mute` is
  gone, `R_bias1` and `R_bias2` 100 k → 180 k. With parts at the ends of their data sheets the first version could let one bang of 28 V through at
  switching on, and it took power away from an overdriven amplifier: 8 W instead of 13.5 W into 4 Ω at 108 V mains. Now neither happens. The amplifier
  plays about 1.8 s after switching on and gives 9.0 W instead of 9.4 into 8 Ω. `PA_OUT` rests at 17.2 V, `PA_B` at 15.7 V.
- On the SMD board `D_det` is turned by half a turn, and the tracks from the transformer to the rectifier are laid by rule, not by the autorouter.
- The test point `MRB` shows the control line: 17 V, 0.8 V with the button pressed.
- Everything behind the tremolo gets 0.7 dB more signal with the pedal open.
- Both boards placed and routed again, same outlines, marked REV F 2026-12.
- `spice/ac_mrb_original.cir` simulates the button of the original; `spice/full_amp.py` has a new run, `mrb`: boost, hiss and
  click on both boards. The input range of the op-amps and the power cuts are calculated with the button pressed as well.
- `verify.py`: 270 rows for the SMD board, 263 for the THT board (`gate_selftest.py`: 202 and 190 faults).

### No more bang after a short power cut: the board mutes itself (2026-12-24)
**Errata #66 (high). Circuit and both boards have changed.** Until now, mains gone for 2 to 12 seconds
and back again gave up to 25 V at the loudspeaker. Now it is 0.7 V, and 4 V in the worst case calculated
(when the mains goes). No waiting before switching on again, no relay module. Simulated, not measured.

- **New parts:** the mute `Q_mute` (J113; SMD: MMBFJ113), `R_mute` 2.2 MΩ, `D_mute` 6.8 V; the mains
  detector `D_det`, `D_ref` (1N4007), `R_det1` 1 k, `R_det2` 10 k, `C_det` 10 µF; the foot of the
  feedback `R_foot` 1 k, `C_foot` 10 µF.
- **New values:** `R_bias1`, `R_bias2` 22 k → 100 k, now fed from `VREG_IN`; `R_bias3` 22 k → 100 k;
  `C_bref` 100 → 10 µF; `C_in_pa` 1 µF → 100 nF; `R_lp` 1 k → 10 k; `C_lp` 22 → 2.2 nF.
- **What else it does:** hum at idle 0.05 → 0.013 mV; low corner 14 → 19 Hz; output 9.4 W sustained
  instead of 9.7, 11 W in the first moment as before. `PA_OUT` rests at 16.2 V and `PA_B` at 15.4 V: they are no longer equal.
- One more type with a loading fee at JLCPCB: about 3 dollars per order.
- Both boards placed and routed again, same outlines, marked REV E 2026-12.
- `spice/full_amp.py` calculates 21 power cuts from 0.05 to 30 s, eight of them with a loud note until
  the mains goes, and 15 variants of parts and mains. The bang must come back when one of the three
  measures is taken out. New: output into 4 ohm, and two more faults.
- `verify.py`: 253 rows for the SMD board, 246 for the THT board. Each has been red at least once for a
  fault planted on purpose (`gate_selftest.py`: 196 and 184 faults).

If you have ordered from the files of 23 December (commit 1e86970): those boards work, but they need half
a minute of rest after switching off.

### Everything checked again: circuit, boards, checks, simulations, parts, documents (2026-12-23)
Every part, connection, number and script was gone through again, with twenty-two new errata,
**#44 to #65**. Nothing has been built or measured yet: all figures are calculated or
simulated. **Circuit and boards have changed. Do not order from files of November 2026.**

**Circuit** (both boards, unless a line says otherwise)
- **Errata #46 (high) — op-amp inputs stay in range:** half the signal goes into IC3-A, the
  tank driver and IC2-B, and the gain sits behind them. New `R_ina` 100 k, `R_drvser` 220 k,
  `R_rf3` 100 k; `R_inb` 1 M → 100 k, `R_mk1` 10 k → 30 k, `R_drv2` 10 k → 4.7 k, `R_mixfb`
  100 k → 180 k; `C_drvin` gone.
- **Errata #50 (high) — bang at switch-on:** 28 V before, now 2.9 V. `R_fb` 22 k → 220 k, `R_gain`
  1 k → 10 k, `C_gain` 22 → 2.2 µF, the six mid-rail resistors 100 k → 4.7 k, new `R_spk_bl`
  1 k. After a power cut of a few seconds up to 25 V remain (cured a day later, see above).
- **Errata #51 (high) — supply faults:** new resettable fuse `F2`, `R_zobel` fusible,
  `C_zobel` film, no tantalum (`C_reg_out1` is 22 µF of aluminium), `R_bleed` right across the
  reservoir; new `R_mixp` 1 k at pin 5 of IC1.
- **Errata #47 — reverb:** the tank is driven with a current: `R_drv3` 10 Ω → 1 k, `R_wetmix`
  100 k → 30 k.
- **Errata #48 — tremolo:** new `C_dpt` 100 µF, so that DEPTH at zero is off; `R_lfo_fb2`
  4.7 k → 3.9 k, so that the oscillator starts with every set of parts.
- **Errata #49 — decoupling:** new `C_byp4`, `C_byp5` 100 nF at IC1 and IC2; `C_byp2` 10 → 47 µF.
- **Errata #55 — radio and static:** new `C_rf3` 100 pF; on the SMD board the diodes `D_in`
  and `D_fst`.
- **Errata #57 —** `R_g1` 1 M → 2.2 M, `R_jb` 10 M → 2.2 M.

**Boards**
- Both placed and routed again, same outlines, marked REV D 2026-12.
- **Errata #44 (high) — LM1875:** its leads stand in two rows, and now its holes do too. The
  chip stands at the edge of the board, tab outwards (#54).
- **Errata #65 (high) — fuse holder:** its two clips were 2.3 mm too close together, the fuse
  did not fit in: now the holes for Keystone's clip 3517. No foreign copper under their bare
  metal, which is live. The wire link `R_spk_rtn` gets an insulating sleeve.
- **Errata #49, #61, #64 — layout:** 100 nF right at the LM1875's pins; guitar input and volume
  wiper apart (THT board); inner tracks 2 mm from the edge; no closed ground ring.
- **Errata #57 — holes:** LM317 1.3 mm, JFET places 1.0 mm (THT board).
- **Errata #56 — vactrol:** its ends 17.78 mm apart; `K` and `+` printed beside the LED's pads.
- **Errata #63:** the THT board carries `R_jb`, `R_midb`, `R_mrb_b` and `R_tg` too, nothing is
  soldered to a jack or a switch; every name stands beside its own part.
- **Errata #58:** no track that carries power is narrower than 0.5 mm, and a rule holds it.
- **Errata #61 — schematics:** drawn again without texts on top of each other, pins with their
  real types, parts linked to the board.

**Checks**
- **Errata #58 (high) —** the old gate let 358 of 897 (SMD) and 351 of 865 (THT) planted slips
  through; now none. `verify.py` compares every terminal with a table typed from the data
  sheets (`kicad/gen/golden/by_hand.txt`) and the design with an accepted reference, and
  checks package drawings and ratings: 243 rows for the SMD board, 236 for the THT board; it
  had 90 and 79.
- **Errata #58, second part —** 71 more faults were planted and 16 still got through; all of them
  are caught now. The gate reads the copper from the Gerber files themselves and compares it
  with the schematic, the numbers of the parts JLCPCB fits with its catalogue, the order
  options in the README with the board, and the sheets, net classes and rules with what
  `gen_kicad.py` writes today. The shops' numbers of the parts you buy yourself belong
  to the accepted reference; whether they were right when accepted, no script can know.
- The copper audits follow the tracks themselves and calculate with the circuit of the board;
  the crosstalk audit takes all pairs of nets.
- New: `gate_selftest.py` (faults planted in the design), `selftest.py` (the build tools),
  `order_checks.py` (order packages and parts lists).
- **Errata #61 —** `build.sh` works in a copy; the Gerber file is called `…-NOT-VERIFIED.zip`
  until the gate has passed. It is called so too when `fab_jlcpcb.py` is run by hand. An unused
  file in a footprint library no longer changes how the board is routed.

**Simulations**
- **Errata #59 —** new `spice/full_amp.py`: the whole amplifier from the exported schematic,
  with its supply, switching on, power cuts and faults.
- 14 signal decks rewritten for the present circuit, `ac_reverb_recovery.cir` new. New models
  of the LM1875, LM317, TL07x, the tremolo's parts and the coils, made from the data sheets.
  The gate compares the values and the wiring of the decks with the schematic and has a limit
  for every deck.
- Output 9.7 W at 120 V mains, not 12: the supply sags. Hiss 0.52 mV, 84.5 dB below that. Hum at
  idle 0.05 mV with a typical LM1875.
- A number in a document that links to a results file is compared with it by the gate.

**Parts and order**
- **Errata #57 (high) —** parts that did not fit, did not exist or were something else are
  replaced: fuse clips, `C_main`, `C_filt1`, `C_filt2`, LEDs, sockets, LM317, speed pot.
  KBP410G is the only bridge that fits, and J113 the only other JFET.
- `hand_parts.py` holds number, maker and size of every part bought by hand; lists and order
  READMEs are made from it.
- The THT board has an order package, `production/tht/`. SMD board: 32 lines, 113 parts placed.
- Removed from the footprint library: `Wiring_Edge_Array_35`, which no board ever used.
- The order-number text is gone, JLCPCB no longer offers it.

**Documents**
- **Errata #45 (critical) —** the advice to lift the mains earth through a capacitor is gone.
  Part 3 begins with the mains side, and its ohmmeter tests also find line and neutral exchanged.
- **Errata #53 (high) —** the wiring of the old line-reverse switch has to come out before the
  MID CUT toggle goes in.
- **Errata #52 (high) —** no trimming of the drains: all three source resistors stay 2.2 k.
- **Errata #62 —** new `production/BRING-UP.md`: the first power-up in one place, with the
  values to expect.
- **Errata #54, #56, #60, #63 —** tabs and heatsink, the marks on the vactrol, the Class-A
  sheet ("exploration only"), and promises the boards do not keep.
- Statements in older entries below that were wrong carry a note in brackets. Their figures are
  those of their day.

### Ground loops and offsets (2026-11-12)
- **Errata #37 (high) — output buffer on the tremolo's bias rail.** New
  `spice/tran_tremolo_thump.cir` (the real DC levels, no audio): the LFO pulled
  0.7–1 V pp on `VBIAS_T` and the buffer followed — **0.37 V pp of LFO at the speaker at
  any depth, 2.5 V pp when the footswitch was pressed.** `R_obuf_b` now returns to
  `VBIAS_R`: 8 mV / 5 mV.
- **Errata #38 (high) — vactrol node floating on an electrolytic.** `C_dc_blk`'s leakage
  charged `TREM_S` while the LED was dark; re-engaging the tremolo thumped **8–19 V pp**.
  Now a 2.2 µF ceramic with a 220 k bleeder `R_tb`: 38 mV pp worst case.
- **Errata #39 — three nodes with no DC path** (`MIDSW`, `GUITAR_IN`, `MRB_OUT`), found by
  the new DC-path scan in `kicad/gen/offset_audit.py`: bleeders `R_midb`, `R_jb`,
  `R_mrb_b` on the SMD board; on the (full) THT board two resistors on the parts.
- **Errata #40 (high) — ground loops through the hardware.** New
  `kicad/gen/loop_audit.py`: no closed loop in any routed net; ground copper ran to
  0.55 mm from every mounting hole on both faces — now a 3.8 mm copper-free land; the
  LM1875's tab is power ground since #32 and the silkscreen says so. Wiring mistakes
  simulated with the ground solver (bare tab, metal speaker jack, centre tap on the
  chassis): hum up to a thousand times higher and speaker current in the input ground.
- **Errata #41 — loops that close off the board**, priced for a reference stray field.
  The reverb tank's two shields are the largest; SMD board: `R_tg` 10 Ω in the input
  shield's return opens the loop (7 µV (7 hot) against 903 µV (902 hot)). Part 3
  has eight wiring rules.
- **Errata #42 — geometric offsets.** New `kicad/gen/tidy_tracks.py`: every track end now
  lands on the centre of its pad or via (15 / 25 pad ends were off-centre by up to
  0.93 / 1.28 mm), unused via escapes are removed, closed rings opened, sub-0.2 mm necks in the
  ground plane closed. `min_connection` 0.2 mm is a board constraint.
  Placement-file centroids checked: 0.000 mm.
- **Errata #43 — power ground a star by construction.** Inside `PGND` the autorouter
  decided the tree: on three boards out of four the star link or the LM1875's ground pin
  hung on the trace that carries the charging pulses (36–51 mΩ shared). Harmless
  as built (hum 13 µV either way); it turns a shorted heatsink insulator from 84 µV
  of hum into 22.6 mV. `stitch.split_ct` / `join_ct`: the rectifier's ground pads are a
  net of their own while the routers work, with a locked run from the centre tap to the
  reservoir pad. Now 0 mΩ (SMD) / 0 mΩ (THT) shared, checked by `verify.py`.
- **`finish_routes.py`: two faults fixed** — copper clearance to a pad that is not flashed
  on the inner layer (it kept only the hole clearance), and vias beside through-hole pads.
  **`stitch.fanout_taps`:** small parts that tap a high-current net get a via escape
  before routing (the autorouter kept boxing the bias divider's `+33V5` pad in).
- **`verify.py`:** new "ground loops" and "offsets" groups — **90 / 90** (SMD),
  **79 / 79** (THT). `ground_audit.Net` takes other nets and hypothetical off-board
  links, and draws thin tracks so that they always conduct; `rf_audit` no longer counts
  the mounting-hole lands as plane slots, and takes a fence via up to 4.5 mm from the edge
  (3.5 before: the vias beside the input jacks' pads sit at 3.5 and 4.1 mm).
- JLCPCB BOM: 28 lines (21 basic, 4 preferred, 3 extended), 105 placed parts; one
  hand-soldered electrolytic fewer.

### Optimisation pass: hum, stability, cost, build quality (2026-11-12)
- **Errata #35 (high) — LM1875 stability.** `C_fb_hf` (1 nF across `R_fb`) took the
  amplifier's noise gain to 1 above ~160 kHz; the LM1875 is compensated for gains ≥ 10.
  New `spice/ac_pa_stability.cir` (three-pole model, `models/opamp3p.sub`): phase margin
  **−9° / −1°** as drawn, **+68° / +76°** with resistive feedback. The 7.7 kHz roll-off
  is now `R_lp` 1 k / `C_lp` 22 nF at the + input. Same fix in the class-A variant,
  which also still had the pre-#25 diode pin order.
- **Errata #32 (high) — star ground.** New `kicad/gen/ground_audit.py` solves the routed
  ground copper as a resistor network and prices the return currents in hum at the
  speaker: the old single-net boards came out at **4.4 mV (SMD) / 7.4 mV (THT)**
  of charging-pulse buzz at idle, and −31 dB of loop gain through the ground on
  the THT board with the hot preamp option. Now three nets — `PGND` (transformer centre
  tap, reservoir, LM1875 pin 3 with its decoupling and Zobel), `SPK_N`, `GND` (planes) —
  joined by `R_spk_rtn` and the new star link **`R_gnd`** at the speaker's return
  terminal: **13 µV / 31 µV**, no speaker current in the planes.
- **LM1875 and LM317 support parts at their ICs** (`gen_pcb.CLOSE`): decoupling and Zobel
  20–15 mm from the LM1875 instead of 46–66 mm; pin 3 escape stub on the
  inner layer. SMD board: `R_pre` / `C_pre` at the preamp, the reverb op-amp's feedback
  network beside it (`NEAR_BY_PROFILE`; it was 40 mm away behind four electrolytics).
- **Errata #33 — fuse.** `F1` T1A → **T1.6A**: it carries the charging pulses, 1.1 A rms
  at full sine power, 1.5 A rms clipped.
- **Errata #34 — LM317.** `R_reg2` back to 3.0 k (17.0 V typical with the adjust current;
  16.4–17.7 V over the reference tolerance); errata #10's E96 3.09 k withdrawn.
- **Errata #36 — cost.** JLCPCB keeps C0G 33 pF / 100 pF / 2.2 nF and a 100 V X7R 100 nF
  as *basic* parts in 0805; values consolidated onto them and onto the two remaining
  C0G lines: **14 extended part types → 3**, 31 lines → 26, 99 placed parts. Assembly
  fees for five boards **$54 → $21** (about $45 with parts). `jlc_cost.py` now uses
  JLCPCB's price table of 2026-10-22 and prices the parts. `C_treble` (bright cap) is
  hand-fitted. All 26 parts re-checked live for class and stock.
- **Stitching:** `stitch.py` fills the gaps its grid leaves — no free spot further than
  6 mm from a ground via (337 / 370 ground vias; worst point 13.3 / 13.2 mm).
- **`verify.py`:** new "grounding" group and the stability / roll-off limits —
  **75 / 75** (SMD), **66 / 66** (THT). Board ID REV C.
- **`gen_pcb.py` fills its zones in a fresh process** (`route_board.refill_file()`): the
  from-scratch rebuild showed the in-process fill logging thousands of coordinate-overflow
  assertions and dying on a breakpoint trap about every second run (KiCad 8.0.9) — the
  same file filled in a new interpreter is clean every time. The committed boards were
  not affected (their fills come from `stitch.py`, already a process of its own).
- **`build.sh` retries the route** with the next via cost until the board is complete
  (a from-scratch run ended one link short: the autorouter had boxed a pad in), and
  its exit code is now really `verify.py`'s (`pipefail`). `verify.py --no-spice` no
  longer overwrites the committed report.
- THT board: keeps one 68 nF film cap and one 3 k resistor, 2.5 mm channels between
  columns (it had 2.8 mm of width to spare before the three parts this pass adds).

### Ground system to RF practice; JLCPCB limits re-read (2026-11-11)
- **Errata #31.** Asked whether the traces sit too close to the pours: measured, they do
  not (0.5 mm everywhere; largest stray capacitance 26 pF, lowest corner 100 kHz) — but
  the measurement (`kicad/gen/rf_audit.py`, new) found a ground plane slotted along
  every row of pins (31 openings over 5 mm, the longest 17.8 mm), an inner signal layer
  whose nearest copper was the chopped-up bottom pour, 48 ground vias on the whole
  board, and scripted zone fills that ignored the project's rules.
- **Stack** is now `F.Cu` signal + pour / `In1` ground / `In2` signal / **`B.Cu` ground**:
  nothing routed on a plane, each signal layer 0.21 mm from its own plane. Both boards
  still route completely on two signal layers.
- **Plane openings follow the holes** (0.2 mm plane clearance, 0.35 mm to a hole, unused
  inner-layer pad copper removed): In1 openings over 5 mm 31 → 3, B.Cu coverage 80 → 92 %.
- **Top pour** 0.5 mm from every trace, 1.0 mm from HiZ nets (new `.kicad_dru` rule), no
  sliver under 0.4 mm. **Edge:** copper 0.5 mm back on every layer, ground via fence
  every 5 mm (was 15). **Stitching** (`kicad/gen/stitch.py`, new): a via beside every
  SMD ground pad before routing, ground vias on a 7.5 mm grid after — 326 ground vias
  (was 48), no point further than 14 mm from one (was 33).
- **Fills use the rule engine** (`route_board.refill()`); **through vias only** — the
  two-layer DSN made the autorouter return 75 blind vias, caught by the drill-count
  check; now converted on import and refused by `fab_jlcpcb.py` and `verify.py`.
- **`C_mixfb` 33 pF** across the reverb summer's feedback resistor: 10 pF on the summing
  node gave 5.3 dB of peaking at 620 kHz (`spice/ac_summer_stability.cir`, new); with
  it none, −0.1 dB at 7 kHz. One more C0G line (`C85570`): 31 lines, 14 extended.
- **JLCPCB's capability page re-read** and applied: hole-to-copper 0.35 mm, annular ring
  0.20 mm, silkscreen text 0.15 mm off pads; stack-up dimensions confirmed from their
  impedance page. Part 4 carries the table.
- **`finish_routes.py`:** shortest links first, rip-up-and-reorder when a link finds no
  path, unconnected inner-layer pads treated as holes, 0.3 mm last-resort width for
  signal nets.
- **`verify.py`:** new "RF rules" and "JLCPCB limits" groups — 64 / 64 (SMD), 55 / 55 (THT).
  Crosstalk audit now counts the tank driver's own output as an aggressor: worst pair
  −61 dB (SMD), −75 dB (THT).

### Order-ready: pinout and wiring audit, footswitch, full routing, JLCPCB package (2026-11-11)
- **Errata #25 (critical).** Diode and LED symbols were numbered 1 = A / 2 = K against
  footprints whose pad 1 is the cathode: built to the silkscreen, or placed by JLCPCB, the
  output clamps `D1` / `D2` were a forward-biased short across the 33.5 V rail. Symbols
  renumbered to the KiCad convention. The vactrol had the same fault (datasheet pin 1 =
  LED cathode) and a footprint that was four pads in a row for an **axial** part: symbol
  renumbered, footprint redrawn from the PerkinElmer drawing.
- **Errata #26 (critical).** Transformer centre tap and the bridge's "−" pin were both on
  GND — a short across each half-winding with a centre-tapped transformer. The "−" pin now
  ends on `BR_NEG`; link `JP_BR` (open by default, on the wiring edge beside `T1`) grounds
  it only for a single winding with no tap.
- **Errata #27.** The footswitch lines ended on pull-downs and switched nothing, and the
  MRB tank went straight to ground — a 577 Hz band-pass permanently in the signal path.
  Now: `FS_MRB` is the tank's ground return (pedal closed = MRB on, open = flat within
  1.3 dB), `FS_REV` grounds the reverb-recovery output, `FS_TREM` grounds the LED
  driver's base through new `R_qb` 1 k. `R_fs_rev`, `R_fs_trem` removed; `R_fs_mrb` 1 M.
  `ac_mrb.cir` and `tran_tremolo_depth.cir` model both switch states.
- **Errata #28.** New `spice/tran_preamp_headroom.cir`: with both source-bypass caps the
  preamp has 45 dB ahead of the volume control — 8 % THD at 20 mV. `C_s1` / `C_s2` are now
  optional (do-not-place by default): 21 dB, clean to ~0.3 V peak.
- **Errata #29.** Volume, reverb, depth and speed pots had lugs 1 and 3 swapped
  (clockwise = less). One rule for all seven groups: pad 3 = clockwise end.
- **Errata #30 — what "ready for JLCPCB" needed.**
  - `kicad/gen/jlc_parts.py`: a looked-up LCSC part for each of the 30 assembly lines
    (stock, class, package from JLCPCB's library; `--check` re-reads them). C0G for the
    signal-path and frequency-setting capacitors, 100 V X7R on the rail. Real class
    count 15 basic / 2 preferred / 13 extended — the earlier "3 extended, ~$20" assumed
    1206 C0G parts were basic; fees are ≈ $50 per five boards (`jlc_cost.py` now reads
    the class from the BOM).
  - **Silkscreen** on both boards: every reference at JLCPCB's legend minimum in a label
    strip the placer reserves; wiring pads labelled by function; board name / revision;
    `JLCJLCJLCJLC` on the bottom silk.
  - `kicad/gen/finish_routes.py`: a grid maze router that closes the links Freerouting
    leaves open, with the `.kicad_dru` rules as written and necked-down widths for
    signal-level branches of power nets. **Both boards: 232 / 232 routed, 0 DRC errors,
    0 warnings** (were 216 / 226 with one error, and 218 / 226).
  - `kicad/gen/fab_jlcpcb.py` → `production/smd/`: Gerber + drill zip, BOM, CPL in
    JLCPCB's columns with the SOT-23 rotation offset, assembly drawing.
  - `kicad/gen/verify.py`: ERC, DRC, schematic-to-board parity, pin-function audit
    against the datasheets, electrical assertions, silkscreen, order package, SPICE and a
    schematic-to-netlist value cross-check — 49 / 49 (SMD), 40 / 40 (THT).
  - `kicad/gen/build.sh <profile>`: the whole chain in one command.
- **Placement.** Column widths are now read off a table of each column's height at every
  width (shelf packing is a step function; the iterative balance stalled). SMD board
  **170 × 105 mm** (was 170 × 100). THT board: part gap 1.5 mm, channels 3.0 mm, to take
  the larger vactrol footprint inside the original 190 × 115 outline. Third fiducial moved
  off the wiring edge. Footprints keep their library link (`Lib:Name`).
- Crosstalk after routing: SMD worst pair −90 dB (was −74), THT −64 dB (was −66).
- Docs: errata #25–#30, README, PCB-NOTES (status table, finishing router, silkscreen,
  build options), `production/` (order package README, checklist), Part 3, Part 4.

### Four-layer boards, no routes through footprints, rules by impedance (2026-09-08)
- **Errata #24.** Both boards move to a **4-layer** stack (JLC04161H-7628): F.Cu signal,
  **In1 solid GND plane**, In2 inner signal layer, B.Cu signal + GND pour, perimeter GND
  stitching vias every 15 mm (generated, locked). F.Cu / In2 traces sit 0.21 mm from the
  plane instead of 1.5 mm — ~10× less trace-to-trace coupling and a real RF/EMI return.
  (In2 was a +17 V plane first; two routing layers under the keepouts left 33–43 links
  open, so it routes signals and +17 V is a 1.0 mm trace — `IN2_PLANE` switches it back.)
- **No routes through footprints:** `gen_pcb.py` writes keepout rule areas (`kp_<ref>`,
  tracks + vias, F.Cu + B.Cu) between every part's pads — pin-to-pin strips and the body
  between rows — so nothing runs between the legs of a resistor, under an IC or through
  the toroid (147 / 139 areas; power-only parts exempt). Freerouting gets them as
  keepouts; KiCad DRC checks them. Part gaps widened to 1.6 / 0.5 mm: they are the
  routing channels now.
- **Net classes by impedance:** new `HiZ` (0.3 mm, gates / RF nodes / tone ladder and
  wipers / LFO timing / MRB tank / PA + input), `Default` = low-Z signal, `Power` (1.0 mm),
  `HighCurrent` (1.5 mm; 2.5 was a no-plane figure), `TankDrive`; `.kicad_dru` rules
  HighCurrent ≥ 0.6 mm from any signal, tank drive ≥ 0.8 mm from the return (SMD 0.4 /
  0.6), tracks and vias only; `route_board.py` hands the router the same per-class
  numbers and strips the plane layer from the DSN (Freerouting 1.9 ignores
  `active off` — 7 m of copper on the planes — and a `power`-typed layer made it treat
  every through-hole pad on the plane as connected: adjacent same-net pins stayed open).
- **RF stoppers** `R_rf1`/`C_rf1` (1 k + 100 pF) at Q1's gate and `R_rf2`/`C_rf2` at the
  recovery JFET's gate — the guitar and tank cables are the antennas.
- **SMD board 170 × 100 mm** (was Part 7's 155 × 90): on four layers with the keepouts
  every SMD ground / rail pad needs a via beside it, and at a 0.5 mm gap none fitted
  (30 of 52 open links); 1.0 mm gap, top GND pour kept for the SMD ground pads.
- **Boards regenerated and re-routed:** THT **218/226 routed, 0 DRC errors, 0 rule
  hits** (via cost 50; the same placement without keepouts gives 21 open, so they cost
  nothing now); SMD **216/226, 1 starved thermal** (via cost 40). Long runs live on In2
  under the GND plane, the outer layers carry escapes only. Crosstalk after routing:
  worst pair −66 dB (THT) / −74 dB (SMD), every entry below −65 dB. The Freerouting
  lessons (ignores `active off`; a `power` layer makes pads look connected; keepouts
  must skip same-net pin gaps; keepouts on both outer layers or 1.0 mm rail clearances
  leave a third of the links open) are in `kicad/PCB-NOTES.md`.

### Noise, hum, crosstalk and thermal models; JLCPCB rules and cost (2026-09-07)
- **New models (Part 6c, `spice/`):** `.noise` of the whole front end with the
  regulator's own noise; rail-ripple paths to the speaker; a vactrol-level tremolo
  depth model; an electro-thermal LM1875 ladder; and `kicad/gen/crosstalk_audit.py`,
  a geometric crosstalk screen of the routed boards. Three design defects fell out:
- 🔴 **Errata #21 — hum and hiss.** The LM1875's input bias divider had no bypass
  (+4 dB ripple → speaker: **0.4 Vrms of 100 Hz at idle**), and the LM317's 0.5 mV of
  noise reached the 0 dB-PSRR JFET stages (**23 dB above** their own floor, SNR 34 dB
  at 12 W). Fixed: `C_bref` 100 µF + `R_bias3` 22 k on the power amp; `C_adj` 10 µF
  on the LM317; `R_pre` 100 Ω + `C_pre` 220 µF `+17V_PRE` rail for Q1/Q2/Q_rec.
  Hum 408 mV → 0.3 mV, EIN 37 → 2.7 µV, SNR 34 → 57 dB.
- 🔴 **Errata #22 — the tremolo had 1.7 dB of depth.** The vactrol LED was returned to
  ground from a mid-rail LFO: 7 mA DC, a permanent −20 dB pad. Fixed: LED limiter
  (2 V LFO swing; `LED_rate` is one limiter LED and now blinks) + `Q_trem` 2N3904 /
  MMBT3904 emitter follower, AC-coupled from the depth pot → **15 dB depth**, 0.8 dB
  insertion loss. `D_lfo1/2`, `R_led`, `R_led_diag` removed.
- **Crosstalk → routing rules.** Reverb drive ran 11 mm beside the reverb return
  (−37 dB) and PA_OUT 0.25 mm from the recovery gate (SMD). `cambridge_reverb.kicad_dru`
  now enforces HighCurrent 0.6 mm / TankDrive 1.2 mm from signal copper (tracks and
  vias; 1.0 / 2.0 mm left 14–27 links unroutable), and `route_board.py` hands the
  router the same numbers as class clearances;
  keepout rule areas keep it 2 mm off the edge and away from the mounting holes.
- **Thermal.** Part 5's ≤ 2.5 K/W heatsink confirmed with numbers (Tj 97 °C at 40 °C
  ambient under a worst-case continuous sine; 4 K/W still fine; 8–10 K/W clip-ons reach
  shutdown); a 40 g sink saturates in ~5 min. LM317 0.4–0.5 W bare, bridge 1.2 W,
  25 VA transformer adequate for music. *(Corrected 2026-12-23: the AS-0524 is a 50 VA type;
  the deck had not applied its pulses, errata #54.)*
- ⚠️ **Errata #23 — JLCPCB.** Both `.kicad_pro` files now carry JLC's 2-layer limits as
  DRC constraints; the stock TO-92 (0.15 mm ring) and LM1875 (0.175 mm) footprints were
  under the 0.18 mm minimum → `TO-92_Inline_Wide` (also the adapter pitch) and 1.5 mm
  LM1875 pads. Assembly cost: all SMD caps 1206 (basic library), "(opt)" MRB caps DNP,
  gyrator on E24 values (2.2 nF / 180 k, same 1.86 H): 7 → 3 extended part types,
  ≈ $32 → $20 for five assembled boards (`kicad/gen/jlc_cost.py`); three fiducials.
- **Placer:** short parts now **stack** beside tall ones in a shelf (a DIP or can no
  longer wastes 20 mm under every resistor next to it) and the overflow repair moves
  width only where the donor still fits — both boards took the eight new parts with room
  to spare (THT tone column at 74 % height).
- **Boards regenerated and re-routed with the new rules:** THT **215/222 routed, 1
  starved thermal, 0 rule hits** (×7 / via 60); SMD **210/223, 4 starved thermals, 0
  rule hits** (×6 / via 80 with 0.4 / 0.8 mm class clearances — a plain routing gets 9
  open but breaks the rules 47 times). Fourteen settings per board; the open links are
  listed in `kicad/PCB-NOTES.md`. Lesson recorded there: DRC a candidate *in place* —
  a copy in another directory is checked without the net classes and the `.kicad_dru`.
  Post-routing crosstalk: THT worst pair −50 dB (was −37), SMD −42 dB
  (`kicad/reports/crosstalk-*.md`).

### Bass / Treble tone stack + switchable MID CUT (2026-09-07)
- 🔴 **Errata #20 — tone.** Two findings: the recovered coupling from Q2's drain
  to the volume pot was the **470 pF chime cap alone** (a 1.3 kHz high-pass — no
  bass reached the rest of the amp), and the designed "Tone" substitute was a
  single treble-cut pot while the Cambridge Reverb's panel has **Bass and Treble**.
  **Built design:** `C_cpl_out` 1 µF full-band coupling; a **passive James
  (Thomas-Vox) Bass/Treble network** — the originals' topology, asymmetric, more
  cut than boost, kept on purpose over a hi-fi active Baxandall so the amp keeps
  its character — driven by a TL074 (`IC3`: input buffer, ×2 make-up, gyrator,
  output buffer, own mid-rail `VBIAS_3`), both pots 250 k lin in the original
  holes; `C_treble` 470 pF becomes a bright cap across the volume pot.
- **New: MID CUT toggle** for honky pickups — `R_mid` 10 k + a switched
  series-resonant gyrator shunt (1.86 H simulated + 22 nF): **−9.6 dB at ~800 Hz,
  Q ≈ 0.6**, flat when off, no DC across the switch (no pop). `SW_MID` sits in the
  **original line-reverse switch hole** — still no new panel holes.
- **SPICE:** `ac_tonestack.cir` rewritten rail-aware (every IC3 node 8.50 V, noon
  −0.21 dB flat, mid cut −9.65 dB @ 796 Hz); `sweep_tonestack.cir` sweeps both
  pots and the switch (bass −7.5 … +4.9 dB @ 100 Hz, treble −16.5 … +5.6 dB @
  10 kHz). Results in `spice/results/`.
- **Generator / placer:** `OPAMP14` (TL074 DIP-14) and `SW_SPST` symbols;
  `VB_3` / `TMK` test points (28 in total); the tone zone grew by 22 parts, so
  the THT profile packs at a 1.2 mm gap / 3.5 mm channels (SMD 0.4 mm) and the
  placer now **repairs column overflow** by moving width from the slackest
  column. Small parts (axials, discs, chips) keep their **schematic order** on
  the shelves instead of tallest-first, so netlist neighbours stay board
  neighbours in the dense tone zone; the tone/preamp column gets a width weight.
  On the 155 × 90 SMD board the 13 wiring-edge groups no longer fit in one row,
  so the three input-jack pad groups run down the **left edge** next to the
  preamp. **Keepout rule areas** (2 mm edge frame + squares round the M3 holes)
  are exported to the router, which otherwise happily ran 45 mm of trace along
  the board edge and under a hole. `route_board.py` refuses a board without its
  `.kicad_pro` (a copy routed without the project's net classes came back with
  0.2 mm tracks and 400 DRC errors) and prunes the zero-length segments the SES
  import leaves.
- **BOM:** `IC3` TL074CN + DIP-14 socket, `POT_BASS` / `POT_TREB` (reused panel
  pots), `SW_MID`; 138 components + 28 test points; 90 SMD parts on the variant.
- **Boards regenerated and re-routed** (a dozen router settings each): **THT
  208/212 routed, DRC clean** (was 167/168 + 3 starved thermals on the previous
  placement); **SMD 207/213 routed, 4 starved thermals** (was 162/169 clean).
  The four / six open links are listed in `kicad/PCB-NOTES.md`. The counts move
  with every placement change; `kicad/reports/` holds the evidence.

### SPICE parameter sweeps, committed results, tremolo LFO fix (2026-09-07)
- **Six ngspice sweeps** added next to the fixed-point checks, and `run_all.sh`
  now writes every result table to **`spice/results/`** (committed evidence):
  JFET drain voltage vs `R_s` across the datasheet Idss/Vp spread (the recovered
  2.2 k suits a *high*-Idss part; a typical one wants ~1.0 k; a 1 mA part cannot
  reach 8–9 V — errata #15 quantified) *(withdrawn 2026-12-23: leave 2.2 k with every JFET,
  errata #52)*, tone-pot travel, LFO rate vs speed pot,
  Class-A bias vs standing heat / THD, power-amp clean power vs mains ±10 %
  (8.9 / 11.7 / 14.8 W).
- 🔴 **Errata #19 — the tremolo LFO did not work as recovered.** Sweeping the
  recovered single-arm Wien network showed it oscillates only for the bottom ~5 %
  of the speed pot, at 45–80 Hz, and not at all elsewhere. **Fixed:** symmetric
  network with a **dual-gang 250 k speed pot** (one gang per arm, same panel
  hole), 15 k floors, 1 µF timing caps → **10.6 Hz … 0.60 Hz** at constant
  amplitude (`sweep_lfo_speed.cir`; the pre-fix network is kept as
  `sweep_lfo_speed_recovered.cir`). `POT_SPD_A`/`POT_SPD_B` are the two gangs of
  one new part; the original speed pot is no longer reused.
- Both boards regenerated and re-routed for the new tremolo parts (six router
  settings each): **THT 167/168 routed, 3 starved-thermal errors** (was 166/166
  clean on the previous placement); **SMD 162/169 routed, DRC clean** (was 165/167
  + 1 error). The open links are listed in `kicad/PCB-NOTES.md`; the counts move
  with every placement change — `kicad/reports/` holds the evidence.

### Mixed SMD/THT variant + JFET pin-number fix (2026-09-06)
- 🔴 **Errata #18 — JFET pins.** The generated JFET symbol had 2 = Gate / 3 = Source;
  the onsemi 2N5457 (TO-92) and MMBF5457 (SOT-23) datasheets both number the leads
  **1 D / 2 S / 3 G**, so the THT board would have swapped gate and source on Q1,
  Q2 and Q_rec. Symbol renumbered, both boards regenerated. Caught while adding
  the SOT-23 footprint.
- **Build profiles.** `gen_kicad.py`, `gen_pcb.py` and `gen_bom.py` take
  `--profile tht|smd`: one schematic source, two footprint maps and board
  parameter sets. `tht` is unchanged (`kicad/`, 190×115). **`smd` writes a
  self-contained project to `kicad/smd/`** (`cambridge_reverb_smd.*`, lib tables
  pointing one level up) sized **155×90 mm** — the Part 7 safe-bet chassis.
- **What goes SMD (70 parts):** 0805 resistors (1206 for `R_reg2`), 1206 caps
  ≤ 100 nF (C0G in the signal path), 1210 for the 120 nF / 1 µF / `C_zobel`,
  SMA + SOD-123 diodes, SOT-23 JFETs fitted directly. **Deliberately THT:** power
  parts, all electrolytics (a standing can uses less board than an SMD can — the
  area check showed converting them *loses* 380 mm²), DIP-8 sockets for the
  TL072s, the three bench-trimmed source resistors, LED, connectors, test points.
  Parts area 4 560 mm² → 48 % of the 155×90 usable area (THT 60 %).
- **THT board re-routed** after the pin fix (and a column-balance fix: the
  power-amp width weight was starving the effects column): **166/166 connections,
  0 DRC violations, 66 vias** — fully routed for the first time.
- **SMD-profile placement:** 6 mm margin, 0.6 mm part gap, 3 mm channels, pad row
  kept clear of the corner holes; pre-route DRC 0 errors. Routed with a **GND pour on both layers** (top
  pour solid to the SMD ground pads only; the router is shown just the bottom plane
  so it drops a via per SMD ground pad — with both planes visible it left 20 ground
  pads on islands) and **2.0 / 1.0 mm HighCurrent / Power classes** for this board
  (errata #11 addendum; the THT 2.5 / 1.5 mm traces starved the router to 9–11 open
  links). **Committed SMD board: 165/167 routed, 1 DRC error (starved thermal),
  109 vias**; the two open items are documented as GUI touches.
- `bom/bom-smd*.csv` with spec notes (no invented part numbers) and
  `production/smd/bom-jlcpcb.csv` + position file for JLCPCB assembly of the SMD side.
- **Datasheets committed** (`datasheets/`, 13 PDFs, ~15 MB) with a manifest
  (`SOURCES.md`: source URL, revision, SHA-256 prefix, and which footprint / pin
  number / design value each sheet backs). Reverses the earlier "not committed"
  policy — errata #18 is exactly the kind of error only the drawing catches.
- **Verification tooling in the repo:** `kicad/gen/check.sh tht|smd [--no-regen]`
  regenerates a profile and writes ERC/DRC reports to `kicad/reports/`; the
  committed reports are the evidence for the numbers in `PCB-NOTES.md`.

### Footprint fixes, floor-plan placement, headless autoroute (2026-09-06)
- **PCB-AUDIT §1 defects fixed with datasheet-derived project footprints:**
  `TO-220-5_Vertical_P1.70mm_LM1875` (TI NDH0005D inline TO-220-5; 1.1 mm drill,
  **1.45 mm pads → 0.175 mm annular**, was 0.0875 → the 5 `annular_width` DRC
  errors are gone) *(corrected 2026-12-23: that package is not inline, its leads stand in two
  rows, errata #44)* and `Bridge_KBP_P3.81mm` (Diodes DS39310 KBP404G–KBP410G:
  3.81 mm pitch, 1.2 mm drill, pins **+ ~ ~ −**; replaces the `PinHeader_1x04`
  placeholder). The schematic bridge symbol is renumbered to the KBP physical
  order (1=+ 2=~ 3=~ 4=−). One footprint cannot also take a KBU (5.08 mm pitch) —
  errata #3 updated with the swap procedure.
- **Value-aware footprint sizing** (`gen_kicad.footprint_for`): 4700 µF → D18 P7.5,
  2200 µF → D16 P7.5, 1000 µF → D12.5 P5, 47 µF → D6.3, ≤22 µF → D5 (tantalums on
  2.5 mm); 5 W `R_bleed` → 20 mm power axial, 1 W `R_27V` → DIN0414; the 0 Ω
  speaker-return link `R_spk_rtn` gets 1 W-size pads (it carries the speaker
  current). The old board had every can as D8 and every resistor as ¼ W.
- **`gen_pcb.py` now places to the Part 5 floor plan**: five zones left→right
  (Input/Preamp | Tone | Reverb/Trem+MRB | Power Amp | PSU), widths auto-balanced
  so the columns pack to equal height, signal-chain order inside each zone;
  LM1875/LM317 on the top edge with the 10 mm keep-out; every off-board connector
  on the bottom wiring edge under its zone, `T1` far right; 4 × M3 mounting holes.
  **DRC before routing: 0 errors, 0 warnings** (was 9 errors + ~155 silk warnings).
- **Chassis-fit figure corrected:** the earlier 48–53 % / 82–90 % packing densities
  summed bounding boxes *including hidden text*. Text-less: **~33 % on 190×115,
  ~56 % on 155×90** — the "safe-bet" board is dense but no longer "not buildable"
  (errata #9 still says measure first). Old `unconnected` counts (131) were also
  from the 102-part board; the board is 113 parts / 145 connections now.
- **Bench test points (26).** One-pin `TP_*` symbols on each sheet (in the netlist
  and BOM — one order line), project footprint `TestPoint_THT_D2.0mm_Label`
  (2.0 mm pad / 1.0 mm drill for a header pin or wire loop) whose *value* prints
  the net alias on the silkscreen. `gen_pcb.py` lays them in a strip across the
  top of every zone with a GND pin per zone for the probe clip. Coverage follows
  the Part 5 bring-up order: `VRAW`/`+33V5`/`VREG`/`+17V`, JFET drains `Q1D`/`Q2D`/
  `QRD` (the errata #15 trim), `VB_R`/`VB_T`, `PRE`/`TONE`/`BLEND`/`TREM`/`MRB`/
  `PA_IN`, `TK_IN`/`TK_OUT`, `LFO`, `PA_B`/`PA_OUT`/`SPK`. Expected values are
  tabulated in `kicad/PCB-NOTES.md`.
- `datasheets/SOURCES.md` records the package drawings used; Part 10 / kicad README
  list the new footprints.
- **Wiring edge per Part 4:** the off-board connectors are now project *wire pad*
  footprints (`WirePad_1x0N_P2.54mm_D1.2mm`: 2.0 mm pads / 1.2 mm drill for jacks,
  pots, tank, DIN; `WirePad_1x0N_P5.08mm_D1.5mm`: 3.0 mm pads / 1.5 mm drill for
  the speaker and transformer) instead of 2.54 mm pin headers.
- **Net classes:** `VRAW`, `AC1`, `AC2` (bridge/transformer, full supply current)
  moved from Default 0.5 mm to **HighCurrent** (errata #11 updated).
- **Headless autoroute** — `kicad/gen/route_board.py`: pcbnew DSN export → Freerouting
  → SES import → pour refill. Findings: Freerouting **2.1.0** ignores every pass /
  timeout limit in CLI mode and only writes output at 0 unrouted (and its
  multi-threaded router crashed), so the script drives **1.9.0** under `xvfb-run`
  (honours `-mp`, always writes the SES). The script injects Freerouting's
  `autoroute_settings` into the DSN to make the bottom layer 6× more expensive
  than the top, because a free two-layer run put ~2.4 m of copper on the bottom
  and sliced the GND pour into islands (10–11 GND pads unconnected). The
  LM1875's 1.70 mm pin pitch cannot take a 1.5/2.5 mm trace past its neighbours,
  so `gen_pcb.py` pre-routes two **locked 0.9 mm escape stubs** (pins 4/5) that
  export as fixed wires. Placement was tuned for
  routability along the way (Tone stacked under Preamp, reverb block at the bottom
  of its column next to the tank pads, VBIAS dividers and footswitch pull-downs
  next to their loads, serpentine shelf rows so wrapped rows stay adjacent, a
  wider power-amp column). Before the test points the flow reached 144/145
  routed with 0 DRC violations (one `PA_OUT` link blocked by `R_bias1`).
  **Committed board (with the 26 test points): 161/166 connections routed, 0 DRC
  violations (`--severity-all`), 54 vias**; the five open links are listed in
  `PCB-NOTES.md` as a GUI finish.

### Class-A power-amp variant (2026-06-16)
- Explored running the power amp in **Class A** (AC15-style). Sim
  (`spice/tran_classa_output.cir`): Class A drops crossover THD from ~1.05% to
  ~0.0025% -- the cost is ~16W continuous heat for ~1W of pure Class A (slides to
  AB beyond), documented in `docs/classA-power-amp.md`. *(Corrected 2026-12-23: these are
  figures of a bare transistor stage without feedback, not of the LM1875, errata #60.)*
- Built it as a **variant alongside the AB amp** (user choice): standalone
  ERC-clean `kicad/power_amp_classa.kicad_sch` (gen_classa.py) = the LM1875 stage
  + an LM317 constant-current sink (R_set 2.5R -> 0.5A from output to GND) =>
  single-ended Class A up to ~1W. Main board stays Class AB. Adds a 2nd LM317 +
  R_set + bigger heatsinks; ERC 0.

## Design deliverables

As delivered in June 2026. What has changed since stands in the entries above.

- **Part 1 — Modernization Guide:** all circuit sections, safety.
- **Part 2 — Full BOM:** Mouser/Digikey part numbers, ASCII schematics.
- **Part 3 — Wiring harness:** star grounding, footswitch DIN pinout, troubleshooting tables. *(Corrected 2026-12-23: "color codes" stood here too; Part 3 never had any.)*
- **Part 4 — JLCPCB fabrication guide:** KiCad design rules, Gerber export, silkscreen layout.
- **Part 5 — Thermal & placement:** thermal calcs, component placement floor plan, assembly drawings (LM1875 requires ≤2.5 °C/W heatsink; original bracket suitable). *(Corrected 2026-12-23: 4 °C/W or better, flat at the back; nobody has measured the original bracket, errata #54.)*
- **Part 6B — SPICE simulations:** guitar-optimized LTspice sims for all six circuit blocks (supersedes original Part 6).
- **Part 7 — Chassis measurement:** measurement procedure and PCB sizing strategy.
- **Part 8 — Verified BOM:** in-stock status, alternatives for discontinued parts.
- **Part 9 — Transformers & magnetics:** T1 testing, AnTek AS-0524 toroidal T1 option, reverb pan impedance matching, MRB inductor substitution (Fasel wah inductors).
- **Part 10 — KiCad project files:** .kicad_pro, .kicad_sch with 8 hierarchical sheets, custom symbol library (VTL5C1/reverb tank/6-pin DIN), custom footprint library (VTL5C1/1H toroid/35-pad wiring edge array).

## Errata
Identified and resolved 17 cross-document inconsistencies. Three high-priority
issues flagged: discontinued JFET part numbers, output coupling cap, and related items.

## Unreleased
- Initial git repository structure created.
- Reconstructed Parts 1-10 + errata into docs/ from recovered conversation
  content (see docs/PROVENANCE.md for method and verification notes).
- Added bom/bom.csv, spice/power_amp_lm1875.cir, kicad/netlist-notes.txt.

### Consistency pass & build-out (2026-06-14)
- **Errata Issues 9–17 resolved** (docs/errata.md): board-dimension decision
  point, LM317 17 V set-resistor correction (R_reg2 3.0k→3.09k for 17.0–17.5 V),
  missing HighCurrent net class, via-drill/trace-width reconciliation, reverb-pan
  and JFET-bias consistency confirmations, filter-cap and bypass wording.
- **BOM cross-check** (bom/cross-check.md): added the missing preamp, reverb,
  tremolo, MRB, panel-pot, FX-loop, and mechanical/safety rows to bom/bom.csv
  (values from Part 2 + netlist-notes); flagged SPICE simplifications and the
  unrecovered tone-stack values.
- **KiCad project re-authored** (kicad/): cambridge_reverb.kicad_pro (3 net
  classes), custom symbol library (VTL5C1, reverb tank, DIN-6), custom
  footprints (VTL5C1, 1H toroid, 35-pad wiring edge array), library tables, and
  SCHEMATIC-BUILD.md.
- **Reference content** added to empty dirs: datasheets/SOURCES.md,
  photos/CAPTURE-CHECKLIST.md, production/CHECKLIST.md.

### SPICE verification + validated EDA files (2026-06-14)
- **KiCad files validated** with kicad-cli 7.0.11: custom symbol library and
  footprints parse and plot cleanly; .kicad_pro is valid JSON.
- **ngspice block sims added** (spice/): ac_power_amp_lm1875.cir (with C_fb_hf +
  10" speaker model), ac_reverb_driver.cir, ac_mrb.cir, dc_preamp_jfet.cir,
  tran_tremolo_lfo.cir, shared models/ (opamp1p.sub, jfet_2n5457.lib), run_all.sh.
  All run under ngspice-42 and reproduce the documented gains/frequencies.
- **Two findings from running the sims** (folded into errata #15 + cross-check):
  power-amp LF −3 dB is ~17 Hz (input pole, not just C_gain); preamp Rs 2.2 kΩ
  biases the drain cold at ~12 V — Rs ≈ 1–1.2 kΩ hits the 8–9 V target. *(Withdrawn
  2026-12-23: 12 V is right and the target was wrong, errata #52.)*

### Generated hierarchical schematic (2026-06-14)
- **Wired KiCad schematic generated** (kicad/): root + 8 hierarchical sheets
  (power_supply, preamp, tone_stack, reverb, tremolo, mrb, power_amp, switching)
  via kicad/gen/gen_kicad.py, plus a self-contained primitive symbol library
  (symbols/cr_primitives.kicad_sym).
- **Verified with kicad-cli 7.0.11:** the hierarchy netlists to 94 components,
  56 nets (grew to 102/58 with the VBIAS + footswitch-pulldown additions below),
  **0 unconnected pins**, no duplicate references; GND spans 55 nodes;
  all inter-sheet signals resolve. PDF/SVG of all sheets render correctly.
- Connectivity uses global labels (rails/cross-sheet) + local labels; references
  are descriptive to match the BOM/docs.

### Schematic passes ERC (2026-06-14)
- Installed KiCad 8.0.9 (PPA) and ran a real `kicad-cli sch erc`: **0 violations**.
  Fixes: snapped all pins/wires to the 1.27 mm connection grid (was 338 off-grid),
  and gave the footswitch lines (FS_REV/TREM/MRB) a real second endpoint via
  100 k control pulldowns on the effect sheets.
- Added a mid-rail **VBIAS** network (divider on the Power Supply sheet) and
  referenced the TL072 reverb/tremolo stages to it, so the single-supply op-amp
  stages are electrically real (design addition, flagged in the sheets).
- Schematic now 102 components, 58 nets, 0 unconnected, VBIAS spans 10 nodes.
  Remaining to-finish: tone-stack values (TBD) and inter-effect routing order.

### Auto-placed PCB (2026-06-14)
- **Board generated** (kicad/cambridge_reverb.kicad_pcb) via kicad/gen/gen_pcb.py
  using the KiCad 8 pcbnew API: all 102 footprints assigned + placed, 58 nets
  with pads assigned (ratsnest matches schematic), 190×115 mm Edge.Cuts outline,
  bottom-layer GND pour. Footprints carry into the schematic (Footprint field).
- **Placed, not routed.** kicad-cli pcb drc: the report is dominated by 130
  unconnected (unrouted signal nets — GND is poured) plus cosmetic silk/courtyard
  overlaps from dense auto-placement; the netlist itself is correct. See
  kicad/PCB-NOTES.md for the DRC breakdown and remaining hand-work (placement,
  routing, DRC-to-zero, Gerbers).
- Switched the schematic resistor footprint to the compact vertical variant.

### Power-section routing demo + chassis-fit check (2026-06-14)
- **Routed power demo** (kicad/power_section_demo.kicad_pcb): the +33V5 (2.5 mm
  HighCurrent) and +17V (1.5 mm Power) rails + LM317 ADJ node routed over a GND
  pour. kicad-cli pcb drc -> 0 violations. VREG_IN/VRAW left as ratsnest (the VREG_IN
  cross-row link needs a via — documented).
- **Chassis-fit packing-density check** in gen_pcb.py: ~51% on 190×115 (original
  PCB size, feasible-but-tight) vs ~88% on the Part 7 155×90 safe-bet — i.e. the
  102-part through-hole design does NOT fit the smaller chassis comfortably.
  Recorded in kicad/PCB-NOTES.md (ties to errata #9): measure the real chassis,
  or move passives to SMD, before committing to a board size.

### Audit, sockets, schematic centering & VREG_IN pass (2026-06-15)
- **Availability / sockets / current / noise audit** (docs/component-availability-
  audit.md): parts tiered by sourceability (JFETs + LM1875 are the single-points-
  of-failure); DIP op-amp sockets made REQUIRED (machined-pin); per-rail current
  budget; noise review. (Power-budget numbers were later corrected — see roast R2.)
- **+27V → VREG_IN:** kept the R_27V/C_filt1 element as an LM317-input RC pre-filter
  + power-amp decoupler (a noise feature), bumped 47Ω→100Ω/2W→1W, renamed the net
  and corrected the "27V rail" misnomer (~32V) across schematic/PCB/docs.
- **Schematic pages centered**; **PCB layout audit** (kicad/PCB-AUDIT.md) with the
  off-board-pot footprint fix + grid centering; **SPICE audit** (block-level).

### Roast pass (2026-06-16) — see docs/roast-2026-06-16.md
- 🔴 **R1 added a MAINS PRIMARY FUSE** (was missing — only a secondary fuse
  existed; a mains-powered amp needs primary fusing). BOM + Part 1 safety/Part 3.
  *(Corrected 2026-12-23: Part 1 and the BOM had it, Part 3 did not. It has it now, with the
  whole mains side, errata #45.)*
- 🔴 **R2 corrected the power spec:** 18 W is unreachable on the 33.5 V single rail
  (needs 17.0 V peak, only 16.75 V available) → real ceiling ~12 W. Fixed Part 1,
  Part 5 thermal, and the availability audit (which I'd built on the bad 18 W).
- 🟠 **R3** rebalanced the broken reverb mixer (R_dry_tap 1M→220k) and flagged that
  the unbuffered inter-effect chain needs a real summing stage before fab.
- 🟠 **R4** marked the orphaned `Wiring_Edge_Array_35` footprint as unused.
- 🟡 **R5–R8:** F1 inrush-path placement, shared-VBIAS tremolo bleed, the rail-less
  SPICE scope caveat, and this CHANGELOG cleanup — all documented.

### BOM value normalization + README refresh (2026-06-16)
- Generator now normalizes value strings (2K2→2.2k, 4K7→4.7k, drop " film") so the
  grouped BOM consolidates cleanly. ERC/DRC/SPICE unaffected.
- Rewrote the top-level **README** to match the current state: the generated +
  tool-verified KiCad/BOM/SPICE flow, the ~12 W power ceiling, the mains-fuse
  safety note, the 190×115 board / chassis-fit caveat, and the honesty/provenance
  framing. (Was still describing the original reconstructed-docs state.)

### Tone stack designed + verified (2026-06-16)
- The `TONE_STACK` placeholder (TBD) is replaced by a **working passive Vox-style
  tone**: Volume pot + a treble "cut" (C_cut 10 nF + POT_TONE 100 k to ground),
  since the original 25-5274-2 values were never recovered. Response simulated in
  `spice/ac_tonestack.cir`: flat at bright (−1.6 dB), musical treble cut at the
  dark end (−9 dB @ 5 kHz, −14 dB @ 10 kHz). Flagged as a designed substitute
  (the original panel may have had separate Treble/Bass). ERC 0; BOM regenerated.

### Schematic completion + generated BOM (2026-06-16)
- **Completed the schematic** — added parts that were in Part 2/the BOM but never
  placed: the four rectifier snubbers (C101–C104), the 2nd pre-filter cap
  (C_filt2), and the tremolo **speed/depth pots** (POT_SPD as a rheostat in the
  Wien arm, POT_DPT scaling the LFO into the LED). 117 components, ERC 0.
- **BOM is now GENERATED from the schematic** (`kicad/gen/gen_bom.py`): every
  reference is 1:1 with the netlist (no more drift — the hand BOM had ~20 missing
  and ~20 stale rows), merged with curated P/Ns + notes and an explicit
  off-board/mechanical section. Added `bom/bom-grouped.csv` (by value, for
  ordering). Density rose to 53 % / 90 % (190×115 / 155×90) — reinforces the
  chassis-fit finding.

### Effects-chain redesign (2026-06-16) — resolves roast R3 + R6
- **Active reverb wet/dry summer** on the spare IC1-B half (inverting summer about
  VBIAS_R: dry always on, wet via POT_REV, unity each). Removed the broken passive
  R_dry_tap/R_blend1/R_blend2 mixer.
- **Output buffer** on the spare IC2-B half drives PA_IN from the post-MRB node
  (removed the unbuffered R_painput 1 M and the dead C_trem_out/R_trem_pass branch).
- **Split bias:** VBIAS → independent **VBIAS_R / VBIAS_T** dividers (100k/100k +
  47 µF each) so the LFO can't modulate the reverb reference.
- **Rail-aware verification:** new `models/opamp_rail.sub` (output clamped to the
  supplies) + `spice/tran_reverb_mixer.cir` confirm single-supply mid-rail bias
  (8.50 V), unity sum, and ±7 V headroom before clipping — the kind of large-signal
  check the rail-less model couldn't do (roast R7).
- ERC 0; full board regenerated (106 footprints); demo DRC 0; BOM updated.
