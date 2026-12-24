#!/usr/bin/env python3
"""What the two boards are supposed to be, kept in files that the generator does not write.

    python3 kicad/gen/golden.py smd             # compare schematic, board and project with golden/smd.json
    python3 kicad/gen/golden.py --accept smd    # print what changes, then make the present state the reference

kicad/gen/golden/ holds two references of different kinds, and verify.py uses both:

  <profile>.json   the accepted state, complete: every terminal's net, every value, footprint and
                   "not fitted" mark, the pads of every footprint, outline, holes, layers, copper
                   zones, the words beside the wiring pads, net classes, design rules, severities,
                   the shops' numbers of the parts bought by hand. It notices ANY change; it cannot know whether the state it was made from is right.
  by_hand.txt      nets and terminals typed from the data sheets and from the purpose of each part.
                   It knows what is right; it does not know values, pads or rules.

--accept refuses while the schematic contradicts by_hand.txt: a mistake must not become the
reference. Not in the JSON, because they may change without changing the board's function: part
positions, reference texts, tracks, sheets, UUIDs, symbol graphics and electrical pin types.
"""
import collections, json, math, os, re, sys
from gate import HERE, Context, sexpr, write_atomic

DIR = os.path.join(HERE, "golden")
def path(profile): return os.path.join(DIR, profile + ".json")

# ------------------------------------------------------------------------------- by_hand.txt
def hand_table(profile, file=os.path.join(DIR, "by_hand.txt")):
    """{ref: {pin: (function, net)}} for parts with named terminals, {ref: (net, net)} for the rest."""
    table, section = {}, None
    for no, line in enumerate(open(file, encoding="utf-8"), 1):
        line = line.split("#")[0].strip()
        if not line: continue
        if line[0] == "[": section = line.strip("[]"); continue
        ref, _, rest = line.partition(" ")
        if section not in ("both", "smd", "tht"): raise ValueError(f"by_hand.txt:{no}: line outside [both], [smd], [tht]")
        if section not in ("both", profile): continue
        if ref in table: raise ValueError(f"by_hand.txt:{no}: {ref} is listed twice")
        if "--" in rest: entry = tuple(x.strip() for x in rest.split("--"))
        else: entry = {t[0]: (t[1], t[2]) for t in (x.split() for x in rest.split(",")) if len(t) == 3}
        if len(entry) != (2 if "--" in rest else rest.count(",") + 1): raise ValueError(f"by_hand.txt:{no}: cannot read '{line}'")
        table[ref] = entry
    return table

def hand_problems(table, nets, refs=None):
    """Differences between the hand-typed table and {(ref, pin): net}, one line each."""
    bad = []; has = collections.defaultdict(dict)
    for (r, p), n in nets.items(): has[r][p] = n
    for ref, want in table.items():
        got = has.get(ref)
        if got is None: bad.append(f"{ref} is missing")
        elif isinstance(want, tuple):
            if sorted(got.values()) != sorted(want): bad.append(f"{ref} connects {' and '.join(sorted(got.values()))}, belongs between {want[0]} and {want[1]}")
        else:
            bad += [f"{ref}.{p} ({f}) is on {got.get(p, 'nothing')}, belongs on {n}" for p, (f, n) in want.items() if got.get(p) != n]
            bad += [f"{ref} has an unknown terminal {p}" for p in got if p not in want]
    return bad + [f"{r} is not in by_hand.txt" for r in sorted(set(has if refs is None else refs) - set(table))]

# ------------------------------------------------------------------------------- the present state
def natural(s): return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]
def mm(v):
    """Nanometres -> a short text in millimetres, never "-0"."""
    t = f"{v / 1e6:.3f}".rstrip("0").rstrip("."); return "0" if t in ("-0", "") else t
JOIN = {-1: "as set elsewhere", 0: "not joined", 1: "thermal", 2: "solid", 3: "thermal if drilled"}      # pcbnew.ZONE_CONNECTION
def lines(d): return {k: d[k] for k in sorted(d, key=natural)}

