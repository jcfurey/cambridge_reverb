# Vox Cambridge Reverb — Part 4: Having the boards made at JLCPCB

> **To order, follow [`production/smd/README.md`](../production/smd/README.md)** (board assembled by JLCPCB) or
> [`production/tht/README.md`](../production/tht/README.md) (bare board, everything soldered by hand). They are written together with the
> Gerber files and hold the only list of order settings. What you do before paying: [`production/CHECKLIST.md`](../production/CHECKLIST.md).
>
> This part is the background: why the settings are what they are, what the assembly costs, and the rules that the boards are drawn to.
> The limits are typed in `../kicad/gen/`, KiCad checks them, and the result is in `../kicad/reports/`.

## The two boards

| | SMD board (the one to order) | THT board |
|---|---|---|
| Files | `production/smd/` | `production/tht/` |
| Size | 170 × 105 mm | 190 × 115 mm |
| Mounting holes | four of 3.2 mm, 5 mm in from the edges: 160 × 95 mm | the same: 180 × 105 mm |
| Parts placed by JLCPCB | all SMD parts, on the top side | none |
| You solder | the leaded parts, one wire link, the wires | everything |

Do not expect the holes of the original board to match: nobody has measured the original or the chassis yet ([docs/07](07-chassis-measurement.md)).

