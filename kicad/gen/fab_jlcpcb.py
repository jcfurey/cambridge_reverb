#!/usr/bin/env python3
"""Make the order package of one board from the ROUTED board file:

    python3 kicad/gen/fab_jlcpcb.py                  # production/smd: the board JLCPCB assembles
    python3 kicad/gen/fab_jlcpcb.py --profile tht    # production/tht: bare board, all parts by hand

    NAME-gerbers.zip         Gerbers (4 copper layers, mask, paste, silk, outline) + Excellon drill files. As long as the
                             gate has not passed this board it is called NAME-gerbers-NOT-VERIFIED.zip; build.sh PROFILE
                             --no-route makes the package, runs the gate and gives it its name
    NAME-cpl.csv             smd only: pick-and-place file in JLCPCB's format
    NAME-assembly.pdf        drawing of the parts YOU solder, with values; parts not to be fitted crossed out
    NAME-assembly-smd.pdf    smd only: the same for the parts JLCPCB places (for measuring and fault finding)
    NAME-view-*.svg          pictures to hold beside JLCPCB's viewer: top, bottom, each copper layer
    NAME-fab-summary.json    sizes, counts, KiCad version, checksums of the board file and of every file here
    README.md                what to order and how, written from the same data
    (bom-jlcpcb.csv, the assembly BOM, comes from gen_bom.py --jlc and must exist before)

It refuses a board that has a DRC error or an open connection. The same board gives the same
files byte for byte (KiCad's dates are taken out), so order_checks.py can make the package once
more and compare: what lies in production/ is this board and not an older one (errata #57).
"""
import sys, os, csv, re, json, hashlib, zipfile, subprocess, shutil, tempfile, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path: sys.path.insert(0, HERE)
BOARDS = {"smd": ("kicad/smd/cambridge_reverb_smd.kicad_pcb", "cambridge_reverb_smd"),
          "tht": ("kicad/cambridge_reverb.kicad_pcb", "cambridge_reverb_tht")}
LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "F.Mask", "B.Mask", "Edge.Cuts"]
VIEWS = [("top", ["F.SilkS,F.Mask,Edge.Cuts"]), ("bottom", ["B.SilkS,B.Mask,Edge.Cuts", "--mirror"])] + \
        [(l.replace(".", "_"), [l + ",Edge.Cuts", "--black-and-white"]) for l in LAYERS[:4]]
BRING_UP = "production/BRING-UP.md"        # the first tests and their order: where the README sends the builder

# Footprint name -> degrees to add to KiCad's angle, because JLCPCB's library may draw the part turned.
# Read from the library drawings themselves (EasyEDA footprint of the LCSC number, 2026-12-23; mm, x to the
# right, y up, part not rotated) and compared with the pads of KiCad's footprint:
#   SOT-23   C2830807 MMBF5457, C20526 MMBT3904   pin 1 (+1.0, -0.95)  2 (+1.0, +0.95)  3 (-1.0, 0): KiCad's turned by 180
#            C891686 MMBFJ113 (2026-12-24)         the same
#   SMA      C95872 M7                             K (-2.2, 0)  A (+2.2, 0): as in KiCad
#   0805     C17414, C28233                        1 (-1.0, 0)  2 (+1.0, 0): as in KiCad
#   1206     C1848, C50254, C170182, C7500389      1 (-1.6, 0)  2 (+1.6, 0): as in KiCad
#   SOD-123  C81598, C2099 1N4148W (2026-12-24)     K (-1.7, 0)  A (+1.7, 0): as in KiCad
#   SOD-523  C20615818 H5VND5B                     pads as KiCad's at the same angle, 0.00 mm off. The part works in both directions
# order_checks.py puts these pins on the board's pads with the finished file: a second, separate look.
ROTATION_FIX = [(r"^SOT-23", 180), (r"^D_SMA$", 0), (r"^(R|C)_(0805|1206)_", 0), (r"^D_SOD-(523|123)$", 0)]

def run(cmd):
    # an empty settings folder: the owner's colour theme must not end up in the pictures
    with tempfile.TemporaryDirectory(prefix="kicfg_") as cfg:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, KICAD_CONFIG_HOME=cfg))
    if r.returncode != 0:
        sys.exit("FAILED: " + " ".join(cmd) + "\n" + r.stdout[-2000:])
    return r.stdout

