"""The gate's checks of what gets ordered: the parts lists (bom/) and the package for the board
house (production/). Called by verify.py:  run(rep, ctx)  (see gate.py).

Until errata #57 the gate counted the lines of the BOM and compared none of them: a wrong
resistor on a line, a zip of an older board or a part that does not go into its holes passed.
Now what lies on the disk is judged, because that is what gets ordered from. Three things are
held here a second time, typed independently of the scripts that write the lists, so that one
slip cannot be on both sides: how a manufacturer writes the value into a part number (decode),
where the pins are in JLCPCB's library drawings (LIBRARY_PINS), and which parts stay empty (DNP).
"""
import csv, itertools, json, math, os, re, tempfile, zipfile, zlib
from gate import ROOT, sh

DNP = {"C_mrb_450", "C_s1", "C_s2", "JP_BR"}
GAP = 0.5                      # mm of air between two bodies, each as large as its maker allows
ROUND, FLAT = 0.20, 0.08       # mm a hole must be larger than a round lead / than the diagonal of a flat or square one. JLCPCB's plated
                               # holes come out up to 0.08 mm smaller than drawn (capability page, 2026-12-23): a lead still goes in
BEND = 0.8                     # mm of straight lead between the body of a lying part and its bend (IPC-A-610: one lead diameter, at least 0.8)

# ---- part numbers and values --------------------------------------------------------------
VOLT = {"0J": 6.3, "1A": 10, "1C": 16, "1E": 25, "1V": 35, "1H": 50, "1J": 63, "2A": 100}       # the code most Japanese makers use
def code(s): return int(s[:-1]) * 10.0 ** int(s[-1])                                           # 104 -> 10 0000
def rkm(s):                                                                                    # 4K7, 10K, 100R, 2M2, 1K
    m = re.fullmatch(r"(\d+)([RKM])(\d*)", s)
    return float(m.group(1) + "." + (m.group(3) or "0")) * {"R": 1, "K": 1e3, "M": 1e6}[m.group(2)]
# (pattern, what it says). Each line follows the ordering code in the maker's data sheet.
PATTERNS = [
 (r"(0805|1206)W[48]F(\d{3})([\dJKL])T5E", lambda m: dict(R=int(m[2]) * 10.0 ** {"J": -1, "K": -2, "L": -3}.get(m[3], int(m[3]) if m[3].isdigit() else 0), size=m[1])),    # UNI-ROYAL
 (r"RC(0805|1206)[A-Z]{2}-07(\w+)L", lambda m: dict(R=rkm(m[2]) if re.search("[RKM]", m[2]) else float(m[2]), size=m[1])),                                   # Yageo thick film
 (r"CL(21|31)([BC])(\d{3})[A-Z]([ABC])\w+", lambda m: dict(C=code(m[3]) * 1e-12, size={"21": "0805", "31": "1206"}[m[1]], diel={"B": "X7R", "C": "C0G"}[m[2]], V={"A": 25, "B": 50, "C": 100}[m[4]])),   # Samsung
 (r"CC(0805|1206)[A-Z]{2}(NPO|X7R)(\d)BN(\d{3})", lambda m: dict(C=code(m[4]) * 1e-12, size=m[1], diel={"NPO": "C0G"}.get(m[2], m[2]), V={"8": 25, "9": 50, "0": 100}[m[3]])),                     # Yageo ceramic
 (r"(1206|0805)([NB])(\d{3})[A-Z](\d{3})CT", lambda m: dict(C=code(m[3]) * 1e-12, size=m[1], diel={"N": "C0G", "B": "X7R"}[m[2]], V=code(m[4]))),                                                  # Walsin
 (r"GRM(21|31)\w(5C|R7)(\d[A-Z])(\d{3})[A-Z]\w+", lambda m: dict(C=code(m[4]) * 1e-12, size={"21": "0805", "31": "1206"}[m[1]], diel={"5C": "C0G", "R7": "X7R"}[m[2]], V=VOLT[m[3]])),             # Murata
 (r"(\d+)(?:PK|PX|YXJ)([\d.]+)M(?:EFC)?([\d.]+)X([\d.]+)", lambda m: dict(C=float(m[2]) * 1e-6, V=float(m[1]), D=float(m[3]), L=float(m[4]))),      # Rubycon
 (r"(?:U[A-Z]{2}|EEU-[A-Z]{2})(\d[A-Z])(\d{3})\w*", lambda m: dict(C=code(m[2]) * 1e-6, V=VOLT[m[1]])),                                          # Nichicon, Panasonic
 (r"(\d{3})CKR(\d{3})M", lambda m: dict(C=code(m[1]) * 1e-12, V=float(m[2]))),                                                                    # Cornell Dubilier
 (r"B32529C([01])(\d{3})[A-Z]000", lambda m: dict(C=code(m[2]) * 1e-12, V={"0": 63, "1": 100}[m[1]], diel="film")),                              # TDK film
 (r"FG\d\d(C0G|X7R)(\d[A-Z])(\d{3})[A-Z]\w+", lambda m: dict(C=code(m[3]) * 1e-12, V=VOLT[m[2]], diel=m[1])),                                     # TDK leaded ceramic
 (r"MFR-25FBF52-(\w+)", lambda m: dict(R=rkm(m[1]), W=0.25)),                                                                                    # Yageo metal film
 (r"(?:FKN|RSF)([1235])00J[RB]-73-(\w+)", lambda m: dict(R=rkm(m[2]), W=float(m[1]))),                                                            # Yageo wirewound / metal oxide
 (r"(PR01|NFR25H)\d*?(\d{3})(\d)J(?:A1|A5|R5)00", lambda m: dict(R=int(m[2]) * 10.0 ** {"8": -2, "9": -1}.get(m[3], int(m[3])), **{"PR01": dict(W=1.0, opens=20), "NFR25H": dict(W=0.5, opens=8)}[m[1]])),   # Vishay
 (r"0218(\d*\.\d+)MXP", lambda m: dict(A=float(m[1]))),                                                                                          # Littelfuse 5 x 20 mm, slow
 (r"RV16A(01)?F-\d\d-\w+-([ABC])(\d+[KM])", lambda m: dict(R=rkm(m[3]), taper={"A": "log", "B": "lin", "C": "reverse log"}[m[2]], gangs=2 if m[1] else 1)),            # Taiwan Alpha
 (r"P160K\w+-0EC15([AB])(\d+[KM])", lambda m: dict(R=rkm(m[2]), taper={"A": "log", "B": "lin"}[m[1]], gangs=1)),                                        # TT Electronics / BI
 (r"PDB18([12])-\w+-(\d{3})(A|B|C|MN)\d?", lambda m: dict(R=code(m[2]), taper={"A": "log", "B": "lin", "C": "reverse log", "MN": "blend"}[m[3]], gangs=int(m[1]))),   # Bourns
]
# parts whose number holds no value: netlist value -> the numbers that are this part
NAMED = {"1N4007": {"M7", "1N4007-E3/54"}, "2N3904": {"MMBT3904", "2N3904BU"}, "MMBF5457": {"MMBF5457"}, "MMBFJ113": {"MMBFJ113"}, "J113": {"J113"}, "1N4148": {"1N4148W", "1N4148"}, "H5VND5B": {"H5VND5B", "H5VND5BA"},
         "TL072CP": {"TL072IP", "TL072CP", "TL072ACP", "OPA2134PA"}, "TL074CN": {"TL074ACN", "TL074CN"}, "LM1875T": {"LM1875T/NOPB"}, "LM317T": {"LM317T"},
         "KBP410G": {"KBP410G"}, "VTL5C1": {"VTL5C1"}, "3mm red": {"LTL-4221N"}, "MF-R010": {"MF-R010"}, "MID CUT": {"100SP1T1B1M1QEH", "100SP1T1B1M1REH"}}