**Other sizes.** Larger is possible, smaller only by a few millimetres; which sizes hold the parts and how to change them:
[`kicad/PCB-NOTES.md`](../kicad/PCB-NOTES.md#size-and-mounting-holes).

## Why these settings

| Setting | Reason |
|---|---|
| 4 layers | two signal layers, each 0.21 mm from a ground plane of its own (errata #24, #31) |
| Stack-up **JLC04161H-7628** | the rules for the ground planes and for the distance between tracks are made for its 0.21 mm of insulation. 0.035 mm copper outside, 0.015 mm inside, 1.6 mm in all; JLCPCB's default |
| Inner copper 0.5 oz | belongs to this stack-up. With 1 oz inside JLCPCB uses another one |
| Outer copper 1 oz | enough: the paths of the loudspeaker current and of the charging pulses are calculated on the finished copper (`../kicad/reports/loops-smd.md`) |
| Lead-free HASL | about $5.50 more for five boards than the preset, "HASL(with lead)". Solders well by hand, and there is no lead on a board that you handle |
| Vias plugged | with four layers JLCPCB does this in place of tenting, at no extra charge. A via under solder mask cannot take solder from the pad beside it, filled or not: JLCPCB fills only holes up to 0.5 mm that are at least 0.35 mm from a pad |
| Remove Mark | JLCPCB's production number would stand somewhere on the silkscreen. The text JLCJLCJLCJLC, which used to say where, ended in May 2026 and is on neither board |
| Confirm Production file, Confirm Parts Placement, both with "Do not confirm automatically" | they stop the order until you have looked. With "Yes" alone JLCPCB goes on by itself: 48 hours after the production file is ready, 72 hours after the placement file is ready. The first costs $1.05, the second $0.45 |

No impedance control, no blind or buried vias, no slots, no edge plating.

## What it costs

A 4-layer board above 100 × 100 mm is priced by area. Five bare boards: about $35 to 60, an estimate; the quote decides.

The assembly is priced by **solder joints** and by **types of part**, not by area. JLCPCB's price table, read on 23 December 2026: setup $8.18, stencil $1.53,
$0.0016 per joint, and **$3.07 per order for every type of "extended" part**. "Basic" and "preferred" parts have no such fee on Economic PCBA.

| SMD board, rounded to the dollar | 2 assembled | 5 assembled | 10 assembled |
|---|---:|---:|---:|
| Fees, with the $0.45 for Confirm Parts Placement | $23 | $25 | $27 |
| Parts, with JLCPCB's smallest quantities and what the machine loses | $12 | $23 | $38 |
| **Together** | **$35** | **$47** | **$65** |

Not included: the bare boards, shipping, import fees (for an address in the USA JLCPCB collects them in advance), and the parts that you buy and solder
yourself. `python3 kicad/gen/jlc_cost.py --boards 2` works it out to the cent, from the prices in `kicad/gen/jlc_snapshot.json`; `jlc_parts.py --check` asks
JLCPCB whether every number is still the right part, and how many are in stock.

JLCPCB makes at least five boards but assembles as few as two of them. For a circuit that nobody has built yet two are enough to begin with. The other
three may come back with tin on their pads.

What moves the sum is the number of extended types. Four are left, and there is a reason for each: the JFETs MMBF5457 and MMBFJ113, which are in no
other class, and the 22 nF and 100 nF capacitors in C0G. Basic parts of the same value are X7R: their capacitance changes with the voltage, and next to a
loudspeaker they work as microphones. In the signal path that is worth $6.14.

**Economic PCBA** has limits that this board keeps: 2 to 50 pieces, 2, 4 or 6 layers, 0.8 to 1.6 mm thick, parts on one side only, standard stack-ups.
JLCPCB adds the tooling holes itself, two or three unplated ones of 1.15 mm near the corners. Three fiducials for the camera are on the board.

**The placement file.** The angles of the parts were worked out from JLCPCB's own library drawings and are checked again by `verify.py`. The boards are
assembled from a picture that JLCPCB's engineers make after the order, not from the preview before it: look at that one (`production/smd/README.md`,
"After you have paid").

## Design rules

"JLCPCB" is their capability table (jlcpcb.com/capabilities/pcb-capabilities; more than two layers, 1 oz outside), read in November 2026. "Boards" is what both KiCad projects
demand; `kicad/gen/verify.py` fails if a value drops below JLCPCB's.

| Rule | Boards | JLCPCB | Remark |
|------|-------|------------|-------|
| Track width / spacing | 0.25 / 0.20 mm; narrowest track used: 0.30 mm | 0.09 / 0.09 mm | nothing here needs finer |
| Via, hole / diameter | 0.3 / 0.6 mm; smallest used: 0.4 / 0.8 mm | 0.15 / 0.25 mm; a hole under 0.3 mm or a via under 0.45 mm costs extra | no surcharge |
| Hole of a pad | 0.3 mm; smallest used: 0.8 mm | 0.15 mm; tolerance +0.13 / −0.08 mm | every hole is checked against the thickest lead that goes into it, at the lower tolerance |
| Copper ring round a hole | 0.20 mm; smallest used: 0.30 mm at a pad, 0.20 mm at a via | 0.20 mm recommended, 0.15 mm minimum | |
| Hole to hole | 0.5 mm | 0.45 mm (pads), 0.2 mm (vias) | |
| **Hole to copper** | **0.35 mm** | 0.35 mm recommended, 0.28 mm minimum; 0.3 mm on inner layers | sets the size of every opening in the ground planes |
| **Copper to board edge** | **0.5 mm**, all layers; tracks about 2 mm | 0.2 mm from a milled edge, and the edge itself is ± 0.2 mm; 0.4 mm from a V-cut | copper never reaches the edge, even with added rails |
| Mounting holes | 3.2 mm, unplated; copper on the outer layers starts 3.8 mm from the centre | 0.5 mm or larger; tracks 0.2 mm away | a 7 mm washer touches no ground copper (errata #40) |
| Fuse clips of `F1` | no foreign copper on the component side under their metal base or within 0.3 mm of it | – | the clips are live, and solder mask is no insulation (errata #65) |
| Bridge of solder mask | 0.10 mm | 0.10 mm (green) | |
| Silkscreen | strokes 0.15 mm, letters 1.0 mm high, text 0.15 mm away from every pad | the same | |
| Fiducials (SMD) | 1 mm copper, at least 4 mm from the edge | 1 mm, 3.85 mm from the edge | |

How wide a track is and how far it stays from others depends on what it carries. Those rules are our own, five net classes and six extra rules:
[`kicad/PCB-NOTES.md`](../kicad/PCB-NOTES.md#net-classes). The ground planes and the star are described there too.

**Pads for the wires.** Controls, jacks, tank and pedal: 2.0 mm with a 1.2 mm hole, 2.54 mm apart. Transformer, loudspeaker and chassis bond: 3.0 mm with a
1.5 mm hole, 5.08 mm apart. What is printed beside them, and which wire goes where: [docs/03](03-wiring-harness.md#pads).

## Making the files again

`kicad/gen/build.sh smd` (or `tht`) draws, routes, checks and exports the board, with everything in `production/`. It takes about ten
minutes, and up to an hour when the first try is not good enough and it routes again. With `--no-route` behind it the board stays as it is and only the
files are made and checked again, in a few minutes.

There is no need to export Gerber files by hand. If you do so for another purpose, use the ignored folder `kicad/gerbers/`, not `production/`.