def sha256(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()

def undate(data):
    """Take KiCad's creation dates out of a Gerber, drill, SVG or PDF file (bytes -> bytes)."""
    data = re.sub(rb"^(G04|;) #@! TF\.CreationDate,[^\n]*\n", b"", data, flags=re.M)
    data = re.sub(rb"^((?:G04 Created by|; DRILL file) [^\n]*?) date \d{4}-[^*\n]*", rb"\1", data, flags=re.M)
    data = re.sub(rb"<title>SVG Image created as (\S+)\.svg date [^<]*</title>", rb"<title>\1</title>", data)
    return re.sub(rb"/CreationDate \(D:(\d+)[^)]*\)", lambda m: b" " * len(m.group(0)), data)      # same length: the PDF's index counts bytes

def drc_gate(pcb):
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f: tmp = f.name
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", tmp, pcb], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open(tmp)); os.remove(tmp)
    errs = [v for v in d.get("violations", []) if v["severity"] == "error"]
    return len(d.get("unconnected_items", [])), len(errs), len(d.get("violations", [])) - len(errs)

def rotation_fix(package):
    for pat, deg in ROTATION_FIX:
        if re.search(pat, package):
            return deg
    raise SystemExit(f"no JLCPCB rotation rule for package {package!r}: add it to ROTATION_FIX after checking JLCPCB's library")

def cpl(pcb, out_csv):
    """kicad-cli position file (top, SMD, DNP excluded) -> JLCPCB CPL."""
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f: tmp = f.name
    run(["kicad-cli", "pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm",
         "--smd-only", "--exclude-dnp", "-o", tmp, pcb])
    rows = list(csv.DictReader(open(tmp))); os.remove(tmp)
    out = []
    for r in rows:
        if r["Ref"].startswith("FID"):                 # fiducials are copper, not parts
            continue
        rot = (float(r["Rot"]) + rotation_fix(r["Package"])) % 360
        out.append([r["Ref"], f"{float(r['PosX']) + 0:.4f}mm", f"{float(r['PosY']) + 0:.4f}mm", "Top", f"{rot:g}"])
    out.sort(key=lambda r: r[0])
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); w.writerows(out)
    return out

def gerbers(pcb, zip_path):
    """Export all layers and the drill files into a zip -> {file name: text} as they lie in it."""
    tmp = tempfile.mkdtemp(prefix="gerb_")
    run(["kicad-cli", "pcb", "export", "gerbers", "-o", tmp + "/", "--layers", ",".join(LAYERS),
         "--no-x2", "--no-netlist", "--subtract-soldermask", pcb])
    run(["kicad-cli", "pcb", "export", "drill", "-o", tmp + "/", "--format", "excellon", "--drill-origin", "absolute",
         "--excellon-separate-th", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
         "--excellon-oval-format", "alternate", pcb])
    files = {f: undate(open(os.path.join(tmp, f), "rb").read()) for f in sorted(os.listdir(tmp)) if not f.endswith(".gbrjob")}
    shutil.rmtree(tmp)
    if os.path.exists(zip_path): os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f, data in files.items():
            i = zipfile.ZipInfo(f, (1980, 1, 1, 0, 0, 0))       # no file times: the same board gives the same zip
            i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(i, data)
    return {f: d.decode("utf-8", "replace") for f, d in files.items()}

def hits(txt): return len(re.findall(r"^X-?[\d.]+Y-?[\d.]+", txt, re.M))     # drilled holes of an Excellon file

def views(pcb, base):
    for tag, (layers, *opt) in VIEWS:
        f = f"{base}-view-{tag}.svg"
        run(["kicad-cli", "pcb", "export", "svg", "-o", f, "--layers", layers, *opt, "--exclude-drawing-sheet", "--page-size-mode", "2", pcb])
        data = undate(open(f, "rb").read())                   # KiCad's pale yellow and pink on a white page: silkscreen and outline black, bare pads copper
        data = re.sub(rb"#(F2EDA1|E8B2A7|D0D2CD)\b", b"#000000", data); data = re.sub(rb"#(D864FF|02FFEE)\b", b"#D9A050", data).replace(b"opacity:0.4000", b"opacity:1.0000")
        open(f, "wb").write(data)