# A resistor that has to be the fuse: the least a fault puts into it, W. C_zobel shorted, 108 V mains (spice/results/full_amp.txt, errata #51)
MUST_OPEN = {"R_zobel": 13}

def decode(mpn):
    """What a manufacturer's part number says about the part: R / C / A in base units, V, W, size, diel, taper, gangs; opens = the
    overload in W at which the maker's curves have it burnt open after 100 s at most (10 ohm). None = unknown pattern."""
    for pat, f in PATTERNS:
        m = re.fullmatch(pat, mpn)
        if m: return f(m)

def value(text):
    """The same from a value of the schematic: '4.7k', '10k/1W', '100nF/100V', 'T1.6A', '0R', '250k lin dual'."""
    m = re.fullmatch(r"(\d+)k (lin|log)( dual)?", text)
    if m: return dict(R=float(m[1]) * 1e3, taper=m[2], gangs=2 if m[3] else 1)
    m = re.match(r"T?([\d.]+)([pnumkMR]?)(F|A)?(?:/([\d.]+)([VW]))?(?: \(opt\))?$", text)
    if not m: return None
    x = float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}.get(m[2], 1)
    return {**{{"F": "C", "A": "A", None: "R"}[m[3]]: x}, **({m[5]: float(m[4])} if m[5] else {})}

def disagree(mpn, want, size=None, diel=None, opens=None):
    """Why part `mpn` is not the part the schematic asks for, or None."""
    if want in NAMED: return None if mpn in NAMED[want] else f"{mpn} is not known to be a {want}"
    d, v = decode(mpn), value(want)
    if d is None or v is None: return f"{mpn} / {want}: part number or value not understood"
    for q in "RCA":
        if q in v and not (q in d and abs(d[q] - v[q]) <= 1e-6 * max(v[q], 1e-15)): return f"{mpn} is {d.get(q, 'something else')} instead of {want}"
    if "V" in v and d["V"] < v["V"] or "C" in v and "V" not in v and d["V"] < 50: return f"{mpn} is rated {d['V']:g} V for {want}"
    if "W" in v and d.get("W", 0) < v["W"]: return f"{mpn} is rated {d.get('W', 0):g} W for {want}"
    for q in ("taper", "gangs"):
        if d.get(q) != v.get(q): return f"{mpn} has {q} {d.get(q)} for {want}"
    if size and d.get("size") != size: return f"{mpn} is size {d.get('size')}, the pads are {size}"
    if diel and d.get("diel") != diel: return f"{mpn} is {d.get('diel')}, needed {diel}"
    if opens and d.get("opens", 1e9) > opens: return f"{mpn} is not sure to burn open at {opens} W"

def rows(path, *columns):
    """A list as it lies on the disk, without comment lines."""
    p = os.path.join(ROOT, path); R = list(csv.DictReader(l for l in open(p, newline="") if not l.startswith("#"))) if os.path.exists(p) else []
    if R and set(columns) - set(R[0]): raise LookupError(f"{path} has no column {sorted(set(columns) - set(R[0]))}: written by another version of its script? Make it again")
    return R

def bom_paths(profile): return (f"bom/bom{'' if profile == 'tht' else '-' + profile}.csv", f"bom/bom{'' if profile == 'tht' else '-' + profile}-grouped.csv")

def listed(bad, n=4): return "; ".join(str(b) for b in bad[:n]) + (f" ... ({len(bad)})" if len(bad) > n else "")

# ---- 1. the lists against the schematic -----------------------------------------------------
def check_lists(rep, ctx):
    import gen_bom, golden, jlc_parts
    G, (one, many) = "parts lists", bom_paths(ctx.profile)
    have = {r["ref"]: r for r in rows(one, "ref", "value", "footprint", "source", "mpn")}; net = {r: v for r, v in ctx.vals.items() if not r.startswith("#")}
    fp = {r: f.split(":")[-1] for r, f in ctx.fps.items()}
    bad = sorted(set(net) - set(have)) + [f"{r}: {have[r]['value']} / {have[r]['footprint']} in the list, {v} / {fp.get(r)} in the schematic"
                                          for r, v in net.items() if r in have and (have[r]["value"], have[r]["footprint"]) != (v, fp.get(r, ""))]
    rep.add(G, not bad, f"{one} has one row for each of the {len(net)} parts of the schematic, with its value and footprint" if not bad else f"{one}: {listed(bad)}")
    empty = {fp.GetReference() for fp in ctx.board.GetFootprints() if fp.IsDNP()}
    said = {r for r in net if r in have and have[r]["source"] == "not fitted"}
    rep.add(G, empty == said == DNP, f"parts that stay empty: {', '.join(sorted(DNP))} -- the same on the board, in the list and here" if empty == said == DNP
            else f"parts that stay empty: board {sorted(empty)}, list {sorted(said)}, expected {sorted(DNP)}")
    # what is bought by hand: does the part number say what the schematic says?
    buy = {r: have[r]["mpn"] for r in net if r in have and have[r]["source"] == "buy"}
    # X7R changes with the voltage across it and works as a microphone: only as 2.2 uF bias coupling and for 100 nF at a supply (gen_kicad.py: C0G_REFS)
    bad = [f"{r}: {why}" for r, mpn in sorted(buy.items()) for why in [disagree(mpn, net[r], opens=MUST_OPEN.get(r))] if why]
    bad += [f"{r}: {mpn} is X7R in a signal position" for r, mpn in buy.items() for d in [decode(mpn) or {}] if d.get("diel") == "X7R" and (r in jlc_parts.C0G_REFS or d["C"] < 0.99e-7)]
    bad += [f"{r}: {net[r]} has no supplier" for r in net if r in have and not r.startswith("TP") and not have[r]["mpn"] and have[r]["source"] not in ("wire", "reuse", "not fitted")]
    fuse = "".join(f"; {r} burns open by itself from {(decode(buy[r]) or {}).get('opens')} W on (limit {w})" for r, w in MUST_OPEN.items() if r in buy)
    rep.add(G, not bad and len(buy) > 0, f"{len(buy)} parts bought by hand: every part number, decoded, gives the value, voltage and wattage of the schematic{fuse}" if not bad else f"wrong part in {one}: {listed(bad)}")
    # the shopping list: every bought part is on it, in the right number, and nothing else
    shop = [r for r in rows(many, "group", "qty", "mpn", "refs", "alternatives") if r["group"] in ("board", "controls")]; bad = []
    need = {}
    for r, mpn in buy.items(): need[mpn] = need.get(mpn, 0) + 1
    need = {m: k // (decode(m) or {}).get("gangs", 1) for m, k in need.items()}                                          # a dual pot is one part
    need.update({"110-93-308-41-001000": sum(net[r] == "TL072CP" for r in net), "110-93-314-41-001000": sum(net[r] == "TL074CN" for r in net), "3517": 2})
    got = {r["mpn"]: float(r["qty"]) for r in shop}
    bad = [f"{m}: {got.get(m, 0):g} on the list, {need.get(m, 0)} needed" for m in sorted(set(got) | set(need)) if got.get(m, 0) != need.get(m, 0)]
    bad += [f"{r['mpn']}: serves {x}, which is not bought" for r in shop for x in r["refs"].split() if x not in buy]
    bad += sorted({f"alternative for {x}: {why}" for r in shop for x in r["refs"].split() if x in net for w in re.findall(r"[\w./-]+", r["alternatives"]) if decode(w) for why in [disagree(w, net[x], opens=MUST_OPEN.get(x))] if why})
    rep.add(G, not bad, f"{many}: {len(shop)} lines for the board and the controls, {sum(got.values()):g} pieces = what the schematic needs; two clips for F1, one dual pot, a socket per op-amp" if not bad else f"{many}: {listed(bad)}")
    want, shops, name = golden.load(ctx.profile), golden.order_state(ctx), f"golden/{ctx.profile}.json"; bad = golden.differences(want, shops, list(shops))
    rep.add(G, not bad, f"order numbers of {len(shops['order numbers'])} parts bought by hand = {name}, as read on the shops' pages (whether they are right no script can ask)" if not bad
            else f"order numbers changed: {listed(bad)} -- if the new ones were read on the shop's page of exactly that part: golden.py --accept {ctx.profile}")
    now, _ = gen_bom.lists(ctx.profile, ctx.profile == "smd")
    old = [p for p, t in now.items() if not os.path.exists(os.path.join(ROOT, p)) or open(os.path.join(ROOT, p), newline="").read() != t]
    rep.add(G, not old, f"{', '.join(now)}: exactly what gen_bom.py writes now" if not old else f"older than the schematic or edited by hand: {old} -- run gen_bom.py --profile {ctx.profile}{' --jlc' if ctx.profile == 'smd' else ''}")

# ---- 2. the real parts on the board -----------------------------------------------------------
def hull(P):
    P = sorted(set(P))
    if len(P) < 3: return P
    def half(pts):
        h = []
        for p in pts:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(P) + half(P[::-1])

def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)

