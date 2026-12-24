# production/

What you need to have the board made, to build it and to bring it to life.

| File | What it is |
|---|---|
| [`CHECKLIST.md`](CHECKLIST.md) | what to check before you pay, when the parcels arrive, and before the first power-up |
| [`BRING-UP.md`](BRING-UP.md) | the first tests, from the bare board to the loudspeaker, with the reading at every test point |
| [`smd/`](smd/README.md) | order package of the board that JLCPCB assembles: **the one to order** |
| [`tht/`](tht/README.md) | package of the larger board on which every part is soldered by hand |

Every file in `smd/` and `tht/` is written by the scripts `fab_jlcpcb.py` and `gen_bom.py` when you run `kicad/gen/build.sh smd` or `tht`, and
`verify.py` compares it with the board. Do not edit them: the next build overwrites them.

| File in the package | `smd/` | `tht/` |
|---|---|---|
| `README.md`: order options, what goes where | yes | yes |
| `...-gerbers.zip`: copper, mask, silkscreen and drill files | yes | yes |
| `bom-jlcpcb.csv` and `...-cpl.csv`: parts and positions for the assembly | yes | no |
| `...-assembly.pdf`: where the parts go that you solder | yes | yes |
| `...-assembly-smd.pdf`: where the parts sit that JLCPCB places | yes | no |
| `...-view-*.svg`: both sides and every copper layer, to compare with the Gerber viewer | yes | yes |
| `...-fab-summary.json`: sizes, counts and checksums for `verify.py` | yes | yes |

**Do not order from a zip whose name ends in `-NOT-VERIFIED`.** A build that failed its last check leaves such a file, and so does `fab_jlcpcb.py` when it
is run by hand. `kicad/gen/build.sh smd --no-route` makes the package of the board as it is again, checks it, and gives the zip its final name
only if every check has passed.