# ---- assembly drawing ------------------------------------------------------------------
def drawing(pcb, out_pdf, title, legend, label, crossed, chips=()):
    """One A4 page, as large as it goes. label = {ref: value}: these parts carry their name and value INSIDE
    their outline, so it is clear which part is meant; where that is too small to read on paper it stands beside
    the part, if there is room. The refs in `chips` are smaller still: the name stands where the silkscreen has
    it, only the value is in the outline. All other parts are thin outlines without a name. `crossed` = parts
    that must not be fitted. Returns the pairs of texts whose ink touches (not their boxes: under a name like
    C_in_pre there is room for the next one)."""
    import pcbnew
    mm, iu, V = pcbnew.ToMM, pcbnew.FromMM, lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    b = pcbnew.LoadBoard(pcb); fab = pcbnew.F_Fab; ink = []; small = []; tiny = []; covers = {}
    e = b.GetBoardEdgesBoundingBox(); w, hh, x, y = mm(e.GetWidth()), mm(e.GetHeight()), mm(e.GetCenter().x), mm(e.GetCenter().y)
    scale = int(min(277 / w, 172 / hh) * 20) / 20             # A4 with a margin the printer can keep
    def text(s, x, y, h, angle=0.0, own="", like=None):
        """Add a text (centred, or placed like the silkscreen text `like`) -> it, and (whose, its box, its ink)."""
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(fab)
        t.SetTextSize(like.GetTextSize() if like else V(h, h)); t.SetTextThickness(iu(0.13 * h))
        t.SetPosition(V(x, y)); t.SetTextAngleDegrees(angle)
        t.SetHorizJustify(like.GetHorizJustify() if like else pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(like.GetVertJustify() if like else pcbnew.GR_TEXT_V_ALIGN_CENTER); b.Add(t)
        shape = t.GetEffectiveTextShape(); q = shape.BBox(); return t, (own or s, mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()), shape)
    def width(s):                                             # of a text 1 mm high
        t, q = text(s, 0, 0, 1.0); b.Delete(t); return q[3] - q[1]
    def hit(p, q, by=0.05): return min(p[3], q[3]) - max(p[1], q[1]) > by and min(p[4], q[4]) - max(p[2], q[2]) > by
    def seg(x0, y0, x1, y1):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(fab); s.SetWidth(iu(0.12)); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); b.Add(s)
    def put_lines(ref, lines, cx, cy, h, up=False):
        return [text(s, cx + (d if up else 0), cy + (0 if up else d) - 0.06 * h, h, 90.0 if up else 0.0, f"{ref}:{s}")
                for i, s in enumerate(lines) for d in [(i - (len(lines) - 1) / 2) * 1.45 * h]]
    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference(); named = ref in label; rt, vt = fp.Reference(), fp.Value()
        pads = fp.GetFPIDAsString().split(":")[-1].startswith(("WirePad", "TestPoint"))        # these keep their silkscreen texts
        texts = [t for t in fp.GraphicalItems() if t.GetClass() == "PCB_TEXT"]; kept = []
        for t in texts + [rt, vt]:
            if t.IsVisible() and t.GetLayer() == pcbnew.F_SilkS and (pads or named and (t is not rt or ref in chips) and t is not vt):
                kept.append(text(t.GetText(), mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetTextHeight()), t.GetDrawRotation().AsDegrees(), f"{ref}:{t.GetText()}", t)[1])
            t.SetVisible(False)                               # KiCad's own F.Fab names are gone too: with the silkscreen's they printed every name twice
        shapes = [s for s in fp.GraphicalItems() if s.GetClass() == "PCB_SHAPE" and s.GetLayer() == fab]
        for s in shapes: s.SetWidth(iu(0.15 if named and ref not in chips else 0.05))
        ink += kept; q = [s.GetBoundingBox() for s in shapes] + [k.GetBoundingBox() for k in fp.Pads()]
        if q: covers[ref] = (ref, min(mm(k.GetLeft()) for k in q), min(mm(k.GetTop()) for k in q), max(mm(k.GetRight()) for k in q), max(mm(k.GetBottom()) for k in q))
        if pads and ref in crossed:                           # JP_BR: only pads, but the most dangerous link of all
            q = fp.Pads()[0].GetBoundingBox(); [q.Merge(k.GetBoundingBox()) for k in fp.Pads()]
            x0, y0, x1, y1 = (mm(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))
            seg(x0, y0, x1, y1); seg(x0, y1, x1, y0); ink.append(text("DNP", (x0 + x1) / 2, y0 - 1.0, 1.3, own=ref + ":DNP")[1])
        if not named: continue
        bb = [s.GetBoundingBox() for s in shapes] + ([q.GetBoundingBox() for q in fp.Pads()] if ref in chips or not shapes else [])
        x0, x1 = min(mm(q.GetLeft()) for q in bb), max(mm(q.GetRight()) for q in bb)
        y0, y1 = min(mm(q.GetTop()) for q in bb), max(mm(q.GetBottom()) for q in bb)
        body = [mm(q.GetCenter().x) for s, q in zip(shapes, bb) if s.GetShape() == pcbnew.SHAPE_T_CIRCLE]
        if body and fp.GetFPIDAsString().endswith("_Vertical") and x1 - x0 > 1.5 * (y1 - y0):      # a standing resistor: the texts stand beside its body, over and
            r = (y1 - y0) / 2; left = body[0] < (x0 + x1) / 2                                       # under the free lead, not across the circle (2.2k read like .2k)
            x0, x1, y0, y1 = (body[0] + r, x1 + 0.9, y0 - 0.35, y1 + 0.35) if left else (x0 - 0.9, body[0] - r, y0 - 0.35, y1 + 0.35)
        cx, cy, W, H = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 0.3, y1 - y0 - 0.2
        lines = [label[ref]] if ref in chips else [ref, label[ref]]
        up = H > 1.3 * W                                      # a narrow upright part: turn the text
        if up: W, H = H, W
        h = min([1.3] + [W / width(s) for s in lines] + [H / (1.45 * len(lines) + 0.05)])
        if ref in chips and h < 0.45: small.append(f"{ref} {label[ref]}"); continue             # not legible: into the legend
        while True:
            put = put_lines(ref, lines, cx, cy, h, up)
            if h < 0.5 or not any(hit(q, k) for _, q in put for k in kept): break
            for t, _ in put: b.Delete(t)
            h *= 0.92                                         # make room for a text of the silkscreen inside the outline
        ink += [q for _, q in put]
        if ref in crossed: seg(x0, y0, x1, y1); seg(x0, y1, x1, y0)
        if ref not in chips and h * scale < 1.1: tiny.append((ref, lines, put))
    for ref, lines, put in tiny:                              # beside the part, 1.2 mm high on the paper: right, left, below, above
        h = 1.2 / scale; tw, th = max(width(s) for s in lines) * h, 1.45 * len(lines) * h; _, x0, y0, x1, y1 = covers[ref]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rest = [k for k in ink if not any(k is q for _, q in put)] + [q for r, q in covers.items() if r != ref]
        for px, py in ((x1 + 0.5 + tw / 2, cy), (x0 - 0.5 - tw / 2, cy), (cx, y1 + 0.3 + th / 2), (cx, y0 - 0.3 - th / 2)):
            new = put_lines(ref, lines, px, py, h)
            if abs(px - x) + tw / 2 < w / 2 - 0.5 and abs(py - y) + th / 2 < hh / 2 - 0.5 and not any(hit(q, k, -0.1 if k[0].startswith(ref + ":") else -0.8) for _, q in new for k in rest):
                ink = [k for k in ink if not any(k is q for _, q in put)] + [q for _, q in new]
                for t, _ in put: b.Delete(t)
                break
            for t, _ in new: b.Delete(t)
    text(f"{title}   (scale {scale:g} : 1)", x, y - hh / 2 - 5, 2.0)
    if small: legend += ["Too small for a value: " + ", ".join(small) + "."]
    for i, s in enumerate(legend): text(s, x, y + hh / 2 + 3.5 + 2.6 * i, min(1.5, (w - 4) / width(s)))
    tmp = tempfile.mkdtemp(prefix="asm_")
    pc = pcbnew.PLOT_CONTROLLER(b); po = pc.GetPlotOptions()
    po.SetOutputDirectory(tmp); po.SetPlotFrameRef(False); po.SetScale(scale); po.SetBlackAndWhite(True)
    po.SetSketchPadsOnFabLayers(True); po.SetSketchPadLineWidth(iu(0.05)); po.m_PDFFrontFPPropertyPopups = po.m_PDFBackFPPropertyPopups = False
    pc.SetLayer(fab); pc.OpenPlotfile("a", pcbnew.PLOT_FORMAT_PDF, title)
    for l in (fab, pcbnew.Edge_Cuts): pc.SetLayer(l); pc.PlotLayer()
    pc.ClosePlot()
    data = undate(open(os.path.join(tmp, os.listdir(tmp)[0]), "rb").read()); shutil.rmtree(tmp)
    open(out_pdf, "wb").write(data)
    return [f"{p[0]} / {q[0]}" for i, p in enumerate(ink) for q in ink[i + 1:] if p[0].split(":")[0] != q[0].split(":")[0] and hit(p, q, -0.05) and p[5].Collide(q[5], iu(0.05))]

