# Vox Cambridge Reverb — Part 5: Thermal, Placement & Assembly

> Reconstructed document — see `PROVENANCE.md`. Brought in line with the finished boards in December 2026.
> Temperatures are simulated, or calculated from data sheets; nothing has been measured.

## Thermal — bottom line

- **The LM1875 (`IC_PA`) needs a heatsink.** 2.5 K/W is recommended, up to 4 K/W is enough. (K/W, in many catalogues
  °C/W, says how many degrees the heatsink gets warmer for each watt. The smaller number is the better heatsink.) The
  chip is always **insulated** from it: its tab is pin 3, power ground (`PGND`).
- **Never run it without the heatsink**, not even for a moment and without a signal. The data sheet forbids it, and at
  rest the chip already turns [2.0 W](../spice/results/full_amp.txt "idle.120V.LM1875_power =") into heat.
- **The LM317 (`U1`) needs none.** It turns [0.3 W](../spice/results/full_amp.txt "idle.120V.LM317_power =") into heat and
  gets at most about 20 K warmer than the air. It stands free, inside the board. Its tab carries +17 V and must touch nothing.

## The heatsink of the LM1875

The property counts, not the type:

- **a flat back.** Fins, if there are any, on the other side only. An H-shaped heatsink with fins on both sides does
  not fit: half of it would stand in the board;
- **4 K/W or better at 10 W**, in the position it will have;
- it stands **outside the board edge** and is fixed **to the chassis**.

The parts list (`HS_LM1875`) names one that fits: Wakefield-Vette 641K, 105 mm wide, 76 mm tall, 25 mm deep, about
2.7 K/W at 10 W of heat. A strip 34 mm wide in the middle of it has no fins: that is where the screw
goes.

An aluminium angle, or the bracket that carried the original output transistors, may do as well. As a rule of thumb an
upright plate of 3 mm aluminium needs about 14 × 14 cm for 4 K/W. The sheet steel of the chassis alone is not enough:
steel conducts heat badly. The test for a home-made one: after ten loud minutes the metal beside the tab should be at
most 30 K warmer than the air (calculated for 4 K/W). If it gets hotter it is too small.

### Where it stands

Seen on the component side, wiring edge towards you. The LM1875 is at the far edge, tab outwards.

| | SMD board | THT board |
|---|---|---|
| middle of the tab, from the left edge of the board | 118 mm | 135 mm |
| back of the tab | half a millimetre outside the board edge | the same |
| hole in the tab (3.8 mm) | 18 mm above the surface of the board; on 10 mm standoffs 29.5 to 31.3 mm above the chassis floor | the same |
| a 641K, centred on the tab, stands from | 65 to 170 mm: as far as the right-hand edge | 82 to 187 mm |
| depth it needs beyond the board edge | 26 mm | 26 mm |

Whether your chassis has that room is the first thing to measure: [docs/07](07-chassis-measurement.md). Do not drill
by this table: the hole is marked through the tab, as described next.

### Screw first, solder last

The five thin leads of the LM1875 must not carry the heatsink, and nothing may pull at them: board and loudspeaker stand
in the same box, and shaking breaks leads and solder joints. So the heatsink is fastened to the chassis first, then the
IC is screwed to it, and only then soldered. Its leads come bent into two rows; leave them as they are.

Steps 1 to 3 belong to the empty chassis, before the mains side is built ([order of work](#order-of-work)).

1. Screw a bare board on its four standoffs into its place in the chassis.
2. Put the LM1875 loosely into its holes. Stand the heatsink upright behind the edge of the board, fins vertical, flat
   back against the tab.
3. Mark the hole of the tab on the heatsink, and the holes for the two angle brackets (`HS_FIX`) on the chassis. **Take
   the IC and the board out before you drill.** The hole for the tab is 3.2 mm. Deburr both sides: a burr cuts through
   the insulation. Then take out every chip of metal.
4. When the tested board stands in its place ([BRING-UP](../production/BRING-UP.md), step 7), put the LM1875 into its
   holes again and fasten the heatsink to the chassis with the brackets. The 641K has an open slot in each corner for
   that.
5. Screw the IC to the heatsink with the kit `KIT_LM1875`, in this order: screw head, heatsink, silicone pad, tab, shoulder
   washer in the hole of the tab, washer, nut. The head belongs on the side of the heatsink: `C_out` stands about 23 mm in
   front of the tab and leaves no room for a screwdriver. The shoulder washer keeps the screw away from the tab. The pad
   takes the place of the mica that is named on the board and gets no grease. A mica washer needs thermal grease on both
   sides.
6. **Ohmmeter: tab to a scratched, bare spot of the heatsink above 1 MΩ.** If not, look for a burr or a shoulder washer
   that sits crooked.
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

| Heatsink | Loud music, 4 W on average | The worst sine, 10 W, for ever |
|---|---|---|
| **2.5 K/W** | 49 / 64 / 79 °C | [86](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=10 W ... C=") / [101](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=2.5 K/W heat=10 W ... C=86 /") / 116 °C |
| 4 K/W | 55 / 70 / 85 °C | 101 / [116](../spice/results/tran_thermal_lm1875.txt "steady tab=mica sink=4 K/W heat=10 W ... C=101 /") / 131 °C |

- The 10 W of the right-hand column are heat, not sound. They need three things at once: 132 V mains, a steady tone at
  about half output, and a loudspeaker whose voice coil is still cold. Once the coil is warm it is about 9 W. At 120 V it
  is [8.3 W](../spice/results/full_amp.txt "power.120V.LM1875_dissipation_worst_loudspeaker =") at most, into a resistor
  of 8 Ω [7.1 W](../spice/results/full_amp.txt "power.120V.LM1875_dissipation_worst ="): a loudspeaker has less than 8 Ω
  at some frequencies.
- With more than 6 K/W a long loud note can switch the chip off.
- The maker of the kit gives no figure for its silicone pad. Greased mica has 1.6 K/W. A pad of 4 K/W would add 24 K to
  the right-hand column: still below the limit with 4 K/W in 40 °C air. If your heatsink is no better than that and the
  amplifier stands in a hot place, take mica and grease.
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