def inside(p, H):
    return len(H) > 2 and all((H[(i + 1) % len(H)][0] - H[i][0]) * (p[1] - H[i][1]) - (H[(i + 1) % len(H)][1] - H[i][1]) * (p[0] - H[i][0]) >= -1e-9 for i in range(len(H)))

def gap(A, B):
    """Distance of two convex outlines; 0 when they overlap."""
    if any(inside(p, B) for p in A) or any(inside(p, A) for p in B): return 0.0
    return min(min(seg_dist(p, B[i], B[(i + 1) % len(B)]) for p in A for i in range(len(B))), min(seg_dist(p, A[i], A[(i + 1) % len(A)]) for p in B for i in range(len(A))))

def circle(x, y, r, n=48): return hull([(round(x + r * math.cos(2 * math.pi * k / n), 4), round(y + r * math.sin(2 * math.pi * k / n), 4)) for k in range(n)])

def pad_list(fp):
    """[(number, x, y, smallest drill)] in pin order, mm"""
    out = [(p.GetNumber(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, min(p.GetDrillSize().x, p.GetDrillSize().y) / 1e6) for p in fp.Pads() if p.GetNumber()]
    return sorted(out, key=lambda p: (int(p[0]) if p[0].isdigit() else 0, p[0]))

def drawn(fp, pcbnew):
    """What the footprint itself says it covers: F.Fab outline and pads."""
    P = []
    for s in fp.GraphicalItems():
        if s.GetLayer() != pcbnew.F_Fab or s.GetClass() != "PCB_SHAPE": continue
        if s.GetShape() == pcbnew.SHAPE_T_CIRCLE: P += circle(s.GetCenter().x / 1e6, s.GetCenter().y / 1e6, s.GetRadius() / 1e6)
        else: P += [(q.x / 1e6, q.y / 1e6) for q in (s.GetStart(), s.GetEnd())]
    pads = []
    for p in fp.Pads():
        b = p.GetBoundingBox(); pads += [(x / 1e6, y / 1e6) for x in (b.GetLeft(), b.GetRight()) for y in (b.GetTop(), b.GetBottom())]
    return hull(P), hull(pads)

def ends(pads):
    """Where the leads of a lying part go into the board: its two pads, or the middle of the pads at either end (optocoupler)."""
    n = len(pads) // 2; return [tuple(sum(v) / n for v in zip(*(q[1:3] for q in half))) for half in (pads[:n], pads[n:])]

def real(p, fp, pcbnew):
    """Outlines of the part that is really bought, at its place on the board (see hand_parts.P)."""
    pads = pad_list(fp); kind, *dim = p["body"]; cx, cy = sum(q[1] for q in pads) / len(pads), sum(q[2] for q in pads) / len(pads)
    a, b = ends(pads) if kind == "lie" else (pads[0][1:3], pads[1][1:3]); d = math.dist(a, b); ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    def rect(x, y, L, W): return hull([(round(x + s * L / 2 * ux - t * W / 2 * uy, 4), round(y + s * L / 2 * uy + t * W / 2 * ux, 4)) for s in (-1, 1) for t in (-1, 1)])
    if kind == "can": return [circle(cx, cy, dim[0] / 2)]
    if kind == "box": return [rect(cx, cy, *dim)]
    lead = rect(cx, cy, d, 0.8)
    if kind == "lie": return [rect(cx, cy, *dim), lead]
    if kind == "post": return [circle(*a, dim[0] / 2), lead]
    H, _ = drawn(fp, pcbnew); mx, my = sum(q[0] for q in H) / len(H), sum(q[1] for q in H) / len(H)                      # "fab": the drawn outline grown by dim[0]
    return [hull([(x + math.copysign(dim[0], x - mx), y + math.copysign(dim[0], y - my)) for x, y in H])]

def misfit(pins, pads):
    """Largest distance between a lead and its pad after turning (never mirroring) the part, mm."""
    best = 99.0; groups = [list(g) for _, g in itertools.groupby(pads, key=lambda q: q[0])]
    for order in itertools.product(*[list(itertools.permutations(g)) for g in groups]):                               # two pads with the same number: either way
        Q = [q[1:3] for g in order for q in g]
        if len(Q) != len(pins): return 99.0
        px, py, qx, qy = (sum(v) / len(Q) for v in ([p[0] for p in pins], [p[1] for p in pins], [q[0] for q in Q], [q[1] for q in Q]))
        A, B = [(x - px, y - py) for x, y in pins], [(x - qx, y - qy) for x, y in Q]
        t = math.atan2(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(A, B)), sum(a[0] * b[0] + a[1] * b[1] for a, b in zip(A, B)))
        best = min(best, max(math.dist((a[0] * math.cos(t) - a[1] * math.sin(t), a[0] * math.sin(t) + a[1] * math.cos(t)), b) for a, b in zip(A, B)))
    return best