def drawings(profile, pcb, base, comps, placed):
    """The assembly drawing(s) of a board -> list of texts that touch each other."""
    legend = "Crossed out, DNP = do not fit. Square pad = pin 1: plus of an electrolytic, cathode (K) of a diode or LED, notch end of an IC. Small parts: the name is beside them."
    name = os.path.basename(base); val = {}
    for c in comps:
        if c["libsym"] in ("TP", "PWR_FLAG") or c["fp"].split(":")[-1].startswith("WirePad"): continue
        val[c["ref"]] = "DNP" if "(opt)" in c["value"] else c["value"]
    dnp = {c["ref"] for c in comps if "(opt)" in c["value"]}
    chips = placed | {c["ref"] for c in comps if c["ref"] in dnp and re.search(r":[RC]_\d{4}_", c["fp"])}
    bad = drawing(pcb, base + "-assembly.pdf", f"{name}: the parts you solder" if profile == "smd" else f"{name}: all parts",
                  [legend] + (["Thin outlines without a name: placed by JLCPCB."] if profile == "smd" else []), {r: v for r, v in val.items() if r not in chips}, dnp)
    if profile == "smd":
        bad += drawing(pcb, base + "-assembly-smd.pdf", f"{name}: the parts JLCPCB places", ["Crossed out, DNP = do not fit. Thin outlines without a name: soldered by hand."],
                       {r: v.split("/")[0] for r, v in val.items() if r in chips}, dnp, chips)
    return bad

