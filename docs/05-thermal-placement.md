# Vox Cambridge Reverb — Part 5: Thermal, Placement & Assembly

> Reconstructed document — see `PROVENANCE.md`. Brought in line with the finished boards in December 2026.
> Temperatures are simulated, or calculated from data sheets; nothing has been measured.

## Thermal — bottom line

- **The LM1875 (`IC_PA`) needs a heatsink**, 2.5 K/W or better with the original loudspeaker of 4 Ω. With one of 8 Ω up to 4 K/W is enough. (K/W, in many catalogues
  °C/W, says how many degrees the heatsink gets warmer for each watt. The smaller number is the better heatsink.) The one
  on the parts list has about 1.7 K/W: that leaves a margin. The chip is always **insulated** from it: its tab is pin 3,
  power ground (`PGND`).
- **Never run it without the heatsink**, not even for a moment and without a signal. The data sheet forbids it, and at
  rest the chip already turns [2.0 W](../spice/results/full_amp.txt "idle.120V.LM1875_power =") into heat.
- **The LM317 (`U1`) needs none.** It turns [0.3 W](../spice/results/full_amp.txt "idle.120V.LM317_power =") into heat and
  gets at most about 20 K warmer than the air. It stands free, inside the board. Its tab carries +17 V and must touch nothing.

## The heatsink of the LM1875

The property counts, not the type:

- **a flat back.** Fins, if there are any, on the other side only. An H-shaped heatsink with fins on both sides does
  not fit: half of it would stand in the board;
- **2.5 K/W or better at 13 to 16 W**, in the position it will have (with a loudspeaker of 8 Ω: 4 K/W at 10 W);
- **its fins run up and down** when the amplifier stands in its place, because the warm air has to rise between them;
- it stands **outside the board edge** and is fixed **to the chassis**.