def layers(pcbnew, ls):
    """A pad's layers in the words of a footprint file: *.Cu / F.Cu, then mask and paste."""
    cu = [n for n, l in (("F", pcbnew.F_Cu), ("In1", pcbnew.In1_Cu), ("In2", pcbnew.In2_Cu), ("B", pcbnew.B_Cu)) if ls.Contains(l)]
    out = ["*.Cu"] if len(cu) == 4 else [c + ".Cu" for c in cu]
    for name, f, b in (("Mask", pcbnew.F_Mask, pcbnew.B_Mask), ("Paste", pcbnew.F_Paste, pcbnew.B_Paste)):
        s = [x for x, l in (("F", f), ("B", b)) if ls.Contains(l)]
        out += ["*." + name] if len(s) == 2 else [x + "." + name for x in s]
    return " ".join(out)

def pad_text(pcbnew, p):
    """One pad in the footprint's own frame (as in the .kicad_mod file, y down)."""
    at, size, drill, sh = p.GetFPRelativePosition(), p.GetSize(), p.GetDrillSize(), p.ShowPadShape().lower()
    turn = round(p.GetFPRelativeOrientation().AsDegrees()) % 360
    if turn % 180 == 0 or sh == "circle": turn = 0                       # half a turn of a symmetrical pad is no change
    t = f"{p.GetNumber() or '-'}  at {mm(at.x)}, {mm(at.y)}  {sh} {mm(size.x)} x {mm(size.y)}" + (f" turned {turn}" if turn else "")
    if drill.x: t += f"  hole {mm(drill.x)}" + (f" x {mm(drill.y)}" if drill.y != drill.x else "") + ("" if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else " NOT PLATED")
    m = p.GetLocalSolderMaskMargin()
    return t + "  " + layers(pcbnew, p.GetLayerSet()) + (f"  mask margin {mm(m)}" if m else "")

def silk_text(pcbnew, fp):
    """The drawing around a part (cathode bars, notches, tabs, + signs) in numbers: a bar on the wrong side moves the centre."""
    rot, o, kinds, length, sx, sy = -fp.GetOrientation().AsRadians(), fp.GetPosition(), collections.Counter(), 0.0, 0.0, 0.0
    def own(p):                                                        # board -> footprint frame; whole nanometres, exact for right angles
        x, y = p.x - o.x, p.y - o.y
        return round(x * math.cos(rot) + y * math.sin(rot)), round(y * math.cos(rot) - x * math.sin(rot))
    for g in fp.GraphicalItems():
        if g.GetClass() != "PCB_SHAPE" or g.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS): continue
        kind = g.ShowShape().lower()
        if kind == "polygon": c = g.GetPolyShape().Outline(0); pts = [own(c.CPoint(i)) for i in range(c.PointCount())]; pts.append(pts[0])
        elif kind == "circle": c, r = own(g.GetCenter()), g.GetRadius(); pts = [(c[0] + r, c[1]), (c[0], c[1] + r), (c[0] - r, c[1]), (c[0], c[1] - r), (c[0] + r, c[1])]
        elif kind == "arc": pts = [own(g.GetStart()), own(g.GetArcMid()), own(g.GetEnd())]
        else: pts = [own(g.GetStart()), own(g.GetEnd())]
        if kind == "rect": (x0, y0), (x1, y1) = pts; pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        kinds[kind + (" on the back" if g.GetLayer() == pcbnew.B_SilkS else "")] += 1
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0); length += d; sx += d * (x0 + x1) / 2; sy += d * (y0 + y1) / 2
    if not length: return "silk: none"
    return "silk: " + ", ".join(f"{n} {k}{'s' if n > 1 else ''}" for k, n in sorted(kinds.items())) + f"; {length / 1e6:.1f} mm of line, centre at {mm(round(sx / length, -4))}, {mm(round(sy / length, -4))}"

def bare(fp):
    """Mounting holes and fiducials: on the board, not in the schematic."""
    return bool(re.fullmatch(r"(H|FID)\d+", fp.GetReference()))

def words(pcbnew, fp):
    """The words printed with a part, without its reference and value: [(text, item)], front side."""
    return [(g.GetText(), g) for g in fp.GraphicalItems() if g.GetClass() == "PCB_TEXT" and g.IsVisible() and g.GetLayer() == pcbnew.F_SilkS and "${" not in g.GetText()]