def board_facts(pcb):
    import pcbnew
    b = pcbnew.LoadBoard(pcb)
    bb = b.GetBoardEdgesBoundingBox()
    pth = sum(1 for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)
    npth = sum(1 for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    segs = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
    smt = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    return dict(w=pcbnew.ToMM(bb.GetWidth()), h=pcbnew.ToMM(bb.GetHeight()), x0=pcbnew.ToMM(bb.GetLeft()), y0=pcbnew.ToMM(bb.GetTop()),
                layers=b.GetCopperLayerCount(), thickness=pcbnew.ToMM(b.GetDesignSettings().GetBoardThickness()), pth=pth, npth=npth, vias=len(vias),
                via_in_pad=sum(p.GetEffectiveShape(p.GetPrincipalLayer()).Collide(v.GetPosition(), v.GetWidth() // 2) for p in smt for v in vias),
                fiducials=sum(fp.GetReference().startswith("FID") for fp in b.GetFootprints()),
                min_via_drill=min(pcbnew.ToMM(v.GetDrill()) for v in vias), min_via_dia=min(pcbnew.ToMM(v.GetWidth()) for v in vias),
                min_track=min(pcbnew.ToMM(t.GetWidth()) for t in segs),
                min_hole=min(pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)) for fp in b.GetFootprints() for p in fp.Pads() if p.GetDrillSize().x > 0))

# ---- README ------------------------------------------------------------------------------
QUOTE_READ = "2026-12-24"
def table(head, rows):
    return "\n".join("| " + " | ".join(r) + " |" for r in [head, ["---"] * len(head)] + rows) + "\n"

def order_options(f, assembly):
    """(option, choice), in the order of the page. All names stand in the public texts of the quote page (read on QUOTE_READ).
    What has to fit the board, typed here or not, is compared with it by order_checks.py."""
    o = [("Base Material / Layers / Dimensions", f"FR-4 / {f['layers']} / {f['w']:.0f} × {f['h']:.0f} mm"), ("PCB Qty", "5"), ("Different Design / Delivery Format", "1 / Single PCB"), ("PCB Thickness", f"{f['thickness']:g} mm"), ("PCB Color", "Green"),
         ("Surface Finish", "LeadFree HASL, about $5.50 more than the preset with lead (ENIG works too and costs more)"), ("Outer Copper Weight", "1 oz"), ("Inner Copper Weight", "0.5 oz, the default"),
         ("Specify Stackup", "Yes: a window opens. Choose the next line in it, then \"Confirm\" (no extra charge)"),
         ("Layer Stackup", "**JLC04161H-7628**, what they take for 1.6 mm anyway. The ground rules are made for its 0.21 mm prepreg: no other stack-up"),
         ("Layer Sequence", "L1 = `F_Cu`, L2 = `In1_Cu`, L3 = `In2_Cu`, L4 = `B_Cu`"), ("Via Covering", "Plugged: preset for 4 layers, no extra charge (\"Tented\" is grey there). Not Untented"),
         ("Min via hole size/diameter", f"the class with 0.3 mm / 0.4 mm or larger, no extra charge (smallest here: {f['min_via_drill']:g} mm / {f['min_via_dia']:g} mm)"),
         ("Mark on PCB", "**Remove Mark**. (The text JLCJLCJLCJLC as a place for the order number ended in May 2026; there is none on this board)"),
         ("Electrical Test", "Flying Probe Fully Test"), ("Gold Fingers / Castellated Holes", "No / No"),
         ("Confirm Production file", "**Yes** ($1.05), and also **\"Do not confirm automatically\"**: else they go on by themselves after 48 hours"),
         ("Product Description", "for the customs: whatever comes nearest to an audio amplifier")]
    if assembly:
        o += [("PCB Assembly", "on"), ("PCBA Type", "Economic"), ("Assembly Side", "Top Side"), ("PCBA Qty", "2: nobody has tested this design yet (5 only if you want to use them all: see \"What it costs\")"), ("Tooling holes", "Added by JLCPCB"),
              ("Parts Selection", "By Customer: the files name every part. (By JLCPCB costs a fee, and they choose)"),
              ("Confirm Parts Placement", "**Yes** ($0.45), and also **\"Do not confirm automatically\"**: else they go on by themselves after 72 hours")]
    return table(["Option", "Choose"], [[a, b] for a, b in o])

def hand_table(got):
    by = {}
    for r in sorted(got):
        by.setdefault(" + ".join(p["what"] for p in got[r]), []).append(f"`{r}`")
    return table(["What", "Where"], [[w, ", ".join(rs)] for w, rs in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))])