def check_fit(rep, ctx):
    """Do the parts that are bought go onto the board? Their sizes are in hand_parts.py, the board's are measured."""
    import gen_bom, hand_parts, jlc_parts
    G, pcbnew = "real parts", ctx.pcbnew
    F = {f.GetReference(): f for f in ctx.board.GetFootprints()}
    comps = {c["ref"]: (c["libsym"], c["value"]) for c in gen_bom.components(ctx.profile) if c["libsym"] != "TP" and not (ctx.profile == "smd" and jlc_parts.part_for(c))}
    got, missing, idle = hand_parts.assign(ctx.profile, comps)
    rep.add(G, not missing and not idle, f"hand_parts.py: a part for each of the {len(got)} references bought by hand, and no part without a reference" if not missing and not idle
            else f"hand_parts.py: nothing for {missing}, no use for {[p['mpn'] for p in idle]}")
    pins, holes, lying, body = [], [], [], {}
    for ref, parts in got.items():
        fp = F.get(ref)
        if fp is None: continue
        pads = pad_list(fp)
        for p in parts:
            if p["pins"]: pins.append((misfit(p["pins"], pads) / p["tol"], misfit(p["pins"], pads), p["tol"], ref, p["mpn"]))
            if p["lead"]:
                flat = isinstance(p["lead"], tuple); w = math.hypot(*p["lead"]) if flat else p["lead"]
                spare = min(q[3] for q in pads) - w; holes.append((spare - (FLAT if flat else ROUND), spare, FLAT if flat else ROUND, ref, w))
            if p["body"]:
                body[ref] = body.get(ref, []) + real(p, fp, pcbnew)
                if p["body"][0] == "lie": lying.append(((math.dist(*ends(pads)) - p["body"][1]) / 2, ref))
    worst, short = max(pins), min(lying)
    bad = [f"{r} {m}: {d:.2f} mm beside the pad (allowed {t:g})" for q, d, t, r, m in sorted(pins, reverse=True) if q > 1] + [f"{r}: {d:.2f} mm between body and bend (needed {BEND})" for d, r in sorted(lying) if d < BEND]
    rep.add(G, not bad, f"leads of {len(pins)} parts on their pads, the worst is {worst[3]}: {worst[1]:.2f} mm to bend (allowed {worst[2]:g}); {len(lying)} lying parts, {short[1]} keeps {short[0]:.2f} mm of straight lead (needed {BEND})"
            if not bad else f"leads do not reach their holes: {listed(bad)}")
    worst = min(holes); bad = [f"{r}: hole is {s:.2f} mm larger than its {w:.2f} mm lead, needed {n:g}" for q, s, n, r, w in sorted(holes) if q < -1e-9]
    rep.add(G, not bad, f"holes larger than the leads: {len(holes)} parts, the tightest is {worst[3]}, {worst[1]:.2f} mm over {worst[4]:.2f} mm (needed {worst[2]:g})" if not bad else f"lead does not go through: {listed(bad)}")
    # air between the bodies as they really are; parts without a row: their drawn outline and pads; screws: 6.4 mm
    for ref, f in F.items():
        if ref in body or ref.startswith("FID"): continue
        d, q = drawn(f, pcbnew); name = str(f.GetFPID().GetLibItemName())
        body[ref] = [circle(f.GetPosition().x / 1e6, f.GetPosition().y / 1e6, 3.2)] if name.startswith("MountingHole") else [h for h in (d, q) if len(h) > 2]
    box = {r: (min(x for h in hs for x, _ in h), min(y for h in hs for _, y in h), max(x for h in hs for x, _ in h), max(y for h in hs for _, y in h)) for r, hs in body.items() if hs}
    near = []
    for a, b in itertools.combinations(sorted(box), 2):
        if a not in got and b not in got: continue            # two parts of JLCPCB, or two pads: the DRC's business
        if max(box[a][0], box[b][0]) - min(box[a][2], box[b][2]) > 1.5 or max(box[a][1], box[b][1]) - min(box[a][3], box[b][3]) > 1.5: continue
        near.append((min(gap(x, y) for x in body[a] for y in body[b]), a, b))
    near.sort(); bad = [f"{a} - {b} {d:.2f} mm" for d, a, b in near if d < GAP - 0.005]
    rep.add(G, not bad and bool(near), f"air between the largest bodies the makers allow: {', '.join(f'{a} - {b} {d:.2f}' for d, a, b in near[:3])} mm (needed {GAP})" if not bad else f"parts too close (needed {GAP} mm): {listed(bad, 6)}")

# ---- 3. JLCPCB's half: BOM and placement file ---------------------------------------------------
# Where the pins are in JLCPCB's library drawing of the part (EasyEDA footprints of the LCSC numbers, read 2026-12-23, those of the mute and of the MRB switch 2026-12-24;
# mm, x right, y UP, not rotated), under the pin's NAME in our schematic. Plain two-lead parts, either way round: half the
# distance of the pads. SOD-523 could not be read there; 0.75 is what the package is everywhere.
LIBRARY_PINS = {"MMBF5457": {"D": (1.0, -0.95), "S": (1.0, 0.95), "G": (-1.0, 0.0)}, "MMBFJ113": {"D": (1.0, -0.95), "S": (1.0, 0.95), "G": (-1.0, 0.0)}, "MMBT3904": {"B": (1.0, -0.95), "E": (1.0, 0.95), "C": (-1.0, 0.0)},
                "M7": {"K": (-2.2, 0.0), "A": (2.2, 0.0)}, "1N4148W": {"K": (-1.73, 0.0), "A": (1.73, 0.0)}, "0805": {"": 1.0}, "1206": {"": 1.59}, "SOD-523": {"": 0.75}}

