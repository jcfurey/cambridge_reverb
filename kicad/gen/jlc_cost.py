#!/usr/bin/env python3
"""JLCPCB economic-assembly cost model for the mixed SMD/THT board, from the generated
assembly BOM (production/smd/bom-jlcpcb.csv: every line carries its JLCPCB library class,
looked up live -- see jlc_parts.py).

Fees: JLCPCB's price page as last updated 2026-10-22 (jlcpcb.com/help/article/pcb-assembly-price,
read again 2026-12-23): Economic PCBA setup $8.18, stencil $1.53, $0.0016 per SMT joint,
feeder loading $3.07 per EXTENDED part type per order, "Confirm parts placement" $0.45. Basic
and "preferred extended" parts carry no loading fee on Economic PCBA (jlcpcb.com/blog/
reduce-pcb-assembly-cost-prototype, October 2026).

Parts: per line the library records name a smallest quantity and a number of pieces the machine
loses; billed is the larger of (pieces + loss) and the minimum, at the price step that quantity
reaches (jlc_snapshot.json). Until 2026-12 only the pieces on the board were counted, at the
one-piece price (errata #57).

The point is not the exact dollars but WHICH knobs move them: the number of extended
part TYPES, not the part count and not the board area. The quote decides.

    python3 kicad/gen/jlc_cost.py [--boards 5]
"""
import csv, argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlc_parts
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BOM = os.path.join(ROOT, "production", "smd", "bom-jlcpcb.csv")
JOINTS = {"0805": 2, "1206": 2, "SMA": 2, "SOD-123": 2, "SOD-523": 2, "SOT-23": 3}
SETUP, STENCIL, PER_JOINT, EXT_FEE, CONFIRM = 8.18, 1.53, 0.0016, 3.07, 0.45
BARE = "$35 to 60 for five"            # 170 x 105 mm, four layers, above the 100 x 100 mm tier: an estimate, not a quote
NOT_IN = "the bare boards, shipping and duty, and the parts you buy and solder yourself (bom/bom-smd-grouped.csv)"

def billed(lcsc, pieces):
    """(pieces billed, USD) for one line of the order."""
    s = jlc_parts.SNAP[lcsc]
    q = max(pieces + s["loss"], s["min"])
    return q, q * [usd for start, usd in s["price"] if start <= q][-1]

def model(boards=5, bom=BOM):
    rows = list(csv.DictReader(open(bom)))
    parts = joints = 0; cost = 0.0; by = {"basic": [], "preferred": [], "extended": []}; lines = []
    for r in rows:
        n = len([x for x in r["Designator"].split(",") if x])
        parts += n; joints += n * JOINTS[r["Footprint"]]
        q, usd = billed(r["LCSC Part #"], n * boards); cost += usd
        lines.append((usd, r["Comment"], r["LCSC Part #"], n * boards, q))
        by[r["JLCPCB class"]].append((r["Comment"], r["LCSC Part #"], n))
    fees = SETUP + STENCIL + CONFIRM + PER_JOINT * joints * boards + EXT_FEE * len(by["extended"])
    return dict(lines=len(rows), parts=parts, joints=joints, by=by, fees=fees, parts_cost=cost, dearest=sorted(lines, reverse=True)[:3],
                total=fees + cost)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--boards", type=int, default=5); a = ap.parse_args()
    m = model(a.boards); n = a.boards; by = m["by"]; ext = by["extended"]
    print(f"SMD parts {m['parts']} in {m['lines']} lines -> {m['joints']} solder joints per board, {n} boards; prices of {jlc_parts.SNAPSHOT}")
    print(f"  basic lines: {len(by['basic'])}   preferred-extended (no fee): {len(by['preferred'])}   extended: {len(ext)} (${EXT_FEE:.2f} each per order)")
    for c, l, q in ext: print(f"    extended: {c:28s} {l:9s} x{q}")
    print(f"  assembly fees: setup ${SETUP:.2f} + stencil ${STENCIL:.2f} + confirm placement ${CONFIRM:.2f} + joints {m['joints']}x{n}x${PER_JOINT} = ${PER_JOINT * m['joints'] * n:.2f}"
          f" + extended {len(ext)}x${EXT_FEE:.2f} = ${EXT_FEE * len(ext):.2f}  ->  ${m['fees']:.2f} for {n} boards")
    print(f"  parts, with the pieces the machine loses and JLCPCB's minimum per line: ${m['parts_cost']:.2f} for {n} boards; the dearest lines: "
          + ", ".join(f"{c} {q} pcs ${usd:.2f}" for usd, c, _, _, q in m["dearest"]))
    print(f"  assembly + parts: ${m['total']:.2f} for {n} boards (${m['total'] / n:.2f} each)")
    print(f"  NOT in this sum: {NOT_IN}.")
    print(f"  what is left as extended has no basic equivalent in any package: the 22 nF and 100 nF C0G (signal-path"
          f" coupling, tone stack, MRB, PA input filter) and the two JFETs. Replacing the two C0G lines with basic X7R would"
          f" save ${2 * EXT_FEE:.2f} per order and put microphonic, voltage-dependent capacitors on the high-impedance nodes of a combo amplifier.")
    print("  bare boards (4-layer JLC04161H-7628, 1.6 mm, 1 oz outer / 0.5 oz inner, HASL lead-free): 170 x 105 mm is area-priced above the"
          " 100 x 100 mm tier -- an estimate, not a quote: " + BARE + ". Smallest track 0.3 mm, vias 0.8 / 0.4 mm: no surcharges.")
if __name__ == "__main__":
    main()