def readme(profile, f, comps, got, bom, name):
    """The README.md of the package: sizes, counts and prices come from the board, the parts lists and the price snapshot. The order options and the advice are typed here."""
    import jlc_parts, jlc_cost, hand_parts
    smd = profile == "smd"; suffix = "-smd" if smd else ""; k = f"kicad/{'smd/' if smd else ''}"
    got = {r: ps for r, ps in got.items() if ps[0]["group"] == hand_parts.G_BOARD}                    # not the controls on the panel
    links = [r for r, (src, _) in hand_parts.not_bought(profile).items() if src == "wire" and r != "J_CHS"]
    way = lambda *ends: ", ".join(f"`{c['ref']}`" for c in comps if (c["fp"] or "").endswith(ends))      # parts JLCPCB places that have a direction
    diodes, transistors, esd = way("D_SMA", "D_SOD-123"), way(":SOT-23", "SOT-23_MMBT3904_as_EBC"), way("D_SOD-523")
    dnp = sorted(c["ref"] for c in comps if "(opt)" in c["value"]); tps = sum(c["libsym"] == "TP" for c in comps)
    t = f"# Order package: {'mixed SMD/THT' if smd else 'hand-soldered (THT)'} board (`{k}`, {f['w']:.0f} × {f['h']:.0f} mm, {f['layers']} layers)\n\n"
    t += (f"Every file here, this one too, is written by {'`kicad/gen/fab_jlcpcb.py` and `gen_bom.py`' if smd else '`kicad/gen/fab_jlcpcb.py --profile tht`'}: do not edit them.\n"
          f"`python3 kicad/gen/verify.py {profile}` makes them once more and fails if one is not what the board gives now.\n"
          f"Rebuild everything with `kicad/gen/build.sh {profile}`. A zip whose name ends in `-NOT-VERIFIED` has not passed the last check, or nobody has run it yet: do not order from it.\n\n")
    t += (f"**No board of this design has been built or measured yet.** Finish and test one (`{BRING_UP}`) before you fit parts to the others.\n\n" if smd else
          "**This is not the board that is meant to be ordered** (that is `production/smd/`): it is the same circuit on a larger board for anyone who\n"
          "wants to solder everything by hand. Nothing of it has been built or measured either.\n\n")
    files = [[f"`{name}-gerbers.zip`", f"{len(f['gerber_files'])} files: `F_Cu` (signal + ground pour), `In1_Cu` (ground plane), `In2_Cu` (signal), `B_Cu` (ground plane), mask, paste, silkscreen, `Edge_Cuts`, plated and unplated Excellon drill", "\"Add gerber file\""]]
    if smd: files += [["`bom-jlcpcb.csv`", f"Assembly BOM: {len(bom)} lines, {f['placements']} parts, an LCSC part number on every line", "PCB Assembly, \"Add BOM File\""],
                      [f"`{name}-cpl.csv`", f"Placement file: {f['placements']} parts, all on the top side; parts that are not fitted are left out", "PCB Assembly, \"Add CPL File\""]]
    else: t += "There is no parts list or placement file for JLCPCB: no part of this board is placed by a machine.\n\n"
    files += [[f"`{name}-assembly.pdf`", "Drawing of the parts you solder, with name and value; crossed out = do not fit", "print it"]]
    if smd: files += [[f"`{name}-assembly-smd.pdf`", "The same for the parts JLCPCB places", "for measuring and fault finding"]]
    files += [[f"`{name}-view-*.svg`", "`top`, `bottom` (seen from below), and each copper layer (seen from above)", "compare with JLCPCB's Gerber viewer"],
              [f"`{name}-fab-summary.json`", "Sizes, counts, KiCad version, checksums", "used by `verify.py`"]]
    t += table(["File", "What it is", "Where it goes"], files) + "\n"
    steps = [f"Open cart.jlcpcb.com/quote and add `{name}-gerbers.zip`.", "Set the options of the table below."]
    if smd: steps += ["Switch on \"PCB Assembly\", set its options, go on.", "Add `bom-jlcpcb.csv` and the placement file.",
                      "List of parts: every line must be found and in stock. Leave none out.",
                      "Placement preview: see that all parts lie on the board, nothing more. **Do not change the placement file because a part looks turned here**: JLCPCB calls this picture \"for reference only\"."]
    steps += ["Pay. Then wait for " + ("their two e-mails" if smd else "their e-mail") + ": see \"After you have paid\"."]
    t += "## Step by step\n\n" + "".join(f"{i}. {x}\n" for i, x in enumerate(steps, 1)) + "\n"
    t += f"## Order options\n\nNames as on JLCPCB's page on {QUOTE_READ}; some are shown only after the zip is uploaded.\n\n" + order_options(f, smd) + "\nLeave everything that is not named here as it is preset.\n\n"
    t += (f"Holes: {f['pth']} plated pads + {f['vias']} vias, {f['npth']} unplated. Smallest track {f['min_track']:g} mm, copper 0.5 mm away from the outline: nothing that costs extra. No impedance\n"
          "control, no blind or buried vias, no via in a pad, no edge plating.\n\n")
    if smd:
        m, two = jlc_cost.model(5), jlc_cost.model(2); low = min(bom, key=lambda r: jlc_parts.SNAP[r["LCSC Part #"]]["stock"]); part = {p["lcsc"]: p for p in jlc_parts.PARTS.values()}
        n_low = jlc_cost.billed(low["LCSC Part #"], 5 * len(low["Designator"].split(",")))[0]
        alts = [f"{p['comment']}: `{p['alt'][0]}` ({p['alt'][1]})" for r in bom for p in [part[r["LCSC Part #"]]] if p["alt"]]
        t += (f"## Before you pay: two things only you can check\n\n"
              f"1. **Stock and part numbers.** `python3 kicad/gen/jlc_parts.py --check` asks JLCPCB again, for each line: is it the right part, is it in stock?\n   On {jlc_parts.SNAPSHOT} every line was in stock; the lowest was {low['Comment']}\n"
              f"   (`{low['LCSC Part #']}`) with {jlc_parts.SNAP[low['LCSC Part #']]['stock']} pieces, five boards need {n_low}. Replacements of the same value, size and voltage, in stock on that day:\n"
              + "".join(f"   - {a}\n" for a in alts) +
              f"2. **The chassis.** The board needs {f['w']:.0f} × {f['h']:.0f} mm, 54 mm of height with 10 mm standoffs, and behind the edge with `IC_PA` a strip of 34 × 185 mm for the heatsink,\n   86 mm high with the air below it (smaller ones: `docs/05`). Nobody has measured the chassis or the original board yet: `docs/07-chassis-measurement.md`.\n\n")
        t += (f"## What it costs\n\nAssembly and its parts: about **${m['total']:.0f} for five boards** at the prices of {jlc_parts.SNAPSHOT} (fees ${m['fees']:.2f}, parts ${m['parts_cost']:.2f} with JLCPCB's minimum\n"
              f"quantities and losses; `python3 kicad/gen/jlc_cost.py`). **Not included:** {jlc_cost.NOT_IN}.\n"
              f"The bare boards are about {jlc_cost.BARE} (an estimate, no quote). For an address in the USA JLCPCB also collects the import fees in advance.\n"
              f"JLCPCB makes at least five boards but assembles as few as two of them: then about ${two['total']:.0f}. For a design that nobody has tested yet two are enough to begin with;\n"
              f"the other three may come back with tin on their pads (they can go through the same oven), so order five if you want to use them all.\n"
              f"{len(m['by']['extended'])} of the {m['lines']} lines are \"extended\" parts (${jlc_cost.EXT_FEE} loading fee each per order): {', '.join(c for c, _, _ in m['by']['extended'])}.\n\n")
    t += ("## After you have paid\n\nBoth files are in \"Order History\" when JLCPCB's engineers have made them. An order whose production has begun cannot be cancelled.\n\n" if smd else
          "## After you have paid\n\nThe file is in \"Order History\" when JLCPCB's engineers have made it.\n\n")
    t += (f"- **\"Confirm Production File\".** Download it: the pictures on the page are for reference only. The folder `ok` in it holds their Gerber files, which are what gets made.\n"
          f"  Open them in a Gerber viewer and compare them with `{name}-view-*.svg`: outline, all four copper layers, holes, printed words.\n")
    if smd:
        t += ("  Two or three more unplated holes of 1.15 mm near the corners, in this file or only on the finished boards, are right: JLCPCB's tooling holes for the assembly.\n  None may sit on a track.\n")
        t += ("- **\"Confirm Parts Placement\".** This, not the preview, is what the boards are assembled from. Look at each of these parts, not only at the first of a kind:\n"
              f"  - {diodes}: \"−\" (the cathode) at the `K` of the silkscreen. `D1`'s cathode is on +33V5, `D2`'s on the amplifier's output: turned round they short the supply.\n"
              f"  - {transistors}: the single pin on the single pad.\n"
              f"  - {esd}: along their two pads; the direction does not matter.\n\n"
              "  If one is wrong choose \"No, modification needed\" and write what is right, for example: D1, cathode at the K. The angles in the placement file were worked out from\n"
              "  JLCPCB's own library drawings (2026-12-23). Where file and silkscreen disagree JLCPCB follows the silkscreen, and here both say the same.\n")
    t += "\n"
    placed = f"- **JLCPCB places {f['placements']} parts**, all on the top side: every 0805 and 1206 resistor and capacitor, the diodes {diodes}, {esd} and the transistors {transistors}.\n" if smd else ""
    t += ("## What JLCPCB places, and what you solder\n\n" if smd else "## What you solder\n\n") + placed
    t += (f"- **Never fitted unless you know why:** {', '.join(f'`{r}`' for r in dnp)}. The capacitors are voicing options (`kicad/PCB-NOTES.md`).\n"
          "  `JP_BR` stays **open** with a centre-tapped transformer (the original has one): fitted, it shorts half the winding (errata #26).\n"
          f"- **You solder {len(got)} parts** and the wire link{'s' if len(links) > 1 else ''} {' and '.join(f'`{r}`' for r in links)}, then the wires to the labelled pads (controls, jacks, transformer, tank,\n"
          f"  footswitch, loudspeaker, and the inductor `L1`, which is mounted beside the board). Shopping list: `bom/bom{suffix}-grouped.csv`; one row per part with remarks: `bom/bom{suffix}.csv`.\n"
          f"  The {tps} test points take a header pin or a loop of wire if you want one.\n\n" + hand_table(got) + "\n")
    t += "Mistakes that would cost parts:\n\n"
    t += ("- `VTL1`: the lead marked `+` goes to the `+` of the silkscreen (pad 2, anode); `K` is the cathode. **Do not go by the bevelled corner of the case**: some\n"
          "  parts have it at +, others at −. No mark, or only a coloured dot: find the anode with a diode tester first (errata #56).\n"
          "- `LED_lim`, `LED_rate`: the shorter lead = cathode = `K`. It may be only 1 mm shorter, and the type on the list has no flat side: check with a diode tester.\n"
          "- `F1`: one end of each clip has a narrow strip that stops the fuse. This end points outwards. Solder both clips with a fuse inserted (errata #65).\n"
          "- `IC_PA`: tab = power ground. Insulate it from heatsink and chassis (pad **and** shoulder washer), then check with a meter. The heatsink is fastened to the chassis\n"
          "  before the IC is soldered: the leads must not carry it.\n"
          "- `U1`: tab = +17 V. It stands free on the board and must touch nothing.\n"
          + ("- `R_spk_rtn` is a wire link (1 mm copper, with an insulating sleeve: it crosses other tracks, errata #65). Without it no supply rail comes up although `C_main` is charged.\n" if smd else
             "- `R_spk_rtn` (1 mm, with an insulating sleeve, errata #65) and `R_gnd` (0.6 mm) are wire links, one behind the other: if either is missing, no supply rail comes up although `C_main` is charged.\n")
          + "  Before the first power-up there must be 0 ohm between a `GND` test point and the `CT` pad of `T1`. Never add another ground link (errata #32).\n"
          + "- `R_27V` belongs 5 to 10 mm above the board (it gets hot if something behind it is shorted); `C_reg_in` and `C_reg_out1` are aluminium capacitors, not tantalum (errata #51).\n"
          + ("" if smd else "- `Q1`, `Q2`, `Q_rec` exist in SOT-23 only: solder them to small adapter boards first; pads 1-2-3 = drain - source - gate.\n")
          + f"- Wiring, chassis bond, mains side: `docs/03`. Heatsink: `docs/05`. The first tests, in their order: `{BRING_UP}`.\n")
    gone = [d for d in (BRING_UP, "kicad/PCB-NOTES.md", f"bom/bom{suffix}.csv", f"bom/bom{suffix}-grouped.csv") if not os.path.exists(os.path.join(ROOT, d))]
    if gone: raise SystemExit(f"fab_jlcpcb: the README sends the builder to {', '.join(gone)}: not there")
    return t