def pad_words(pcbnew, board):
    """{"J_IN1.1": "T", ...}: the word that a reader finds at each wiring pad: level with it along the row
    of pads, and the nearest of those. The owner solders by these words. Words of other parts count too:
    a neighbour's word at the wrong place misleads just as well."""
    said = [(t, g) for fp in board.GetFootprints() for t, g in words(pcbnew, fp)]
    said += [(d.GetText(), d) for d in board.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS]
    said = [(t, g.GetBoundingBox().Centre()) for t, g in said]; out = {}
    for fp in board.GetFootprints():
        ref, name, pads = fp.GetReference(), fp.GetFPIDAsString().split(":")[-1], {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
        if name.startswith("TestPoint"):
            v = fp.Value(); out.update({f"{ref}.{n}": v.GetText() if v.IsVisible() and v.GetLayer() == pcbnew.F_SilkS else "nothing" for n in pads})
        elif name.startswith("WirePad") and {"1", "2"} <= set(pads):
            a, b = pads["1"], pads["2"]; pitch = math.hypot(b.x - a.x, b.y - a.y); ux, uy = (b.x - a.x) / pitch, (b.y - a.y) / pitch
            for n, p in pads.items():
                near = []
                for t, c in said:
                    along, across = abs((c.x - p.x) * ux + (c.y - p.y) * uy), abs((c.y - p.y) * ux - (c.x - p.x) * uy)
                    if along <= 0.55 * pitch and across <= 8e6: near.append((round(along / (0.25 * pitch)), across, t))
                out[f"{ref}.{n}"] = min(near)[2] if near else "nothing"
    return out

def schematic_state(ctx):
    n, nets = ctx.net, collections.defaultdict(list)
    for (r, p), net in n.pins.items(): nets[net].append(f"{r}.{p}")
    return {"nets": {k: " ".join(sorted(v, key=natural)) for k, v in lines(nets).items()},
            "parts": lines({r: f"{n.vals[r]} | {n.fps[r]}" + (" | not fitted" if r in n.dnp else "") for r in n.fps})}

def board_state(ctx):
    pcbnew, b = ctx.pcbnew, ctx.board
    nets, parts, pads, seen = collections.defaultdict(list), {}, {}, collections.defaultdict(lambda: collections.defaultdict(list))
    for fp in b.GetFootprints():
        ref, name = fp.GetReference(), fp.GetFPIDAsString()
        shape = tuple(sorted((pad_text(pcbnew, p) for p in fp.Pads()), key=natural)) + (silk_text(pcbnew, fp),) + (("ON THE BOTTOM SIDE",) if fp.IsFlipped() else ())
        seen[name][shape].append(ref)
        if bare(fp): continue
        parts[ref if ref not in parts else ref + " (a second one)"] = f"{fp.GetValue()} | {name}" + (" | not fitted" if fp.IsDNP() else "")
        for r, n in {(p.GetNumber(), p.GetNetname()) for p in fp.Pads()}: nets[n or "(no net)"].append(f"{ref}.{r}")      # (a fuse clip has two pads with one number)
    for name, shapes in seen.items():                                  # the usual shape under the footprint's name, others under name @ REF
        usual = max(shapes, key=lambda s: (len(shapes[s]), s))
        pads[name] = list(usual)
        for s, refs in shapes.items():
            if s is not usual: pads.update({f"{name} @ {r}": list(s) for r in refs})
    edge = sorted(" - ".join(sorted((f"{mm(d.GetStart().x)}, {mm(d.GetStart().y)}", f"{mm(d.GetEnd().x)}, {mm(d.GetEnd().y)}"))) + ("" if d.ShowShape() == "Line" else " " + d.ShowShape())
                  for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts)
    ds = b.GetDesignSettings(); zones = collections.Counter()
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for l in z.GetLayerSet().Seq(): zones[f"{z.GetNetname()} on {pcbnew.BOARD.GetStandardLayerName(l)}, pads {JOIN.get(z.GetPadConnection(), '?')}, spokes {mm(z.GetThermalReliefSpokeWidth())} gap {mm(z.GetThermalReliefGap())}, clearance {mm(z.GetLocalClearance() or 0)}, no copper narrower than {mm(z.GetMinThickness())}"] += 1
    mech = {"outline": edge, "thickness": mm(ds.GetBoardThickness()), "copper layers": str(b.GetCopperLayerCount()),
            "copper zones": sorted(k + (f" ({n} pieces)" if n > 1 else "") for k, n in zones.items()),
            "pads that join them in their own way": " ".join(sorted((f"{fp.GetReference()}.{p.GetNumber()} {JOIN.get(p.GetZoneConnection(), '?')}," for fp in b.GetFootprints() for p in fp.Pads() if p.GetZoneConnection() != -1), key=natural))}
    mech.update(lines({fp.GetReference(): f"{fp.GetFPIDAsString().split(':')[-1]} at {mm(fp.GetPosition().x)}, {mm(fp.GetPosition().y)}" for fp in b.GetFootprints() if bare(fp)}))
    said = {fp.GetReference(): sorted(t for t, _ in words(pcbnew, fp)) for fp in b.GetFootprints()}
    said["the board"] = sorted(d.GetText() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS)
    cls = collections.defaultdict(list)
    for name, n in b.GetNetsByName().items():
        if str(name): cls[n.GetNetClassName()].append(str(name))
    return {"nets": {k: " ".join(sorted(v, key=natural)) for k, v in lines(nets).items()}, "parts": lines(parts), "footprints": lines(pads),
            "mechanical items": mech, "words beside the wiring pads": lines(pad_words(pcbnew, b)), "words on the silkscreen": lines({k: v for k, v in said.items() if v}),
            "net classes with their nets": {k: " ".join(sorted(v, key=natural)) for k, v in sorted(cls.items())}}

def custom_rules(dru):
    """{rule name: its condition and limits on one line}. Comments and line breaks do not count."""
    def flat(n): return "(" + " ".join(flat(x) if isinstance(x, list) else x for x in n) + ")"
    top = sexpr(open(dru, encoding="utf-8").read())
    return {r[1]: " ".join(flat(x) if isinstance(x, list) else x for x in r[2:]) for r in top if isinstance(r, list) and r and r[0] == "rule"}

def project_state(ctx):
    base = os.path.splitext(ctx.pcb)[0]; pro = json.load(open(base + ".kicad_pro", encoding="utf-8")); ds = pro["board"]["design_settings"]
    def by_level(d):
        out = collections.defaultdict(list)
        for k, v in d.items(): out[v].append(k)
        return {k: " ".join(sorted(v)) for k, v in sorted(out.items())}
    return {"net classes": {c["name"]: ", ".join(f"{k.replace('_', ' ')} {c[k]:g}" for k in ("track_width", "clearance", "via_diameter", "via_drill")) for c in sorted(pro["net_settings"]["classes"], key=lambda c: c["name"])},
            "board constraints": {k: f"{v:g}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v) for k, v in sorted(ds["rules"].items())},
            "custom rules": custom_rules(base + ".kicad_dru"),
            "DRC severity levels": by_level(ds["rule_severities"]), "ERC severity levels": by_level(pro["erc"]["rule_severities"]),
            "ERC pin conflict rows": [" ".join(map(str, r)) for r in pro["erc"].get("pin_map", [])],
            "exclusion lists": {"DRC": [str(x) for x in ds.get("drc_exclusions", [])], "ERC": [str(x) for x in pro["erc"].get("erc_exclusions", [])]}}

def order_state(ctx):
    """The shops' numbers of the parts bought by hand, beside the maker's number (hand_parts.py). They were read on the page
    of exactly that part; no script can ask a shop whether they are right, but one that changes later, or gets onto the line
    of another part, is noticed (TL072 and TL074 exchanged: errata #58)."""
    import hand_parts
    rows = [(p["mfr"], p["mpn"], p["dk"], p["lcsc"], p["alt"] + " " + p["note"]) for p in hand_parts.sheets(ctx.profile)]
    rows += [(m[5], m[6], m[7], m[8], m[10]) for m in hand_parts.mech(ctx.profile)]; out = collections.defaultdict(list)
    for mfr, mpn, dk, lcsc, text in rows:
        other = re.findall(r"[\w./-]+-ND\b|\bC\d{4,}\b", text); t = f"Digi-Key {dk or '-'} | LCSC {lcsc or '-'}" + (f" | in the remarks: {', '.join(other)}" if other else "")
        if (mpn or dk or lcsc or other) and t not in out[f"{mfr} {mpn}".strip()]: out[f"{mfr} {mpn}".strip()].append(t)
    return {"order numbers": lines({k: " and ".join(v) for k, v in out.items()})}

def state(ctx):
    """The reference as it would be written now: what the schematic says, plus what only the board and the project have, plus the order numbers."""
    s, b = schematic_state(ctx), board_state(ctx)
    return {**s, **{k: v for k, v in b.items() if k not in s}, **project_state(ctx), **order_state(ctx)}

# ------------------------------------------------------------------------------- comparison
def differences(want, got, sections=None):
    """Each difference in one line of plain words. `want` = the reference, `got` = the present state."""
    out = []
    for sec in (sections or [k for k in want if k in got]):
        g = got.get(sec, {}); w = want.get(sec, type(g)())
        if type(w) is not type(g): out.append(f"{sec}: the reference holds it in another form (an older golden.py?)")
        elif sec == "nets":
            wn = {p: n for n, ps in w.items() for p in ps.split()}; gn = collections.defaultdict(list)
            for n, ps in g.items():
                for p in ps.split(): gn[p].append(n)
            for p in sorted(set(wn) | set(gn), key=natural):
                now = gn.get(p, [])
                if now != [wn.get(p)]: out.append(f"{p} is on {' and '.join(now) or 'no net'}, reference {wn.get(p, 'has no such terminal')}")
        elif isinstance(w, dict):
            for k in sorted(set(w) | set(g), key=natural):
                if w.get(k) == g.get(k): continue
                if k not in g: out.append(f"{sec}: {k} is missing")
                elif k not in w: out.append(f"{sec}: {k} is new ({g[k] if isinstance(g[k], str) else '; '.join(g[k])})")
                elif isinstance(w[k], list): out.append(f"{sec}: {k}: " + listed(w[k], g[k]))
                elif " | " in w[k] or " " not in w[k]: out.append(f"{sec}: {k} is '{g[k]}', reference '{w[k]}'")
                else: out.append(f"{sec}: {k}: " + listed(w[k].split(", " if ", " in w[k] else " "), g[k].split(", " if ", " in w[k] else " ")))
        elif w != g: out.append(f"{sec}: " + listed(w, g))
    return out

def listed(w, g):
    cw, cg = collections.Counter(w), collections.Counter(g)
    gone, new = list((cw - cg).elements()), list((cg - cw).elements())
    return "; ".join(x for x in ("now " + ", ".join(f"'{t.strip()}'" for t in new) if new else "", "reference " + ", ".join(f"'{t.strip()}'" for t in gone) if gone else "") if x) or "other order"

def text(st):
    """JSON with one entry per line, so that `git diff` shows what changed."""
    out = []
    for sec, v in st.items():
        if isinstance(v, list): out.append(f" {json.dumps(sec)}: [\n" + ",\n".join("  " + json.dumps(x) for x in v) + "\n ]"); continue
        rows = []
        for k, x in v.items():
            if isinstance(x, list) and len(x) > 1: rows.append(f"  {json.dumps(k)}: [\n" + ",\n".join("   " + json.dumps(i) for i in x) + "\n  ]")
            else: rows.append(f"  {json.dumps(k)}: {json.dumps(x)}")
        out.append(f" {json.dumps(sec)}: {{\n" + ",\n".join(rows) + "\n }")
    return "{\n" + ",\n".join(out) + "\n}\n"

def load(profile): return json.load(open(path(profile), encoding="utf-8"))

def main():
    a = sys.argv[1:]; accept = "--accept" in a; prof = [x for x in a if x != "--accept"]
    if len(prof) != 1 or prof[0] not in ("smd", "tht"): sys.exit(__doc__.split("\n\n")[1])
    ctx = Context(prof[0]); now = state(ctx); old = load(prof[0]) if os.path.exists(path(prof[0])) else {}
    diff = differences(old, now, list(now)) if old else [f"there is no {os.path.basename(path(prof[0]))} yet"]
    if not old: diff += [f"{sec}: {len(v)} entries" for sec, v in now.items()]
    board = [d.replace("reference", "schematic") for d in differences(now, board_state(ctx), ["nets", "parts"])]      # the two must be one design before either is a reference
    print("\n".join("  " + d for d in diff + [f"board: {d}" for d in board]) or "  no difference")
    if not accept: sys.exit(1 if diff or board else 0)
    wrong = hand_problems(hand_table(prof[0]), ctx.pins, ctx.fps) + [f"board: {d}" for d in board]
    if wrong: sys.exit("NOT accepted. " + f"{len(wrong)} contradiction(s) to golden/by_hand.txt or between schematic and board:\n  " + "\n  ".join(wrong[:40]))
    write_atomic(path(prof[0]), text(now)); print(f"accepted: {os.path.relpath(path(prof[0]))}  ({len(diff)} difference(s))")

if __name__ == "__main__":
    main()
