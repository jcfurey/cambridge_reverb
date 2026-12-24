# Provenance & reconstruction note

The original Part 1–10 deliverables and errata were generated as downloadable
files in a prior conversation ("Rebuilding Vox Cambridge Reverb solid state amp").
Those original files were not retained.

In June 2026 the documents in this folder were **reconstructed** from:
- Verbatim fragments recovered from that conversation's history (BOM tables,
  schematics, netlist notes, errata issues, SPICE netlist, JLCPCB settings, etc.),
- The project summary of design decisions and constraints.

They have been corrected many times since: [`errata.md`](errata.md) and the
[changelog](../CHANGELOG.md) say what and why.

**What this means for you, the builder:**
- "Recovered verbatim" means: this is what was written originally. It does not mean that it is
  right. Recovered text has been wrong at least six times (errata #19 to #22, #25, #35).
- Where a section was only partially recovered, gaps were filled to keep the
  document coherent. The marks `[RECONSTRUCTED]` that showed these spots went in December 2026,
  when the texts were written again after the present circuit.
- Where two texts differ, [`kicad/gen/gen_kicad.py`](../kicad/gen/gen_kicad.py) wins over all
  of them: the schematics and both boards are made from it. After that the newest entry in
  [`errata.md`](errata.md) counts.
- `kicad/netlist-notes.txt` is the recovered description of the circuit. It is history: nearly
  every stage has changed since (errata #17 to #67).
- Part numbers, values and sizes are in `bom/*.csv`, checked in December 2026 (errata #57).
  Look at the stock again on the day you order.
- Three decisions of the original errata still stand: (1) the JFET is an MMBF5457 or a J113, not
  a through-hole 2N5457; (2) the LM1875 on a single supply needs the 2200 µF output capacitor;
  (3) the MRB works at about 600 Hz and needs no new hole in the panel: the footswitch switches it
  (errata #27). Since errata #67 it is a boost, as in the original.
- Nothing has been built or measured yet. Every figure in these documents is calculated,
  simulated or from a data sheet.

Source conversation: https://claude.ai/chat/0fadd454-0a08-4d0d-b038-77c152ef5d69
