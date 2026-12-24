# bom/

| File | What it is |
|---|---|
| `bom-smd-grouped.csv` | **shopping list** for the board that JLCPCB assembles: one line per part you buy |
| `bom-grouped.csv` | the same for the board you solder completely by hand |
| `bom-smd.csv`, `bom.csv` | one row for every reference of the schematic: where the part comes from (`source`: JLCPCB, buy, reuse, wire, not fitted) and what to watch out for. The items that are not in the schematic follow at the end |
| `../production/smd/bom-jlcpcb.csv` | the list for JLCPCB |
| `cross-check.md` | a note of June 2026 about an older state of the circuit |

**Reading the shopping lists.** Each line has the quantity, the maker's part number, the numbers at Digi-Key and LCSC, the price of one piece,
alternatives and remarks. The groups *board*, *controls* and *hardware* are needed. *mains side* has two variants: choose one with
[docs/03](../docs/03-wiring-harness.md). *only if the original part is missing or unfit*: measure the old part first. *optional* is what it says. An empty field means that no number
was found, not that none is needed. The maker's part number decides: compare it in the shopping cart, because no script checks the shops' numbers. The day on which numbers and prices were read stands in the second line of `bom-smd.csv` and `bom.csv` (the
two lines with a `#` are comments). Stock changes: look again before you order.

**All lists are generated: do not edit them.** Change the source and write them again:

| What | Where |
|---|---|
| parts you buy and solder | `kicad/gen/hand_parts.py` |
| parts JLCPCB places | `kicad/gen/jlc_parts.py` |
| remarks per reference | `kicad/gen/gen_bom.py` |
| references and values | the schematic, that is `kicad/gen/gen_kicad.py` |

```
python3 kicad/gen/gen_bom.py --profile smd --jlc
python3 kicad/gen/gen_bom.py --profile tht
```

`verify.py` fails when a list is not what the scripts write now, and when a shop's order number is not the accepted one. If you
change one on purpose, read it on the shop's page of exactly that part, then run `python3 kicad/gen/golden.py --accept smd` and
the same with `tht`. Which parts may be exchanged for which:
[docs/component-availability-audit.md](../docs/component-availability-audit.md).