def check_jlc(rep, ctx):
    import jlc_parts
    pcbnew, G = ctx.pcbnew, "order package"; out = os.path.join("production", "smd")
    bom, cpl = rows(os.path.join(out, "bom-jlcpcb.csv"), "Comment", "Designator", "Footprint", "LCSC Part #", "MPN"), rows(os.path.join(out, "cambridge_reverb_smd-cpl.csv"), "Designator", "Mid X", "Mid Y", "Layer", "Rotation")
    refs = [r for row in bom for r in row["Designator"].split(",")]; line = {r: row for row in bom for r in row["Designator"].split(",")}
    placed = {fp.GetReference(): fp for fp in ctx.board.GetFootprints()
              if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in fp.Pads()) and not fp.GetReference().startswith("FID") and not fp.IsDNP()}
    ok = len(refs) == len(set(refs)) and set(refs) == set(placed)
    rep.add(G, ok, f"BOM: {len(bom)} lines, exactly the {len(placed)} SMD parts of the board that are to be placed" if ok
            else f"BOM and board: twice {sorted({r for r in refs if refs.count(r) > 1})}, only in the BOM {sorted(set(refs) - set(placed))[:6]}, only on the board {sorted(set(placed) - set(refs))[:6]}")
    # is it the right part? number -> value, size, dielectric, voltage; and the number must be the one of the table for this value and footprint
    kind = {}
    for r, fp in placed.items(): kind[r] = jlc_parts.kind_for(dict(ref=r, fp=fp.GetFPIDAsString(), value=ctx.vals.get(r, "")))
    bad = []
    for r in sorted(set(refs) & set(placed)):
        row, name = line[r], placed[r].GetFPIDAsString().split(":")[-1]; size = (re.match(r"[RC]_(\d{4})_", name) or [None, None])[1]
        why = disagree(row["MPN"], ctx.vals[r], size, None if name[0] != "C" else "C0G" if r in jlc_parts.C0G_REFS else "X7R")
        if why: bad.append(f"{r}: {why}"); continue
        p = jlc_parts.PARTS.get((kind[r], jlc_parts.base_value(ctx.vals[r])))
        if not p or (row["LCSC Part #"], row["MPN"]) not in ((p["lcsc"], p["mpn"]), p["alt"]): bad.append(f"{r}: {row['LCSC Part #']} {row['MPN']} is not the number of jlc_parts.py for {ctx.vals[r]}")
        elif row["Footprint"] != jlc_parts.PKG[kind[r]]: bad.append(f"{r}: footprint {row['Footprint']}")
        elif name[0] in "RC" and row["Comment"].split()[0] != ctx.vals[r].split("/")[0]: bad.append(f"{r}: the line says {row['Comment']!r}, the part is {ctx.vals[r]}")
        # JLCPCB fits what the NUMBER stands for and does not look at the MPN: so what its catalogue answered for this number has to be that MPN
        elif row["MPN"].lower() not in (said := jlc_parts.SNAP.get(row["LCSC Part #"], {})).get("mpn", "").lower() or row["Footprint"] not in said.get("package", ""):
            bad.append(f"{r}: {row['LCSC Part #']} is {said.get('mpn', 'not in jlc_snapshot.json')} {said.get('package', '')} in JLCPCB's catalogue, not {row['MPN']} {row['Footprint']}")
    for (k, v), p in jlc_parts.PARTS.items():                 # what README.md offers in case a line is out of stock
        if p["alt"]:
            why = disagree(p["alt"][1], v, jlc_parts.PKG[k] if k[:3] in ("R08", "R12", "C0G", "X7R") else None, k[:3] if k[:3] in ("C0G", "X7R") else None)
            if why: bad.append("replacement: " + why)
    rep.add(G, bool(bom) and not bad, f"each of the {len(refs)} parts: its part number, decoded, is the value, size, voltage and dielectric of the schematic, and JLCPCB's catalogue has that part under the LCSC number" if not bad else f"wrong part in the BOM: {listed(bad)}")
    # placement file: same parts, top side, centre of the solder-paste pads, pins on their pads
    names = [r["Designator"] for r in cpl]
    ok = sorted(names) == sorted(placed) and {r["Layer"] for r in cpl} == {"Top"}
    rep.add(G, ok, f"placement file: the same {len(cpl)} parts, all on the top side" if ok else
            f"placement file: only there {sorted(set(names) - set(placed))[:6]}, missing {sorted(set(placed) - set(names))[:6]}, sides {sorted({r['Layer'] for r in cpl})}")
    off, turn = [], []
    for r in cpl:
        ref = r["Designator"]; fp = placed.get(ref)
        if fp is None: continue
        x, y, rot = float(r["Mid X"][:-2]), -float(r["Mid Y"][:-2]), math.radians(float(r["Rotation"]))
        P = [p for p in fp.Pads() if p.IsOnLayer(pcbnew.F_Paste)]; bb = [p.GetBoundingBox() for p in P]
        cx, cy = ((min(b.GetLeft() for b in bb) + max(b.GetRight() for b in bb)) / 2e6, (min(b.GetTop() for b in bb) + max(b.GetBottom() for b in bb)) / 2e6)
        off.append((math.hypot(x - cx, y - cy), ref))
        mpn = line[ref]["MPN"] if ref in line else ""; lib = LIBRARY_PINS.get(mpn) or LIBRARY_PINS.get(line[ref]["Footprint"] if ref in line else "")
        if not lib: turn.append((9.0, ref + " (no library drawing)")); continue
        pads = {ctx.pinname.get((ref, p.GetNumber()), ""): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in P}
        if "" in lib:                                         # two equal leads: the nearer way round
            ends = [(p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in P]; at = [(x + s * lib[""] * math.cos(rot), y - s * lib[""] * math.sin(rot)) for s in (-1, 1)]
            d = min(max(math.dist(at[0], ends[0]), math.dist(at[1], ends[1])), max(math.dist(at[0], ends[1]), math.dist(at[1], ends[0])))
        else: d = max(math.dist((x + px * math.cos(rot) - py * math.sin(rot), y - px * math.sin(rot) - py * math.cos(rot)), pads.get(n, (1e3, 1e3))) for n, (px, py) in lib.items())
        turn.append((d, ref))
    w = max(off, default=(9.0, "-")); bad = [f"{r} {d:.2f} mm" for d, r in sorted(off, reverse=True) if d > 0.05]
    rep.add(G, bool(off) and not bad, f"placement file: centres on the middle of the solder-paste pads, largest distance {w[0]:.3f} mm (limit 0.05)" if off and not bad else f"placement file: off centre: {listed(bad)}")
    w = max(turn, default=(9.0, "-")); bad = [f"{r} {d:.2f} mm" for d, r in sorted(turn, reverse=True) if d > 0.35]
    rep.add(G, bool(turn) and not bad, f"placement file: with these angles every pin of JLCPCB's library drawing lands on the pad of the same name, largest distance {w[0]:.2f} mm ({w[1]}; limit 0.35)" if turn and not bad
            else f"placement file: turned wrong, or no drawing on file: {listed(bad)}")

# ---- 4. the Gerber package is this board, and complete -----------------------------------------
def flashes(text): return {(round(int(x) / 1e6, 2), round(-int(y) / 1e6, 2)) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)D03\*", text, re.M)}
def among(S, q):
    x, y = round(q.x / 1e6, 2), round(q.y / 1e6, 2)
    return any((round(x + i / 100, 2), round(y + j / 100, 2)) in S for i in (-1, 0, 1) for j in (-1, 0, 1))

def holes_of(text):
    """Every hole of an Excellon file: [(x, y, diameter)] in mm, y down like on the board."""
    size, now, out = {m[1]: float(m[2]) for m in re.finditer(r"^T(\d+)C([\d.]+)", text, re.M)}, None, []
    for l in text.splitlines():
        if re.fullmatch(r"T\d+", l): now = size.get(l[1:])
        m = re.fullmatch(r"X(-?[\d.]+)Y(-?[\d.]+)", l)
        if m: out.append((float(m[1]), -float(m[2]), now))
    return out

def plain(name, data):
    """What counts in a file: neither KiCad's build number in the comments nor how tightly this computer packs."""
    if name.endswith(".pdf"): return [zlib.decompressobj().decompress(x) for x in re.findall(rb"stream\r?\n(.*?)endstream", data, re.S)]
    if name.endswith("-fab-summary.json"): return {k: v for k, v in json.loads(data).items() if k != "files"}
    if name.endswith((".drl", ".gtl", ".g2", ".g3", ".gbl", ".gtp", ".gbp", ".gto", ".gbo", ".gts", ".gbs", ".gm1")): return [l for l in data.splitlines() if not l.startswith((b"G04", b";"))]
    return data

def check_package(rep, ctx):
    import fab_jlcpcb
    pcbnew, G = ctx.pcbnew, "order package"; p = ctx.profile; folder = os.path.join(ROOT, "production", p); name = fab_jlcpcb.BOARDS[p][1]
    here = sorted(os.listdir(folder)) if os.path.isdir(folder) else []; zips = [n for n in here if n.endswith(".zip")]; redo = f"run build.sh {p} --no-route"
    if len(zips) != 1 or not zips[0].startswith(name + "-gerbers"):           # (build.sh calls it ...-NOT-VERIFIED.zip until this script has passed)
        rep.add(G, False, f"production/{p}/ must hold exactly one zip, {name}-gerbers.zip; there is {zips or 'none'} -- {redo}"); return
    zf = zipfile.ZipFile(os.path.join(folder, zips[0])); have = {n: zf.read(n) for n in zf.namelist()}
    # a. the files that go to the factory, against the board as KiCad loads it
    def layer(end): return next((t.decode("utf-8", "replace") for n, t in have.items() if n.endswith("-" + end)), "")
    F = {k: flashes(layer(k)) for k in ("F_Cu.gtl", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp")}; lack, want, n_smd = [], [], 0
    lack += [f"{e} is empty or missing" for e in ("F_Cu.gtl", "In1_Cu.g2", "In2_Cu.g3", "B_Cu.gbl", "F_Silkscreen.gto", "Edge_Cuts.gm1") if not re.search(r"D0[13]\*$", layer(e), re.M)]
    for fp in ctx.board.GetFootprints():
        for q in fp.Pads():
            a = q.GetAttribute(); smd = a == pcbnew.PAD_ATTRIB_SMD; at = q.GetPosition()
            if not smd: want.append((at.x / 1e6, at.y / 1e6, min(q.GetDrillSize().x, q.GetDrillSize().y) / 1e6, a == pcbnew.PAD_ATTRIB_PTH, f"{fp.GetReference()}.{q.GetNumber()}"))
            if a == pcbnew.PAD_ATTRIB_NPTH: continue
            n_smd += smd; need = ["F_Cu.gtl", "F_Mask.gts"] + ([] if smd else ["B_Cu.gbl", "B_Mask.gbs"]) + (["F_Paste.gtp"] if smd and not fp.GetReference().startswith("FID") else [])
            lack += [f"{fp.GetReference()}.{q.GetNumber()} not in {k}" for k in need if not among(F[k], at)]
    vias = [t for t in ctx.board.GetTracks() if t.GetClass() == "PCB_VIA"]
    lack += [f"via at {t.GetPosition().x / 1e6:.1f}, {t.GetPosition().y / 1e6:.1f} not covered by solder mask" for t in vias if among(F["F_Mask.gts"], t.GetPosition()) or among(F["B_Mask.gbs"], t.GetPosition())]
    n_pth = sum(w[3] for w in want)
    rep.add(G, not lack, f"in the Gerber files every pad has its copper and its opening in the solder mask ({n_pth} plated pads on both sides{f', {n_smd} SMD pads, and solder paste on all of these but the fiducials' if n_smd else ''}); the {len(vias)} vias are covered"
            if not lack else f"Gerber files: {listed(lack, 6)}")
    want += [(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6, t.GetDrill() / 1e6, True, "via") for t in vias]; bad, far = [], 0.0
    for plated, end in ((True, "PTH.drl"), (False, "NPTH.drl")):
        drilled = holes_of(layer(end)); board = [w for w in want if w[3] == plated]
        if len(drilled) != len(board): bad.append(f"{end}: {len(drilled)} holes, the board has {len(board)}")
        for x, y, d, _, who in board:
            r = min((math.dist((x, y), h[:2]) for h in drilled if h[2] is not None and abs(h[2] - d) < 0.005), default=99.0); far = max(far, r)
            if r > 0.01: bad.append(f"{who} ({d:g} mm at {x:.1f}, {y:.1f}): no such hole")
    X, Y = ([int(v) / 1e6 for v in re.findall(rf"{c}(-?\d+)", " ".join(l for l in layer("Edge_Cuts.gm1").splitlines() if re.match("[XY]-?\\d", l)))] or [0] for c in "XY")
    b = ctx.board.GetBoardEdgesBoundingBox(); w, h = max(X) - min(X), max(Y) - min(Y)
    if abs(w - b.GetWidth() / 1e6) > 0.2 or abs(h - b.GetHeight() / 1e6) > 0.2: bad.append(f"outline {w:g} x {h:g} mm, the board is {b.GetWidth() / 1e6:.1f} x {b.GetHeight() / 1e6:.1f}")
    rep.add(G, not bad, f"drill files: {sum(q[3] for q in want)} plated and {sum(not q[3] for q in want)} unplated holes, each of the size and at the place of a pad or via, on the same zero point as the copper (largest distance {far:.3f} mm, limit 0.01); outline {w:g} x {h:g} mm"
            if not bad else f"drill files and outline: {listed(bad)}")
    if p == "smd":
        fid = sum(fp.GetReference().startswith("FID") for fp in ctx.board.GetFootprints()); rep.add(G, fid >= 3, f"{fid} fiducials on the assembled side (needed 3)")
    # the options that the README tells the owner to choose, against the board itself (fab_jlcpcb.py has most of them as plain text)
    k = ctx.board; n = k.GetCopperLayerCount(); t = k.GetDesignSettings().GetBoardThickness() / 1e6; drill, wide = (min((f(v) for v in vias), default=0) / 1e6 for f in (lambda v: v.GetDrill(), lambda v: v.GetWidth()))
    order = {"Base Material / Layers / Dimensions": f"FR-4 / {n} / {w:.0f} × {h:.0f} mm", "PCB Thickness": f"{t:g} mm", "Outer Copper Weight": "1 oz", "Inner Copper Weight": "0.5 oz",
             "Layer Stackup": f"JLC{n:02d}{10 * t:.0f}1H-7628",       # their name for it: layers, thickness, 1 oz outside, half an ounce inside, type of prepreg (track_graph.py, rf_audit.py, crosstalk_audit.py count with it)
             "Layer Sequence": ", ".join(f"L{i} = `{pcbnew.BOARD.GetStandardLayerName(l).replace('.', '_')}`" for i, l in enumerate((pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu), 1)),
             "Min via hole size/diameter": f"smallest here: {drill:g} mm / {wide:g} mm", **({"Assembly Side": "Top Side"} if p == "smd" else {})}
    told = dict(re.findall(r"(?m)^\| ([^|\n]+) \| ([^|\n]+) \|$", open(os.path.join(folder, "README.md"), encoding="utf-8").read())) if "README.md" in here else {}
    lack = [f"{o}: it says '{told.get(o, 'nothing')[:60]}', the board needs {x}" for o, x in order.items() if not re.search(rf"(?<![\d.]){re.escape(x)}(?!\w)", told.get(o, ""))]
    rep.add(G, not lack, f"order options in README.md: size, layers and their sequence, thickness, stack-up, copper, smallest via{', assembly side' if p == 'smd' else ''} are those of the board" if not lack else f"order options in README.md: {listed(lack, 6)}")
    # b. the whole package once more from the board, file by file
    f = name + "-fab-summary.json"; s = json.load(open(os.path.join(folder, f))) if f in here else {}; kicad = sh(["kicad-cli", "version"]).stdout.strip(); mine = [n for n in here if n != zips[0] and not (p == "smd" and n == "bom-jlcpcb.csv")]
    if s.get("kicad") != kicad:                               # another KiCad draws the same board with other Gerber commands: the checksums must do
        sums = s.get("files", {}); why = f"made with KiCad {s.get('kicad')}, this is {kicad}, so compared by checksum only"
        rep.add(G, s.get("board_sha256") == fab_jlcpcb.sha256(ctx.pcb), f"the package was made from this board file ({why})" if s.get("board_sha256") == fab_jlcpcb.sha256(ctx.pcb) else f"the package is NOT of this board file ({why}) -- {redo}")
        ok = sums.get(name + "-gerbers.zip") == fab_jlcpcb.sha256(os.path.join(folder, zips[0])); rep.add(G, ok, f"the zip is {'' if ok else 'NOT '}the one of the summary ({why})")
        bad = [n for n in sorted(set(mine) | set(sums)) if n not in (f, name + "-gerbers.zip") and (n not in mine or sums.get(n) != fab_jlcpcb.sha256(os.path.join(folder, n)))]
        rep.add(G, not bad, f"the other files of production/{p}/ are those of the summary ({why})" if not bad else f"production/{p}/: missing, edited or foreign: {bad} (move a foreign one out of the folder first) -- {redo}"); return
    with tempfile.TemporaryDirectory(prefix="again_") as tmp:
        try: _, problems = fab_jlcpcb.make(p, tmp)
        except SystemExit as e: problems = [str(e)[:300]]
        rep.add(G, not problems, "exported again: file set, hole counts, placements and drawing texts are consistent" if not problems else f"exported again: {listed(problems, 3)}")
        z = os.path.join(tmp, name + "-gerbers.zip"); new = {n: zipfile.ZipFile(z).read(n) for n in zipfile.ZipFile(z).namelist()} if os.path.exists(z) else {}; diff = []
        for n in sorted(set(have) | set(new)):
            if n not in have or n not in new: diff.append(f"{n[n.rfind('-') + 1:]} {'missing' if n not in have else 'does not belong there'}"); continue
            A, B = plain(n, have[n]), plain(n, new[n])
            if A != B: diff.append(f"{n[n.rfind('-') + 1:]}: {len(set(A) ^ set(B)) or 'the order of'} lines differ")
        rep.add(G, bool(new) and not diff, f"{len(have)} Gerber and drill files in the zip, each identical with a fresh export of this board (0 lines differ)" if new and not diff else f"the zip is NOT this board: {listed(diff)} -- {redo}")
        rest = [n for n in sorted(os.listdir(tmp)) if not n.endswith(".zip")]; read = lambda d, n: plain(n, open(os.path.join(d, n), "rb").read())
        old = [n for n in rest if n not in mine or read(folder, n) != read(tmp, n)]; extra = sorted(set(mine) - set(rest))
        wrong = [f"older than the board, edited or missing: {old}"] * bool(old) + [f"does not belong there: {extra} (move that out of the folder first)"] * bool(extra)
        rep.add(G, bool(rest) and not wrong, f"the other {len(rest)} files of production/{p}/ (drawings, pictures, README, summary{', placement file' if p == 'smd' else ''}) are of this board too" if rest and not wrong
                else f"production/{p}/: {'; '.join(wrong)} -- {redo}")

def check_copper(rep, ctx):
    """The zip on its own, as the board house's electrical test sees it: copper drawn from the Gerber files, joined by the holes of
    PTH.drl, against the nets of the schematic. check_package compares with a second export by the SAME script: what that script
    does wrong (a layer in the other one's file, no part names, a plot option) is in both. Here nothing of it is used."""
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy import ndimage
    pcbnew, b = ctx.pcbnew, ctx.board; folder = os.path.join(ROOT, "production", ctx.profile); PX, M = 0.04, 2.0      # mm per pixel; margin
    zips = [n for n in sorted(os.listdir(folder)) if n.endswith(".zip")] if os.path.isdir(folder) else []
    if len(zips) != 1: rep.add("order package", False, "the copper of the Gerber files was not looked at: there is not exactly one zip, see above"); return
    zf = zipfile.ZipFile(os.path.join(folder, zips[0])); names = zf.namelist()
    ends = ("F_Cu.gtl", "In1_Cu.g2", "In2_Cu.g3", "B_Cu.gbl"); text = lambda e: "".join(zf.read(n).decode() for n in names if n.endswith("-" + e))
    box = b.GetBoardEdgesBoundingBox(); size = [int((v / 1e6 + 2 * M) / PX) for v in (box.GetWidth(), box.GetHeight())]; P = lambda x, y: ((x + M) / PX - 0.5, (y + M) / PX - 0.5)
    double = sorted({n for n in names if names.count(n) > 1} | {n for n in names if sum(m.endswith(n[n.rfind("-"):]) for m in names) > 1})
    def draw(t):
        """Copper of one file as a picture, and the points it names. Only what fab_jlcpcb.py writes is understood; anything else stops the check."""
        im = Image.new("1", size); d = ImageDraw.Draw(im); pts = set(); x = y = 0.0; now, area, kind = None, None, 1
        if "%FSLAX46Y46*%" not in t or "%MOMM*%" not in t or re.search(r"%LPC|^G0[23]", t, re.M): raise ValueError("a Gerber command this check does not know")
        tools = {n: (k, [float(v) for v in a.split("X")]) for n, k, a in re.findall(r"%ADD(\d+)([A-Za-z]+),([^*]*)\*%", t)}
        def line(x0, y0, x1, y1, r):
            for u, v in ((x0, y0), (x1, y1)): (u, v), q = P(u, v), r / PX; d.ellipse([u - q, v - q, u + q, v + q], fill=1)
            l = math.dist((x0, y0), (x1, y1))
            if l: u, v = (y0 - y1) / l * r, (x1 - x0) / l * r; d.polygon([P(x0 + u, y0 + v), P(x1 + u, y1 + v), P(x1 - u, y1 - v), P(x0 - u, y0 - v)], fill=1)
        def flash(x, y, k, v):
            if k == "C": return line(x, y, x, y, v[0] / 2)
            if k == "O": r = min(v[:2]) / 2; return line(x - v[0] / 2 + r, y - v[1] / 2 + r, x + v[0] / 2 - r, y + v[1] / 2 - r, r)
            if k not in ("R", "RoundRect"): raise ValueError(f"a Gerber aperture this check does not know: {k}")
            r, c = (v[0], [(v[i], -v[i + 1]) for i in (1, 3, 5, 7)]) if k == "RoundRect" else (0.0, [(i * v[0] / 2, j * v[1] / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            d.polygon([P(x + i, y + j) for i, j in c], fill=1); [line(x + i, y + j, x + e, y + f, r) for (i, j), (e, f) in zip(c, c[1:] + c[:1]) if r]
        for w in re.findall(r"^(G36|G37|D\d\d+|(?:G01)?(?:X-?\d+)?(?:Y-?\d+)?(?:D0[123])?)\*", t, re.M):
            if w == "G36": area = []
            elif w == "G37": [d.polygon([P(*q) for q in c], fill=1) for c in area if len(c) > 2]; area = None
            elif re.fullmatch(r"D\d\d+", w) and int(w[1:]) > 9: now = tools[w[1:]]
            else:
                u, v, k = re.fullmatch(r"(?:G01)?(?:X(-?\d+))?(?:Y(-?\d+))?(?:D0([123]))?", w).groups()
                if not (u or v or k): continue
                x0, y0 = x, y; x = int(u) / 1e6 if u else x; y = -int(v) / 1e6 if v else y; kind = int(k) if k else kind; pts.add((round(x, 2), round(y, 2)))
                if area is not None: area.append([(x, y)]) if kind == 2 else area[-1].append((x, y))
                elif kind == 3: flash(x, y, *now)
                elif kind == 1 and now[0] == "C": line(x0, y0, x, y, now[1][0] / 2)
                elif kind == 1: raise ValueError(f"a track drawn with a Gerber aperture {now[0]}")
        return np.array(im), pts
    # a. what hangs together. Pieces of copper of all layers are numbered through; a hole joins those it goes through
    link, first, label, points = [], [], [], []
    for e in ends: im, pts = draw(text(e)); l, n = ndimage.label(im); first.append(len(link)); link += range(len(link), len(link) + n + 1); label.append(l); points.append(pts)
    def root(i):
        while link[i] != i: i = link[i]
        return i
    at = lambda x, y: tuple(int(round(v)) for v in P(x, y)); around = lambda x, y: [(round(x + i / 100, 2), round(y + j / 100, 2)) for i in (0, -1, 1) for j in (0, -1, 1)]; hole = {}
    for x, y, dia in holes_of(text("PTH.drl")):
        i, j = at(x, y); q = int(dia / 2 / PX) + 4; dy, dx = np.mgrid[-q:q + 1, -q:q + 1]; ring = np.abs(np.hypot(dy, dx) - dia / 2 / PX - 1.2) < 0.8
        met = [first[k] + int(s) for k, l in enumerate(label) for s in np.unique(l[j + dy[ring], i + dx[ring]]) if s]
        for m in met[1:]: link[root(m)] = root(met[0])
        if met: hole[round(x, 2), round(y, 2)] = met[0]
    nets, piece, bad, n = ctx.net.pins, {}, [], 0
    for fp in b.GetFootprints():
        for q in fp.Pads():
            net = nets.get((fp.GetReference(), q.GetNumber()))
            if net is None or q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue
            x, y = q.GetPosition().x / 1e6, q.GetPosition().y / 1e6; i, j = at(x, y); s = label[0][j, i]
            k = next((hole[h] for h in around(x, y) if h in hole), None) if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else first[0] + int(s) if s else None; n += 1
            if k is None: bad.append(f"{fp.GetReference()}.{q.GetNumber()} has no copper"); continue
            piece.setdefault(net, {}).setdefault(root(k), []).append(f"{fp.GetReference()}.{q.GetNumber()}")
    whose = {}
    for net, parts in piece.items():
        if len(parts) > 1: bad.append(f"{net} is open at {min(parts.values(), key=len)[:3]}")
        for r in parts: whose.setdefault(r, []).append(net)
    bad += [" and ".join(v) + " are one piece of copper" for v in whose.values() if len(v) > 1]
    rep.add("order package", n > 300 and not bad, f"the Gerber copper by itself, joined by the holes of PTH.drl: {n} pads hang together in {len(whose)} nets as the schematic has them, no open connection, no short" if n > 300 and not bad
            else f"the Gerber copper is not the schematic: {listed(bad, 6)}")
    # b. each layer in its own file, and the part names printed
    near = lambda S, x, y: any(q in S for q in around(x, y)); lost, n = [f"twice in the zip: {d}" for d in double], 0
    for l, S in zip((pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu), points):
        q = [v for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == l for v in (t.GetStart(), t.GetEnd())]
        for z in b.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(l): f = z.GetFilledPolysList(l); q += [f.Outline(i).CPoint(j) for i in range(f.OutlineCount()) for j in range(f.Outline(i).PointCount())]
        off = sum(not near(S, v.x / 1e6, v.y / 1e6) for v in q); n += len(q)
        if off or not q: lost.append(f"{off} of {len(q)} track ends and corners of {b.GetLayerName(l)} are not in its file")
    ink = [(int(x) / 1e6, -int(y) / 1e6) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)D0[12]\*", text("F_Silkscreen.gto"), re.M)]; said = 0
    for fp in b.GetFootprints():
        t = fp.Value() if fp.GetReference().startswith("TP_") else fp.Reference()
        if not t.IsVisible(): continue
        r = t.GetBoundingBox(); said += 1
        if sum(r.GetLeft() <= x * 1e6 <= r.GetRight() and r.GetTop() <= y * 1e6 <= r.GetBottom() for x, y in ink) < 2 * len(t.GetText()): lost.append(f"{fp.GetReference()}: no name on the silkscreen")
    rep.add("order package", said > 100 and not lost, f"each layer is in its own Gerber file ({n} track ends and corners of copper areas), {said} part names are printed" if said > 100 and not lost else f"Gerber files: {listed(lost, 6)}")

def check_classa(rep, ctx):
    """The Class-A sheet is a study: nobody may buy or build from it (its parts would end up on the real board)."""
    d = os.path.dirname(ctx.sch); sheet = os.path.join(ROOT, "kicad", "power_amp_classa.kicad_sch")
    if not os.path.exists(sheet): return
    own = set(re.findall(r'\(property "Reference" "([A-Za-z]\w*_\w+)"', open(sheet).read())) - set(ctx.vals)
    used = [f for f in sorted(os.listdir(d)) if f.endswith(".kicad_sch") and f != "power_amp_classa.kicad_sch" and "power_amp_classa" in open(os.path.join(d, f)).read()]
    text = {p: open(os.path.join(ROOT, p)).read() for p in (*bom_paths(ctx.profile), "production/smd/bom-jlcpcb.csv") if os.path.exists(os.path.join(ROOT, p))}
    bad = used + [f"{r} in {p}" for r in sorted(own) for p, t in text.items() if re.search(rf"\b{r}\b", t)] + [f"{r} on the board" for r in own if ctx.board.FindFootprintByReference(r)]
    rep.add("parts lists", bool(own) and not bad, f"the Class-A study is not ordered: no sheet of this board uses it, its own parts ({', '.join(sorted(own))}) are on no list" if own and not bad else f"the Class-A study has got into the order: {bad or 'sheet not readable'}")

def run(rep, ctx):
    check_lists(rep, ctx); check_classa(rep, ctx); check_fit(rep, ctx)
    if ctx.profile == "smd": check_jlc(rep, ctx)
    check_package(rep, ctx); check_copper(rep, ctx)
