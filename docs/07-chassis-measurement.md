# Vox Cambridge Reverb — Part 7: Chassis Measurement & PCB Sizing

> Reconstructed document — see `PROVENANCE.md`. The board sizes are those of the finished boards (December 2026). The
> chassis has not been measured yet: its inner sizes and the hole pattern of the original board are unknown.

> **Before you reach into the chassis:** pull the plug, empty the big filter capacitor, measure below 1 V. The three
> steps are at the top of [docs/03](03-wiring-harness.md#every-time-before-you-touch-anything-inside). The power switch
> alone is not enough.

**Measure first, order second.** There are no published dimensions for this chassis, and stamped-steel chassis of the
1960s differ from one to the next.

## What the board needs

| | SMD board (the one to order) | THT board |
|---|---|---|
| Outline | 170 × 105 mm | 190 × 115 mm |
| Four holes, 3.2 mm for M3, 5 mm in from the edges | a rectangle of 160 × 95 mm | 180 × 105 mm |
| Below the board | standoffs of 10 mm (`STANDOFF` on the parts list) | the same |
| Above the board | 42 mm: `C_main`. That is 54 mm above the chassis floor, plus some air | the same |
| Heatsink, outside the edge opposite the wiring edge | 34 mm deep, 185 mm wide, 86 mm high with the air below it: the one on the parts list. Smaller ones: [docs/05](05-thermal-placement.md#the-heatsink-of-the-lm1875) | the same |
| Beyond the wiring edge | 10 to 15 mm for the wires; a little at the left edge as well, for the input cables | 10 to 15 mm for the wires |
| **All together, about** | **185 × 155 mm** | **190 × 165 mm** |
| Beside it | a new transformer AS-0524 is 100 mm across and 38 mm high; the inductor of the MRB | the same |

Which edge is which: sketch in [docs/03](03-wiring-harness.md#where-the-wires-go).

## The measuring sheet

| Measure | Yours | Compare with |
|---|---|---|
| free floor of the chassis, length × width, without transformer, jacks and brackets | | the table above |
| height from the floor to the lowest thing above the board: panel, pots, jacks, lid | | 60 mm over the board, 95 mm where the heatsink stands (70 mm for a piece of 2 inches) |
| which side of the chassis is free for the heatsink, is there air, and will its fins run up and down when the amplifier stands in its place | | [docs/05](05-thermal-placement.md) |
| the original board's mounting holes: x and y of each, from one corner | | 160 × 95 mm / 180 × 105 mm |
| hole of the line-reverse switch | | 6.4 mm for the new MID CUT switch |
| hole of the fuse holder | | 13 mm for a new one ([docs/03](03-wiring-harness.md#fuse-and-cord-entry-two-ways-your-choice), way B) |
| hole of the cord entry | | a strain relief for a three-core cord |
| holes and shafts of the six pots, and the holes in the knobs | | the new pots: 7.5 mm hole (SPEED 7 mm), 6 mm shaft. For knobs with a 1/4 inch hole: [docs/08](08-verified-bom.md) |
| input jacks: metal or insulated from the panel | | decides about `J_CHS`, [docs/03](03-wiring-harness.md#ground-loops--eight-wiring-rules) rule 1 |

**Then try it with paper**, before you order. Print the assembly drawing and cut it out. It is enlarged to fill the
page, so it has to be scaled down again:

| Drawing | Print at | The outline must then measure |
|---|---|---|
| [`cambridge_reverb_smd-assembly.pdf`](../production/smd/cambridge_reverb_smd-assembly.pdf) (drawn 1.6 : 1) | 62.5 % | 170 × 105 mm |
| [`cambridge_reverb_tht-assembly.pdf`](../production/tht/cambridge_reverb_tht-assembly.pdf) (drawn 1.45 : 1) | 69 % | 190 × 115 mm |

Check it with a ruler: printers like to "fit to page". Put a strip of cardboard for the heatsink behind the edge with
`IC_PA`, and a piece 54 mm tall in the place of `C_main`. Try whether the panel, the pots and the lid clear them.

## Mounting

Do not expect the holes of the original board to fit. Two ways, your choice:

- **Drill four new holes** into the chassis floor, while the chassis is empty
  ([order of work](05-thermal-placement.md#order-of-work)). The template is a bare board; the paper drawing will do as well.
- **An adapter plate**, 2 to 3 mm thick, that screws to the old holes and carries the four standoffs. The chassis stays
  as it was; the board stands higher by the plate, and so does the heatsink's hole.

The hardware may be metal or nylon: there is no copper on the outer faces round the holes. The list has nylon standoffs,
10 mm. The heatsink is fixed to the chassis on its own ([docs/05](05-thermal-placement.md)); the board does not carry it.

## If it does not fit

- **Too long or too wide:** the size can be changed only a little. The SMD board cannot be narrower than 163 mm, the THT
  board not narrower than 190 mm; 155 × 90 mm is too small for both (errata #9). On which sizes the parts still fit is in
  [kicad/PCB-NOTES.md](../kicad/PCB-NOTES.md#size-and-mounting-holes). A new size must be routed and checked again.
- **The old holes must be used:** the script takes other hole positions as well, see the same section.
- **Too little room for the heatsink:** it is cut to the length you order, and the length becomes the height. 2 inches need 61 mm with
  the air below. The 641K needs only 26 mm of depth and 105 mm of width ([docs/05](05-thermal-placement.md#the-heatsink-of-the-lm1875)).
- **Too low for `C_main`:** it is the only part above 30 mm. A can of the same value (4700 µF, 50 V) may stand beside the
  board on the chassis, insulated, with two short thick wires to the pads of `C_main`. According to the first version of
  this page the original's big capacitor (about 5000 µF) stood on the chassis floor as well.