The parts list (`HS_LM1875`) names one that is larger than it must be, so that the chip stays cooler: 3 inches of the
[7.280 inch profile of HeatsinkUSA](https://www.heatsinkusa.com/7-280-wide-extruded-aluminum-heatsink/), 185 mm wide,
76 mm tall, 33 mm deep, 0.5 kg. It comes as bare aluminium. **Paint the fins matt black**, one thin coat from a spray can,
and keep the flat back free of paint: black metal gives off more heat.

It is cut to the length you order, and the length becomes the height. Each of these is good enough for 4 Ω:

| Length (both are 33 mm deep) | 7.280 inch profile, 185 mm wide: black / bare | 8.460 inch profile, 215 mm wide: black / bare |
|---|---|---|
| 2 in, 51 mm | 2.1 / 2.4 K/W | 1.9 / 2.2 K/W |
| 2.5 in, 64 mm | 1.9 / 2.2 K/W | 1.7 / 2.0 K/W |
| **3 in, 76 mm** | **1.7 / 2.0 K/W** | 1.6 / 1.8 K/W |
| 4 in, 102 mm | 1.5 / 1.8 K/W | 1.4 / 1.6 K/W |

These figures are calculated for 13.4 W of heat, right behind the chip ([Part 6c](06c-noise-hum-crosstalk-thermal.md) says how).
The seller's own figure for 3 inches is about 1.3 K/W. The same calculation gives that for a bare one 40 K above the air. Here it
gets only about 20 K above it, and the cooler a heatsink is, the less heat it gives off for each degree.

Two others:

- **Less deep:** Wakefield-Vette 641K (Digi-Key 345-1053-ND), 105 mm wide, 76 mm tall, 25 mm deep, about 2.7 K/W at 10 W of
  heat and 2.4 K/W at 16 W. It is the smallest that will do for 4 Ω. A strip 34 mm wide in its middle has no fins: that is
  where the screw goes.
- **Outside the USA:** Fischer Elektronik SK 85/75 SA, 160 mm wide, 75 mm tall, 40 mm deep, black, about 1.7 K/W. No screw's
  head fits between its fins. Cut a thread M3 into its 10 mm base instead, and put the screw in from the side of the chip,
  with a short hexagon key.

An aluminium angle, or the bracket that carried the original output transistors, may do as well. As a rule of thumb an
upright plate of 3 mm aluminium needs about 21 × 21 cm for 2.5 K/W and 14 × 14 cm for 4 K/W. The sheet steel of the chassis alone is not enough:
steel conducts heat badly. The test for a home-made one: after half an hour of loud playing the metal beside the tab should
be at most 30 K warmer than the air (calculated for 2.5 K/W with 4 Ω, 4 K/W with 8 Ω). If it gets hotter it is too small.
Ten minutes are not enough for this test: a large heatsink is only half warm by then.

### Where it stands

Seen on the component side, wiring edge towards you. The LM1875 is at the far edge, tab outwards.

| | SMD board | THT board |
|---|---|---|
| middle of the tab, from the left edge of the board | 118 mm | 135 mm |
| back of the tab | half a millimetre outside the board edge | the same |
| hole in the tab (3.8 mm) | 18 mm above the surface of the board; on 10 mm standoffs 29.5 to 31.3 mm above the chassis floor | the same |
| the heatsink on the parts list, 185 mm wide, may stand anywhere between | −15 to 170 mm and 25 to 210 mm | 5 to 190 mm and 42 to 227 mm |
| depth it needs beyond the board edge | 34 mm | the same |
| height it needs above the chassis floor | 86 mm: 10 mm of air, then 76 mm | the same |

The chip need not sit in the middle of it: 40 mm to one side costs less than 1 K. **The air must get in below the fins and
out above them:** leave 10 mm below, and nothing close above.

Whether your chassis has that room is the first thing to measure: [docs/07](07-chassis-measurement.md). If it is low, take
the piece of 2 inches: with the air below it is 61 mm high, hardly more than the board needs itself. Do not drill
by this table: the hole is marked through the tab, as described next.

### Screw first, solder last

The five thin leads of the LM1875 must not carry the heatsink, and nothing may pull at them: board and loudspeaker stand
in the same box, and shaking breaks leads and solder joints. So the heatsink is fastened to the chassis first, then the
IC is screwed to it, and only then soldered. Its leads come bent into two rows; leave them as they are.

Steps 1 to 3 belong to the empty chassis, before the mains side is built ([order of work](#order-of-work)).

1. Screw a bare board on its four standoffs into its place in the chassis.
2. Put the LM1875 loosely into its holes. Stand the heatsink on two strips 10 mm high behind the edge of the board, fins
   vertical, flat back against the tab. **Slide it sideways until the hole of the tab lies midway between two fins:** the
   screw's head has to go in there.
3. Mark the hole of the tab on the heatsink. Hold the two angle brackets (`HS_FIX`) to its ends, against the outermost
   fins and close to the base, and mark their holes on the fins and on the chassis. **Take the IC and the board out
   before you drill.** The hole for the tab is 3.2 mm. Deburr both sides: a burr cuts through the insulation. Then take
   out every chip of metal, and paint the fins.
4. When the tested board stands in its place ([BRING-UP](../production/BRING-UP.md), step 7), put the LM1875 into its
   holes again and fasten the heatsink to the chassis with the brackets. The nuts sit between the outermost fin and the
   next one, so the screws must not be longer than 10 mm. (The 641K has an open slot in each corner instead.)
5. Screw the IC to the heatsink with the kit `KIT_LM1875`, in this order: screw head, heatsink, mica, tab, shoulder washer
   in the hole of the tab, flat washer, lock washer, nut. The mica gets a thin film of thermal grease on **both** sides: the plain
   white kind, none with metal in it. The head belongs on the side of the heatsink: `C_out` stands about 23 mm in
   front of the tab and leaves no room for a screwdriver. The shoulder washer keeps the screw away from the tab. **Take the
   longer screw (`SCR_LM1875`):** the kit's own, 12.7 mm, is enough for the 4.7 mm of the 641K's base, but not for 7.6 mm.
   The screwdriver has to reach down between the fins: its shaft may be 6 mm thick at most.
6. **Ohmmeter: tab to the bare metal of the heatsink above 1 MΩ** (scratch a spot if it is black there). If not, look for a
   burr or a shoulder washer that sits crooked.
7. Solder pins 1 and 5 from above. Take the screw out of the tab, lift the board out and solder all five pins from below.
   Put the board back, screw the tab on again, and repeat step 6 before any wire joins board and chassis.

To take the board out later, undo the screw of the tab as well as those of the standoffs. Every time the tab is
screwed on again, repeat step 6 **with the bond between board and chassis open**: take metal input jacks out of the
panel, or the wire from `J_CHS` off the earth stud. With the bond in place the meter reads 0 Ω, whether the insulation is
good or not. **Then close the bond again and measure it:** below 0.5 Ω from the earth pin of the plug to the sleeve of
input 1.

### How hot it gets

Temperature of the chip in air of 25 / 40 / 55 °C, tab on greased mica (simulated). Its limit is 150 °C; near 170 °C it
switches itself off.

| Heatsink | Loud music, 4 W on average | The worst sine into 8 Ω, 10 W | ... into 4 Ω at 120 V, 13.4 W | ... into 4 Ω at 132 V, 16.2 W |
|---|---|---|---|---|
| **1.7 K/W**, the parts list | [46](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=4 W ... C=") / 61 / 76 °C | [78](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=10 W ... C=") / [93](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=10 W ... C=78 /") / 108 °C | [96](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=13.4 W ... C=") / [111](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=13.4 W ... C=96 /") / 126 °C | [111](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=16.2 W ... C=") / 126 / [141](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=16.2 W ... C=110.9 / 125.9 /") °C |
| 2.5 K/W, the least for 4 Ω | 49 / 64 / 79 °C | [86](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=10 W ... C=") / [101](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=10 W ... C=86 /") / 116 °C | [107](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=13.4 W ... C=") / 122 / 137 °C | [124](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=16.2 W ... C=") / 139 / 154 °C |
| 4 K/W, the least for 8 Ω | 55 / 70 / 85 °C | 101 / [116](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=4 K/W heat=10 W ... C=101 /") / 131 °C | [127](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=4 K/W heat=13.4 W ... C=") / 142 / 157 °C | [148](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=4 K/W heat=16.2 W ... C=") / 163 / 178 °C |

- The watts are heat, not sound: a steady tone at about half output, for ever, and a loudspeaker whose voice coil is still cold. Once the
  coil is warm it is about a tenth less. The 10 W need 132 V mains; at 120 V it is
  [8.3 W](../spice/results/full_amp.txt "power.120V.LM1875_dissipation_worst_loudspeaker =") into 8 Ω and [13.4 W](../spice/results/full_amp.txt "power4.120V.LM1875_dissipation_worst_loudspeaker =") into 4 Ω.
- Loud music into 4 Ω makes about 6 W on average: [57](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=1.7 K/W heat=6 W ... C=") / 72 / 87 °C with 1.7 K/W, [62](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=6 W ... C=") / 77 / 92 °C with 2.5.
- If the chip gets too hot it switches itself off and comes back when it has cooled down. Nothing breaks, but the music stops.
- With the heatsink on the parts list the chip stays below its limit in every one of these cases. With more than 4 K/W (loudspeaker of 4 Ω) or 6 K/W (8 Ω)
  a long loud note can switch it off.
- **Do not leave out the grease.** With it the mica has 1.6 K/W. The kit 4880SG has a silicone pad instead, which needs no grease, but
  [its maker](https://www.farnell.com/datasheets/1794117.pdf) gives no figure for it. A pad of 4 K/W would add 24 K to the column for
  8 Ω, still below the limit, and 32 K to the next one: too much in warm air. Take it only with a loudspeaker of 8 Ω.
- Other heatsinks, and how all this was calculated: [Part 6c, section 5](06c-noise-hum-crosstalk-thermal.md).

## Component placement floor plan

Both boards follow one plan: the signal runs from left to right, the supply comes in at the lower right corner, and the
wires leave at the wiring edge. Which part stands where: [kicad/PCB-NOTES.md](../kicad/PCB-NOTES.md#where-the-parts-are).

By hand you keep two things free: the air around `U1`, and 5 to 10 mm between `R_27V` and the board.

## Order of work

The whole way, from the old amplifier to the first note, stands in the [README](../README.md#what-to-do-next). For this
part of the work:

1. **Settle the place of the board and of the heatsink before you order** ([docs/07](07-chassis-measurement.md)).
2. **Drill and file while the chassis is empty**, before the mains side is built: the holes for the board, for the
   brackets of the heatsink, for the transformer and for the earth stud, the opening for the inlet (way A) or the
   fuse holder (way B, [docs/03](03-wiring-harness.md#fuse-and-cord-entry-two-ways-your-choice)), and every hole in the
   panel that is too small for its new part. A bare board is the template.
3. **Take out every chip of metal**, with a brush and a magnet. A chip between two mains parts or under the board is a
   short circuit.
4. The supply and the small stages are tested on the bench. The LM1875 goes in when the board stands in the chassis
   ([BRING-UP](../production/BRING-UP.md), step 7).