# ---- the package ---------------------------------------------------------------------------
def make(profile, out):
    """Write the whole package of a board into the folder `out` -> (facts, problems)."""
    import gen_bom
    pcb, name = os.path.join(ROOT, BOARDS[profile][0]), BOARDS[profile][1]; base = os.path.join(out, name)
    comps = gen_bom.components(profile); src, got = gen_bom.supply(profile, comps); problems = []
    f = board_facts(pcb); files = gerbers(pcb, base + "-gerbers.zip"); f["gerber_files"] = sorted(files)
    rows, bom = [], []
    if profile == "smd":
        rows = cpl(pcb, base + "-cpl.csv")
        bom = list(csv.DictReader(open(os.path.join(ROOT, "production", "smd", "bom-jlcpcb.csv"))))
        bom_refs, cpl_refs = [r for row in bom for r in row["Designator"].split(",")], {r[0] for r in rows}
        if sorted(bom_refs) != sorted(cpl_refs):
            problems.append(f"BOM / CPL mismatch: only in BOM {sorted(set(bom_refs) - cpl_refs)}, only in CPL {sorted(cpl_refs - set(bom_refs))}")
        for ref, x, y, _, _ in rows:
            xx, yy = float(x[:-2]), -float(y[:-2])
            if not (f["x0"] + 2 <= xx <= f["x0"] + f["w"] - 2 and f["y0"] + 2 <= yy <= f["y0"] + f["h"] - 2):
                problems.append(f"{ref} at ({xx:.1f}, {yy:.1f}) is outside the board or within 2 mm of its edge")
    board_name = os.path.splitext(os.path.basename(pcb))[0]
    pth, npth = hits(files.get(board_name + "-PTH.drl", "")), hits(files.get(board_name + "-NPTH.drl", ""))
    if pth != f["pth"] + f["vias"]: problems.append(f"PTH drill file has {pth} hits, board has {f['pth']} plated pads + {f['vias']} vias")
    if npth != f["npth"]: problems.append(f"NPTH drill file has {npth} hits, board has {f['npth']} unplated holes")
    have = {n[len(board_name) + 1:] for n in files}
    if have != NEED:
        problems.append(f"package is missing {sorted(NEED - have)}, has {sorted(have - NEED)} in addition (an extra drill file = blind or buried vias: the standard process drills through holes only)")
    if f["via_in_pad"]: problems.append(f"{f['via_in_pad']} vias touch a solder-paste pad: the solder runs into the hole (or the via has to be filled, which costs extra)")
    views(pcb, base)
    clash = drawings(profile, pcb, base, comps, {r[0] for r in rows})
    if clash: problems.append(f"texts on top of each other in the assembly drawing: {clash[:4]}")
    f.update(board=BOARDS[profile][0], board_sha256=sha256(pcb), kicad=run(["kicad-cli", "version"]).strip(), placements=len(rows), bom_lines=len(bom))
    open(os.path.join(out, "README.md"), "w").write(readme(profile, f, comps, got, bom, name))
    f["files"] = {n: sha256(os.path.join(out, n)) for n in sorted(os.listdir(out)) if n.startswith(name) or n == "README.md"}
    json.dump(f, open(base + "-fab-summary.json", "w"), indent=1, sort_keys=True)
    return f, problems

