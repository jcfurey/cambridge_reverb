# Vox Cambridge Reverb — Part 10: KiCad Project Files

> Reconstructed document — see `PROVENANCE.md`. The project files of the first design were a zip that was not kept;
> only a description of them was recovered. The project was then built anew, and it stands in `../kicad/`.

| You want to | Go to |
|---|---|
| open, check, rebuild or change the project | `../kicad/README.md` |
| read the schematic, or do something in KiCad's windows | `../kicad/SCHEMATIC-BUILD.md` |
| know the boards | `../kicad/PCB-NOTES.md` |

Numbers of parts and nets: `../kicad/SCHEMATIC-BUILD.md`.

## What was described, and what is there now

| | First design, as described | Today |
|---|---|---|
| Schematic | 8 pages along the signal: power supply, preamp, tone stack, reverb, tremolo, MRB, power amplifier, switching | the same 8 pages and an overview, one set for each board |
| Source | drawn in KiCad | written by a script, `../kicad/gen/gen_kicad.py` |
| Board | one, two layers | two, four layers each: `smd`, assembled by JLCPCB, and `tht`, soldered by hand |
| Net classes | Default, Power 1.5 mm, HighCurrent 2.5 mm | five: `../kicad/PCB-NOTES.md`, "Net classes" |
| Design rules | those of JLCPCB | the same, and six rules of our own in `cambridge_reverb.kicad_dru` |
| Own symbols | vactrol, reverb tank, 6-pin footswitch connector | the same three, and a library that the script writes for all other parts |
| Own footprints | vactrol, LM1875, bridge, coil, wire pads, test point | table in `../kicad/README.md` |

## Rebuilding

Tools and the whole procedure: `../kicad/README.md`. In short, from the top folder of the repository:

- Everything, one board after the other: `kicad/gen/build.sh smd`, `kicad/gen/build.sh tht`.
- Only the drawings: `python3 kicad/gen/gen_kicad.py --profile smd`, the same with `--profile tht`; the Class-A study:
  `python3 kicad/gen/gen_classa.py`.

Do not build from `../kicad/netlist-notes.txt`. It holds the recovered notes of the first design and is kept as
history.
