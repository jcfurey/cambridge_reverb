# Vox Cambridge Reverb — Part 3: Wiring Harness & Troubleshooting

> Reconstructed document — see `PROVENANCE.md`. Rewritten in December 2026 from the finished boards: pad names and
> nets come from the netlist and the silkscreen, voltages and levels from the simulations. Nothing has been measured
> on a built board yet.

1. [Mains side](#mains-side-off-the-board-read-this-before-you-open-the-amplifier): first, and finished before the
   board gets its first volt.
2. [Where the wires go](#where-the-wires-go): panel, tank, pedal, transformer, loudspeaker.
3. [Star grounding](#star-grounding) and the [eight wiring rules](#ground-loops--eight-wiring-rules): before the
   board goes into the chassis.
4. [Troubleshooting](#troubleshooting--no-sound-at-all).

When to connect what, and what to measure after each step, is in
[production/BRING-UP.md](../production/BRING-UP.md).

## Mains side (off the board): read this before you open the amplifier

*Errata #45 and #53. This is normal practice for a metal chassis with a protective earth. It was written without
sight of the inside of your amplifier: where the wiring differs from this text, trace it before you cut it. If you
are not used to mains wiring, have somebody who is do this part or check it.*

### Every time, before you touch anything inside

1. **Pull the plug.** The switch is not enough: with the plug in, the cord, the fuse holder and the switch stay live.
2. **Empty the big capacitor.** Original amplifier: hold a 100 Ω / 5 W resistor across it for five seconds, by
   insulated leads. Rebuilt amplifier: wait three minutes, `R_bleed` empties `C_main`.
3. **Measure**, meter on DC volts, across that capacitor. On the new board that is from `+33V5` to `PGND` (THT board:
   to the `CT` pad of `T1`). Below 1 V, or do not touch it yet.

### What comes out

- **The line-reverse switch with all its wires, and every capacitor from it, or from a mains wire, to the chassis.**
  On many amplifiers of that time this switch chose which wire of the cord a small capacitor tied to the chassis.
  After sixty years such a capacitor can be a short circuit from the mains to the strings. If you find one, it goes.
- The MID CUT switch takes the empty hole. **Nothing at mains potential may remain there**, and the two leads of
  MID CUT stay away from the mains wiring.
- **A cord with two cores.** The amplifier needs three. An adapter that leaves out the earth pin is just as wrong. An old
  three-core cord comes out too if its sheath is hard or cracked.

### The order of things

```
line  ──── fuse ──── power switch ──── transformer primary ──── neutral
earth ──── its own stud on the chassis   (the longest of the three wires)
```

| Cord | Line | Neutral | Protective earth |
|---|---|---|---|
| North America | black | white | green |
| Europe | brown | blue | green-yellow |

**The leads of a transformer have colours of their own.** On the AS-0524 BLACK is an end of the primary, and GREEN
is a secondary winding, not earth.

- **Cord:** three cores, through a strain relief. A pull on the cord must not reach a joint.
- **Wire for the mains side:** stranded copper, 0.75 mm² (18 AWG), insulation marked 300 V or more. The cores of a piece
  of new three-core cord will do. The earth wire is green or green-yellow and never thinner than the others. The thin
  wire of the controls has no place here.
- **Earth:** first in, last out. It gets its own stud near the cord entry: an M4 screw through bare metal (scrape the
  paint off), fixed with a nut of its own. On it: the crimped ring of the mains earth, toothed washer, nut; this
  nut is never opened again. Above it the rings of the transformer's screen and of the wire from `J_CHS`, then the last
  nut; nothing else shares the stud. Leave the earth wire longer than the other two, so that it is the last to tear off.
- **Never lift or interrupt the mains earth, not even through a capacitor.** Hum is cured on the board's side (the
  eight rules below), never here.
- **The socket counts too.** All tests here end at the earth pin of the plug. A plug-in socket tester shows whether the
  socket really has an earth behind it and, in North America, whether line and neutral are on the right pins. If it
  shows a fault, have the socket repaired first.
- **Fuse in the line wire**, slow (time-lag), 250 V: **T800 mA at 120 V**, T400 mA at 230 V. On a panel holder the
  line goes to the contact at the *end*, so that nothing you can touch is live while the fuse is out. This is not the
  fuse on the board: `F1` protects the secondary only.
- **Power switch** behind the fuse, in the line wire. A pilot lamp for mains voltage, if there is one, sits behind
  both, across the primary.
- **Every joint covered** (heat-shrink or insulated crimps) and every wire tied down before its joint, so that a wire
  that comes loose cannot reach the chassis or the board. Mains wiring and the input end of the board belong at
  opposite ends of the chassis.

### Fuse and cord entry: two ways, your choice

The names are those of the [parts list](../bom/bom-smd-grouped.csv). Both ways take the fuse `F_MAINS` (5 × 20 mm).

| | What | In the panel |
|---|---|---|
| **A** | `MAINS_A`: an inlet with a fuse drawer (Schurter 6200.22; 6200.2200 on the maker's sheet) and a standard three-core cord. The fuse is already wired into the line pole; the earth tab goes to the stud. The drawer opens only when the cord is out | a new opening: 27.5 × 31.5 mm, and two M3 holes 36 mm apart |
| **B** | the original cord entry with a new three-core cord and a strain relief, and `MAINS_B`: a touch-proof fuse holder (Schurter 0031.1706, cap included) in place of the original one | no new hole, if the old one fits: the holder needs 13 mm. Measure the old hole; a smaller one has to be opened up |

With B the original fuse holder may stay if it is sound. It probably takes 6.3 × 32 mm fuses: then buy the same value in
that size, 0.8 A slow at 120 V, 0.4 A slow at 230 V. Cord, strain relief, ring terminals, toothed washers and the rest
are listed in the row `MAINS_SMALL`.

### Transformer

**The original may stay** if the amplifier was made for your mains voltage and the transformer passes three tests. (One
made for 117 or 120 V burns out on 230 V: there only the AS-0524 will do.) Make the first two before you order, with the
plug out and all its leads free. The third has to wait until the new mains side is finished.

1. **Windings**, ohmmeter: the primary has clearly more ohms than the secondary. The secondary has two ends and a
   centre tap between them.
2. **Insulation:** primary to secondary, and each of them to the core, at least 10 MΩ at 500 V DC. A multimeter
   cannot test that; an electrician can.
3. **Voltage:** at most 26 V AC from each end of the secondary to the tap, with nothing connected and 120 V mains.
   At 132 V mains this gives 40 V on the board; with more the 50 V capacitors lose their reserve. How to measure it:
   next section.

**AnTek AS-0524** (`T1_NEW` on the parts list): two 115 V primaries, two 24 V secondaries, every colour twice. Sort
the leads into windings with an ohmmeter first. For 120 V mains, after its data sheet:

| Leads | Go to |
|---|---|
| both RED together | power switch (line) |
| both BLACK together | neutral |
| PURPLE (screen) | earth stud |
| GREEN of secondary 1 | board pad `AC` |
| BLUE of secondary 1 **and** GREEN of secondary 2, joined | board pad `CT`. If the two do not fit into its 1.5 mm hole: join them, cover the joint, and lead one wire of 0.75 mm² to the pad |
| BLUE of secondary 2 | the other board pad `AC` |

`JP_BR` on the board stays open. For 230 V mains the primaries go in series: RED 1 to the switch, BLACK 1 joined to
RED 2 (cover the joint), BLACK 2 to neutral. *115 V windings in parallel on 230 V burn out.* Cover the end of every
lead you do not use, each one singly. How to mount it: [docs/09](09-transformers-magnetics.md).

### Test it before the board is connected

1. **Plug out, fuse in, ohmmeter:**

   | Between | Right |
   |---|---|
   | earth pin of the plug and bare metal of the chassis | below 0.5 Ω, after you have taken off what the meter shows with its two leads held together |
   | line pin and chassis, neutral pin and chassis, power switch on and off | open (above 1 MΩ) |
   | line pin and neutral pin | open with the switch off. With it on, the ohms of the primary. AS-0524 (calculated): about 13 Ω wired for 120 V, about 53 Ω wired for 230 V. **13 Ω and a 230 V socket: do not plug in.** The two primaries are in parallel and would burn out |
   | **fuse taken out, switch off:** neutral pin of the plug and the end of the primary that does **not** go to the power switch (AS-0524: the BLACK side). Measure before you cover that joint | 0 Ω. Open: line and neutral are exchanged, or the fuse or the switch sits in the neutral wire. **None of the other tests shows this, and the amplifier would play; but with the switch off or the fuse blown the transformer still has mains voltage.** Put it right before you plug in, then put the fuse back |

   North American plug, pins towards you, earth pin down: the neutral is on the right (it is not always the wider pin). A
   European plug that fits both ways round has no fixed neutral: there one of its two pins must read 0 Ω.

2. **Each secondary lead in its own terminal of a terminal strip**, connected to nothing else. Only the two leads that
   make the centre tap of the AS-0524, BLUE of secondary 1 and GREEN of secondary 2, share one terminal: that is `CT`.
   Plug in through a series lamp: a 60 W incandescent or halogen lamp for your mains voltage (no LED lamp, not even one
   that is sold as "filament"), in a proper covered holder, in the line wire of a short extension cord whose earth wire
   goes straight through. Use a socket behind a ground-fault breaker (GFCI, RCD) if you have one. The lamp may flash;
   then it must go **dark**, or glow faintly at most. A lamp that stays bright means a short circuit: with the AS-0524
   usually one primary turned round. Plug out, swap the two leads of *one* primary.
3. **Meter on AC volts.** Clip it on with the plug out, then plug in, keep your hands off and read. The table is for
   exactly 120 V. Read the voltage of your socket on a plug-in power meter and scale the limits with it: at 125 V the
   AS-0524 gives 26.0 V from each end to the tap, and the limit is 27.1 V.

   | Reading (120 V mains, nothing connected) | Meaning |
   |---|---|
   | 48 to 50 V between the two `AC` leads, 24 to 25 V from each to `CT` | right: tap to the board's `CT`, **`JP_BR` open** |
   | 0 V between the two `AC` leads, 24 to 25 V from each to `CT` | one secondary is turned round: swap its two leads. *You would not see it later on a DC range: the board still reads 33 V, with half the ripple frequency and direct current in the transformer* |
   | 24 to 25 V between two leads, and there is no third | a single winding: ends to `AC`, `CT` empty, **`JP_BR` fitted** |
   | more than 26 V from one end to the tap | too much for this board: use the AS-0524 |
   | 48 to 50 V between two leads, no tap | **cannot be used on this board.** With `JP_BR` fitted more than 60 V would reach 50 V capacitors |
   | 48 to 50 V between `CT` and one `AC` | these two are the ends of the winding, and the tap is on the **other** `AC`. Plug out, exchange `CT` with that other one, and measure again. **Do not connect them as they are:** again more than 60 V |

The lamp does **not** protect the board from the last three: the board draws too little to light it. That is why
this measurement comes first. When it is right: plug out, and on with
[production/BRING-UP.md](../production/BRING-UP.md). Its step 3 connects the wires to `T1`.

### The bond that protects the player

The strings are connected to the board's signal ground. Signal ground reaches the earthed chassis in one place only:
through the sleeves of metal input jacks, or through one wire from `J_CHS` (rule 1 below). That bond is a **protective
earth**, not only a cure for hum. If the insulation of the transformer ever fails, it is what makes the fuse open.
With insulated jacks and this wire forgotten the amplifier plays as if nothing were wrong.

Check it on the finished amplifier, plug out: **below 0.5 Ω from the earth pin of the plug to the sleeve of
input 1.** Never play the amplifier without it.

## Where the wires go

```
           heatsink of the LM1875 (outside the board, fixed to the chassis)
       +-----------------------------------------[ LM1875 ]-----------------+
 J_IN1 |                                                                    |
 J_IN2 |                                                                    |
 J_IN3 |              SMD board, component side               J_CHS         |
       |                                                                    |
       |                                                                    |
       +--------------------------------------------------------------------+
         BASS TREB MID VOL SPD_A SPD_B DPT   REV1  REV  FS1   LS1   T1  JP_BR
         |<-------- front panel -------->|   tank  pot  pedal spkr  transf.
```

On the THT board the three input groups sit at the left end of the wiring edge, in front of `POT_BASS`, and there is
no `J_CHS`.

- Signal wires leave at the left, loudspeaker and transformer wires at the right. Keep it that way in the chassis:
  signal wires along the left side, power wires along the right, never in one bundle. Where they must cross, cross at
  a right angle.
- Leave the wires long enough to lift the board at its wiring edge. (The LM1875 has to come off its heatsink for
  that: [docs/05](05-thermal-placement.md).)
- Put each wire through from the component side and solder it on the other side. Tie the wires together a finger's
  width from the pads: a pull must not reach a pad.
- Only wires go to jacks, pots and switches. No resistor or capacitor is soldered to a lug: both boards carry them all
  (errata #63).

### Wires

The pads for controls have 1.2 mm holes, those for power (`LS1`, `T1`, `JP_BR`, `J_CHS`) 1.5 mm.

| To | Wire | Colour, a suggestion |
|---|---|---|
| transformer, `T1` | 0.75 mm² (18 AWG). The AS-0524 brings 30 cm of its own: twist the three together | as they come; mark the centre tap |
| loudspeaker, `LS1` | 0.75 mm², two cores | the marked core to `+` |
| earth stud, from `J_CHS` (only with insulated jacks) | 0.75 mm². From the THT board's test point 0.5 mm² (20 AWG): its hole is 1.0 mm | green-yellow |
| pots, MID CUT, lines `TRM` and `MRB` of the pedal | 0.14 to 0.25 mm² (26 to 24 AWG); twist the wires of one part together | `CCW` yellow, `W` white, `CW` orange, the same on every pot |
| input jacks | thin screened cable: core to `T`, screen to `S` | |
| line `REV` of the pedal | thin screened cable: core to the line, screen to a `G` | |
| reverb tank, `REV1` | the two screened cables of the tank | |
| inductor, `L1` | 0.25 mm², twisted | |

Black only for `G` and `S`. Green or green-yellow for nothing but the protective earth.

### Pads

Both boards carry the same groups with the same print. The last column is for the meter: which net each pad is on,
in the same order.

| Group | Pads, as printed | Goes to | Nets |
|---|---|---|---|
| `J_IN1` | `T` `S` | input jack 1, tip and sleeve | GUITAR_IN, GND |
| `J_IN2` | `T` `S` | input jack 2: `T` stays empty, see below | GUITAR_IN, GND |
| `J_IN3` | `T` `S` | stays empty, see below | FX_RET, GND |
| `POT_BASS` | `CCW` `W` `CW` | BASS, 250k linear | JB, JWB, JA |
| `POT_TREB` | `CCW` `W` `CW` | TREBLE, 250k linear | JTB, JWT, JTA |
| `SW_MID` | `A` `B` | MID CUT switch | MID, MIDSW |
| `POT_VOL` | `CCW` `W` `CW` | VOLUME, 250k audio | GND, TONE_OUT, VOLTOP |
| `POT_SPD_A` | `CCW` `W` `CW` | SPEED, one gang of the dual 250k linear | WN1, WN1, SPD_A |
| `POT_SPD_B` | `CCW` `W` `CW` | SPEED, the other gang | VBIAS_T, VBIAS_T, SPD_B |
| `POT_DPT` | `CCW` `W` `CW` | DEPTH, 100k linear | DPT_B, DPT_W, LFO_OUT |
| `REV1` | `IN` `G` `OUT` `G` | reverb tank | TANK_IN, TANK_G, TANK_OUT, GND |
| `POT_REV` | `CCW` `W` `CW` | REVERB, 100k audio | GND, WET, FS_REV |
| `FS1` | `REV` `TRM` `MRB` `G` `G` `G` | pedal socket | FS_REV, FS_TREM, FS_MRB, GND three times |
| `LS1` | `+` `-` | loudspeaker | SPK_P, SPK_N |
| `T1` | `AC` `CT` `AC` | transformer secondary | AC1, PGND, AC2 |
| `JP_BR` | `ONLY WITHOUT CENTRE TAP` | a wire link, or nothing | BR_NEG, PGND |
| `J_CHS` (SMD board) | two pads, `CHASSIS` | one wire to the earth stud, or nothing | GND, GND |
| `L1` | two pads 25 mm apart, inside the board | MRB inductor, either way round | MRB_L, MRB_T |

### Input jacks

A switched jack has a third lug: a contact that touches the tip spring until a plug pushes the spring away. Without a
plug it reads 0 Ω to the tip lug, with a plug in it is open. Which of the two is the tip lug: with a plug in the jack, the
one that reads 0 Ω to the tip of the plug. With two such jacks:

```
J_IN1 T ───── tip lug of jack 1
              switch lug of jack 1 ───── tip lug of jack 2
                                         switch lug of jack 2 ──┐
J_IN1 S ───── sleeve lug of jack 1       sleeve lug of jack 2 ──┘
J_IN2 T       stays empty
```

- Insulated jacks need a second sleeve wire: `J_IN2` `S` to the sleeve lug of jack 2. With metal jacks the panel does
  that, and a second wire would be a loop (rule 5).
- With nothing plugged in the input is shorted and quiet. Either input works alone. With two plugs only input 1 plays.
- **Check** (metal jacks: only when both sit in the panel; on the bench hold their two sleeve lugs together): `J_IN1` `T`
  to `S` reads 0 Ω with nothing plugged in, and about 2.2 MΩ with an empty plug (no cable) in either jack. Then a guitar
  cable in one jack after the other: 0 Ω from the tip of its free plug to `J_IN1` `T`. Only this last test finds tip lug
  and switch lug exchanged.
- **Jacks without a switch contact:** tips to `J_IN1` `T` and `J_IN2` `T`; the board joins them. Both inputs then play
  at once, and with nothing plugged in the amplifier hums and hisses more. Do not mix the two ways: a contact that
  goes to ground in one empty jack would then silence the other.

**Input jack 3** was a guitar input like the other two and stays one. Continue the chain: switch lug of jack 2 to the tip lug of
jack 3 (not to the sleeve), switch lug of jack 3 to its own sleeve lug. Insulated jacks need a third sleeve wire:
`J_IN3` `S` to the sleeve lug of jack 3. The [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf) shows this very
chain on the original jacks, with a resistor of 68 kΩ behind each tip: those three are not used any more. With several plugs the
jack with the lowest number plays; the original mixed them.

**Nothing goes to `J_IN3` `T`.** That pad is not an input but a tap behind the volume control, through 10 kΩ (errata #63). If you want
it, use it as a line output into 100 kΩ or more: that costs up to 2.5 dB of level at middle settings of VOLUME. A 10 kΩ line
input costs up to 9 dB, a plug that shorts the tap up to 13 dB (calculated). It is not a return: there is no effects loop.

### Panel pots

Lug 1 is the counter-clockwise end: the left lug, seen from the shaft with the lugs down. Lug 1 to `CCW`, the wiper
(middle lug) to `W`, lug 3 to `CW`. Clockwise is then "more" on every control (errata #29).

SPEED is one part with two gangs, one to `POT_SPD_A`, the other to `POT_SPD_B`. It does not matter which gang goes
where, but both must be the same way round. The part on the list has pins for a board: solder the wires to them.
The names and functions are those of the old panel, the values are not: [docs/08](08-verified-bom.md) says which pots to buy.

### MID CUT

The middle lug of the switch to one pad, **one** outer lug to the other; `A` and `B` may be exchanged. The two outer
lugs of a change-over switch are never connected with each other, so with those two nothing would happen.

Take the line-reverse switch and its wires out first, as described above. The switch on the parts list needs a 6.4 mm
hole; if the old one is larger, put a large washer on each side of the panel.

### Footswitch

The original pedal and its 6-pin DIN socket stay. Three lines and three grounds go to `FS1`. **Each button must connect
its line to a ground pad** (errata #27):

| Line | Button closed | Button open, or no pedal |
|---|---|---|
| `REV` | reverb off | reverb on (REVERB pot) |
| `TRM` | tremolo off | tremolo on (DEPTH pot) |
| `MRB` | **MRB on**: the middle gets 13 dB louder (a push button: only while it is pressed) | MRB off, flat |

- **The plug of the original pedal**, after the [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf) of the V1031 and V1032 (errata #68):

  | Pin of the DIN plug | Button | Goes to |
  |---|---|---|
  | 1 | tremolo | `TRM` |
  | 3 | reverb | `REV` |
  | 4 | MRB | `MRB` |
  | 6 | common | `G`, one of the three is enough |

  The numbers are moulded into most plugs. **Check it with an ohmmeter before you solder:** press one button after the other and
  note which pins close. The buttons for reverb and tremolo stay where you push them; the one for MRB closes while you press it.
- `REV` carries the reverb signal: screened cable from the board to the socket, the screen on `G`. The pedal's own cable
  should be screened as well. `TRM` and `MRB` carry DC only.
- MRB without a pedal: a switch or a link between the third and fourth pad of `FS1` (`MRB` and the `G` beside it).

### Reverb tank

`IN` and `OUT` are the tank's own names: `IN` goes to its INPUT socket, `OUT` comes from its OUTPUT socket.

- Input cable: core to `IN`, screen to the `G` beside it. Output cable: core to `OUT`, screen to the last `G`.
  **Solder both screens, on both boards.**
- The first `G` goes to ground through `R_tg` (10 Ω). That keeps the two screens from closing a loop through the metal
  of the tank (rule 6): do not bridge it.
- Run the two cables together, away from the transformer.
- **Check:** `IN` to the `G` beside it, tank connected: about 200 Ω. Far less: the wrong type of tank
  ([docs/08](08-verified-bom.md)). Open: the cable, or the tank.

### Transformer and `JP_BR` (errata #26)

- **Secondary with a centre tap** (the original, or two 24 V windings in series): ends to `AC`, tap to `CT`,
  **`JP_BR` open**.
- **One 24 V winding without a tap** (or two in parallel): ends to `AC`, `CT` empty, **a wire link in `JP_BR`**.

Never the tap and the link together: each half of the winding would be shorted through a diode of the bridge. With
`JP_BR` open, one of its pads and the minus pin of `BR1` swing to −35 V. That is normal; keep the probe away from them.

### Loudspeaker

Both wires to `LS1`. The original has 4 Ω; one of 8 Ω works as well and gets 9 W instead of 13. Connect it, or the load resistor,
before you switch on.

**Leave the socket AUXILIARY SPEAKER at the back unwired,** or use it instead of the built-in loudspeaker, never together with it. In the
original both are in parallel, and that would be 2 Ω: too little for the LM1875. (Only two of 8 Ω may play together.)

The board mutes itself while it is switched on and off, also after a short power cut (errata #66). A relay module in front
of the loudspeaker is not needed.

### MRB inductor

It does not fit on the board. Mount it beside the board, away from the transformer, with two short twisted wires to
the two pads of `L1`.

## Star grounding

Errata #32 and #43. The board has separate ground nets:

| Net | What is on it |
|---|---|
| `PGND`, power ground | centre tap `CT`, `C_main` minus, `R_bleed`, pin 3 and tab of the LM1875 with `C_byp1` and `C_byp2`, `C_zobel`, the clamp diode `D2`, two of the four capacitors at the bridge, the link `JP_BR` |
| `SPK_N`, loudspeaker return | `LS1` `-` |
| `GND`, signal ground | everything else: the two ground planes (first inner layer and underside) and the ground area on the component side |
| `TANK_G`, screen of the tank's input cable | `REV1`, first `G`; 10 Ω (`R_tg`) to `GND` |

Two links join them, and only these two:

- **`R_spk_rtn`** from the loudspeaker return to power ground. You solder it, on both boards: 1 mm copper wire in an
  insulating sleeve, because it crosses other copper (errata #65). It carries the whole loudspeaker current.
- **`R_gnd`** from the loudspeaker return to signal ground: this is the star. JLCPCB fits it on the SMD board; on the
  THT board it is a wire link too (0.6 mm wire).

So the charging pulses of the reservoir (0.8 A at rest, 3 A at full power) and the loudspeaker's current never flow in
the copper the preamp refers to. The calculated hum of the board alone is below 0.1 mV at the loudspeaker
(`kicad/reports/ground-*.md`).

- **Before the first power-up:** 0 Ω between `GND` and `PGND` (THT board: the `CT` pad). Without `R_spk_rtn` every rail
  reads about 0 V although the transformer is good.
- Do not add a ground link anywhere. One is the design.
- The mains earth goes to the chassis, never straight to the board.

## Ground loops — eight wiring rules

Errata #40 and #41. Every rule keeps a second ground path from appearing through the hardware or the wiring. What each
mistake costs is simulated in `kicad/reports/loops-*.md`; "bypassed" below means a preamp with the optional capacitors
`C_s1` and `C_s2` fitted.

1. **One chassis bond, and never none.** Metal input jacks *are* the bond: `J_CHS` stays empty. Insulated jacks: one
   wire from `J_CHS` (THT board: from the `GND` test point beside `+33V5`) to the earth stud. It is the protective
   earth of the strings: below 0.5 Ω from the earth pin of the plug to the sleeve of input 1.
2. **Insulate the tab of the LM1875** (pad and shoulder washer, [docs/05](05-thermal-placement.md)). It is pin 3, power
   ground. Bare on the chassis it bridges the star: more than ten times the hum when bypassed, and the loudspeaker's
   current comes back into the input within 10 dB of oscillation. Without the bypass you would hear nothing, so measure: tab to
   heatsink above 1 MΩ, **before** any wire joins board and chassis. Afterwards the meter reads 0 Ω either way. The
   tab of the LM317 is +17 V: it stands free and touches nothing.
3. **Centre tap of the transformer to the pad `CT` only**, never to a chassis lug: otherwise more than 10 mV of buzz,
   0.2 V and more when bypassed. The transformer's screen goes to the earth stud, never to the board.
4. **Loudspeaker: both wires to `LS1`.** If you add a loudspeaker jack it must be an insulated one: its sleeve is the
   star point, not chassis.
5. **Input jacks.** Metal jacks: ONE sleeve wire to the board; the panel joins the sleeves, and every further wire is a
   loop in series with the input. Insulated jacks: one sleeve wire each. Tip and sleeve always run together, in a
   screened cable.
6. **Reverb tank.** The 4FB2A1C joins the screens of both its cables, so they would close the largest loop in the
   amplifier. `R_tg` keeps it open: solder both screens, leave `R_tg` alone, run the cables together and away from
   the transformer.
7. **Pots and pedal.** Do not solder a pot lug to a pot case: the panel already holds the cases at chassis potential.
   Do not connect the pedal's `G` wires with the metal shell of the DIN socket.
8. **Mounting hardware** may be metal or nylon: neither outer face of the board has copper within 3.8 mm of the centre
   of a hole.

With all eight kept, less than 0.1 mV of hum remains at the loudspeaker with a typical LM1875, and about 3 mV with
one at the limit of its data sheet (calculated).

## Troubleshooting — no sound at all

Load or loudspeaker connected, black lead on a `GND` test point, 120 V mains (in brackets 108 to 132 V). All values are
simulated. Go down the table: the first line that is wrong is the one to repair. Before every repair: plug out, three
minutes, measure.

| Measure | Right | If not |
|---|---|---|
| all supply points | as below | **All about 0 V although the transformer is good: the ground link `R_spk_rtn` is missing** (THT board: or `R_gnd`). `PGND` then stands at [−32 V](../spice/results/full_amp.txt "fault.R_spk_rtn_missing.120V.PGND ="), and `C_main` holds 33 V all the same: measure from `+33V5` to `PGND` before you touch anything |
| `AC` pads to `CT`, meter on AC | 24.9 V (22 to 27) | mains fuse, power switch, transformer, its wires |
| `VRAW` | [33 V](../spice/results/full_amp.txt "dc.120V.VRAW =") (30 to 37) | **above 40 V: switch off at once**, `CT` and `AC` are exchanged or the transformer does not fit. Too low: `BR1`, a wire of `T1` |
| `+33V5` | the same as `VRAW` | 0 V: `F1` is open. Find the short behind it before you put in a new one |
| `VREG` | [30.7 V](../spice/results/full_amp.txt "dc.120V.VREG_IN ="), 2 to 3 V below `+33V5` | near 0 V: `VREG` or `+17V` is shorted. `R_27V` gets very hot until `F2` opens after about ten seconds. Nothing hot: `F2` has opened already, same cause. It recovers when it is cold |
| `+17V` | 17.0 V (16.4 to 17.7) | **above 18 V: switch off at once.** An open joint at pin 1 of `U1` or at `R_reg2` gives [28 V](../spice/results/full_amp.txt "fault.ADJ_open.120V.+17V =") |
| `VB_3`, `VB_R`, `VB_T` | 8.5 V | its two 4.7 kΩ resistors, or its 47 µF turned round |
| `Q1D`, `Q2D`, `QRD` | 8.5 to 14 V, typically [12 V](../spice/results/full_amp.txt "dc.120V.Q1D =") | "Trim" in [BRING-UP](../production/BRING-UP.md) |
| `TMK`, `BLEND`, `PA_IN` | 8.5 V | `TMK`: `IC3`. `BLEND`: `IC1`. `PA_IN`: `IC2`. Turned round, bad contact in the socket, a joint |
| `PA_B` | half of `VREG`, 15.7 V | `R_bias1`, `R_bias2`, `R_unmute`, `C_bref`. Far too low: the mains detector pulls it down. The + leg of `C_det` must have 22 V: `D_det`, `R_det1`, `C_det`, `D_ref` |
| `PA_OUT` | a little above half of `+33V5`: 17.2 V, within 1 V | `IC_PA`, `R_fb`, `C_gain`, a joint |
| `SPK` | 0 V | [12 V](../spice/results/full_amp.txt "fault.C_out_short.120V.loudspeaker =") DC, loud hum, a cone that stands out: `C_out` is shorted. **Switch off at once**, no fuse opens in time |

Without a loudspeaker or load `SPK` starts near 6 V and needs ten seconds to fall. That is normal.

**All voltages right and still no sound:** put the test tone from [BRING-UP](../production/BRING-UP.md) on input 1 and
follow it from point to point. The levels are in the table there.

| It is there at | but not at | Look at |
|---|---|---|
| the plug | `Q1D` | the lugs of the jacks (next section), `C_in_pre`, `R_rf1`, `Q1` |
| `Q1D` | `Q2D` | `C_cpl12`, `Q2` |
| `Q2D` | `TMK` (a quarter of `PRE` is right) | `C_cpl_out`, `IC3`, the wires of BASS and TREBLE |
| `TMK` | `TONE` | `IC3`, `C_tout`, VOLUME and its three wires |
| `TONE` | `BLEND` | `C_drymix`, `R_drymix`, `IC1` |
| `BLEND` | `TREM` | `R_trem1`, `C_dc_blk`, `VTL1` |
| `TREM` | `PA_IN` (half of `TREM` is right) | `C_obuf_in`, `R_rf3`, `IC2` |
| `PA_IN` | `PA_OUT` | `C_in_pa`, `R_lp`, `IC_PA`. Or the mute is closed: the collector of `Q_unmute` (SMD: its single pin) must be at 0 V, else `Q_unmute`, `R_unmute`, `R_bias2`. At 0 V: `Q_mute` |
| `PA_OUT` | the loudspeaker | `C_out`, the wires of `LS1` |

## Troubleshooting — wiring mistakes

| What you notice | Cause |
|---|---|
| a guitar in one input is silent | tip lug and switch lug of that jack exchanged: from the tip of a cable plugged into it to `J_IN1` `T` there must be 0 Ω |
| with nothing plugged in the amplifier hums | the chain of switch lugs is not closed (`J_IN1` `T` to `S` must read 0 Ω), or the jacks have no switch contact |
| a control works backwards | `CCW` and `CW` of that pot exchanged |
| a control works only at one end | the wiper is not on `W` |
| MID CUT does nothing | the two outer lugs are used instead of the middle one and one outer one |
| no tremolo, `LFO` stands still, at 8.5 V or at another voltage between about 3 and 14 V | a gang of SPEED is not connected: at 8.5 V the one on `POT_SPD_A`, otherwise the one on `POT_SPD_B` |
| SPEED changes the speed only a little, and the tremolo stops towards one end | one of its gangs is the other way round |
| no tremolo, `LFO` wanders between 5.6 and 11.4 V | the pedal holds `TRM` to `G`, DEPTH is at 0, or the LED in `VTL1` is turned round (errata #56) |
| no reverb, signal at `TK_IN`, none at `TK_OUT` | the two tank cables exchanged, a broken cable, or the wrong type of tank |
| no reverb, signal at `QRD` | the pedal holds `REV` to `G`, or a wire of the REVERB pot |
| the middle is far too loud and nasal, all the time | MRB is on: `MRB` is connected to `G` |
| the MRB button does nothing | the test point `MRB` must fall from 17 to 0.8 V. If it does not: the pedal, its plug, `R_mrb_fs`. If it does: `L1` or one of its wires is open, or `Q_mrb`, `D_mrb` |
| the volume drops when something is plugged into jack 3 | the jack is wired to `J_IN3` `T`: that is a tap, not an input |
| the sound is a little quieter in the first minute after switching on | no fault: 1 to 3 dB, until `C_dpt` and `C_drv` are charged |

## Troubleshooting — hum or buzz

| What you hear | Likely cause | What to do |
|---|---|---|
| **a tingle from the strings or the panel** | the protective earth is broken, or insulation has failed | **plug out at once.** Do not use the amplifier until the [mains side](#test-it-before-the-board-is-connected) and the bond have passed their tests |
| hum that gets louder when you touch the strings, or changes when you touch a jack, a pot or the pedal's cable | no chassis bond, or two | plug out, then the bond first: below 0.5 Ω from the earth pin to the sleeve of input 1. Then rules 1 to 7 |
| steady hum, low (60 Hz) | a ground loop, or the guitar | unplug the guitar. If it stays: the eight rules. The tank and the input wiring away from the transformer |
| harsh buzz (120 Hz) | the charging pulses run through signal ground | rule 3: is the centre tap on `CT` only? Then `C_main` |
| it follows VOLUME | it comes in before the volume control | screened cable to the jacks, rule 5 |
| only with REVERB turned up | the tank picks it up | rule 6; move or turn the tank |
| it is there with VOLUME and REVERB at 0 | the supply, or a second ground link | rules 2, 3 and 4; `C_main`, `C_filt1`, `C_bref`. Up to 3 mV at the loudspeaker is normal for an LM1875 at the limit of its data sheet |
| a throb in the rhythm of the tremolo | wires of SPEED or DEPTH beside signal wires | separate them |
| a thump when the tremolo is switched on, a click from MID CUT | an open joint at the resistor that keeps a capacitor at its resting voltage | `R_tb` for the tremolo, `R_midb` for MID CUT (errata #38, #39) |

## Troubleshooting — oscillation, bangs, burnt parts

| What you notice | Likely cause | What to do |
|---|---|---|
| a squeal, or an LM1875 that gets hot without a signal | the LM1875 oscillates | `R_zobel`, `C_zobel`, `C_byp1` and their joints. Loudspeaker wires away from the input wiring. **Never a capacitor across `R_fb`**: it makes it worse (errata #35) |
| slow put-put ("motorboating") | feedback through the supply of the small stages | `C_pre`, `C_reg_out1`, `C_vb3`, `C_vbr`, `C_vbt`, `C_bref`: joints and polarity |
| `R_zobel` is burnt | `C_zobel` is shorted; the resistor is made to open like a fuse | replace both. The amplifier may still play without them, but the LM1875 is no longer kept from oscillating |
| a soft thump when it is switched on or off | normal: below 2 V as a rule, 4 V at most | nothing |
| a loud bang when it is switched on, or on again after some seconds | the mute or the mains detector does not work (errata #66) | direction and joints of `Q_mute`, `Q_unmute`, `R_mute`, `R_unmute`, `C_foot`, `R_foot`, `D_ref`, `D_det`, `C_det` |