NEED = {"F_Cu.gtl", "In1_Cu.g2", "In2_Cu.g3", "B_Cu.gbl", "F_Paste.gtp", "B_Paste.gbp", "F_Silkscreen.gto", "B_Silkscreen.gbo",
        "F_Mask.gts", "B_Mask.gbs", "Edge_Cuts.gm1", "PTH.drl", "NPTH.drl"}

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", choices=tuple(BOARDS), default="smd")
    ap.add_argument("--allow-dirty", metavar="DIR", help="export a board with open connections or DRC errors into DIR, for a look at it (never into production/)")
    a = ap.parse_args()
    pcb, name = os.path.join(ROOT, BOARDS[a.profile][0]), BOARDS[a.profile][1]
    final = os.path.join(ROOT, "production", a.profile); out = a.allow_dirty or tempfile.mkdtemp(prefix="fab_"); os.makedirs(out, exist_ok=True)
    if not a.allow_dirty and os.path.isdir(final):            # whatever goes wrong below, no package of an older board stays behind
        for n in os.listdir(final):
            if n.startswith(name) or n == "README.md": os.remove(os.path.join(final, n))
    unconn, errs, warns = drc_gate(pcb)
    print(f"DRC gate [{a.profile}]: {unconn} unconnected, {errs} errors, {warns} warnings")
    if (unconn or errs) and not a.allow_dirty:
        sys.exit("board is not orderable: route it (route_board.py + finish_routes.py) and clear the DRC first")
    f, problems = make(a.profile, out)
    print(f"board {f['w']:.0f} x {f['h']:.0f} mm, {f['layers']} copper layers; smallest track {f['min_track']:.2f} mm, "
          f"via {f['min_via_dia']:.2f}/{f['min_via_drill']:.2f} mm, hole {f['min_hole']:.2f} mm")
    print(f"gerber zip: {len(f['gerber_files'])} files; {f['pth']} plated pads + {f['vias']} vias, {f['npth']} unplated holes; {f['placements']} placements, {f['bom_lines']} BOM lines")
    if problems:
        for p in problems: print("  PROBLEM:", p)
        print(f"NOT copied to production/{a.profile}/ -- see {out}"); sys.exit(1)
    if not a.allow_dirty:
        os.makedirs(final, exist_ok=True)
        for n in os.listdir(out): shutil.move(os.path.join(out, n), os.path.join(final, n.replace("-gerbers.zip", "-gerbers-NOT-VERIFIED.zip")))
        os.rmdir(out); print(f"package consistent -> production/{a.profile}/ (the zip is NOT-VERIFIED until the gate has passed: kicad/gen/build.sh {a.profile} --no-route)")

if __name__ == "__main__":
    main()
