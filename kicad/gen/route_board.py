#!/usr/bin/env python3
"""Autoroute the placed board with Freerouting, without a screen -- and the small helpers
every layout tool shares (zone fill, DRC, repeatable identifiers).

    kicad_pcb --(pcbnew ExportSpecctraDSN)--> .dsn --(Freerouting)--> .ses
              --(pcbnew ImportSpecctraSES)--> routed kicad_pcb (zones refilled)

build.sh calls it after gen_pcb.py. By hand:

    python3 kicad/gen/route_board.py --in kicad/smd/cambridge_reverb_smd.kicad_pcb

Needs Java 17 or newer and freerouting-1.9.0.jar (5 MB, not committed; JAR_URL below), as
kicad/gen/freerouting.jar (git-ignored) or wherever FREEROUTING_JAR points.
It has to be 1.9.0 -- its checksum is tested. Its pass limit works, so the job always
ends and hands back a session; what it did not manage stays open, and finish_routes.py
closes that. Version 2.1.0 ignores every limit in command-line mode and rips up for ever
on a board with one hard connection. 1.9.0 opens a window even in this mode: without a
DISPLAY it runs under xvfb-run (apt install xvfb).

What the router is told:
  * net classes -- widths, vias, clearances -- from the .kicad_pro next to the board, by
    way of KiCad's DSN export, plus CLASS_CLEARANCE_UM for the rules of the .kicad_dru;
  * the signal layers only, F.Cu and In2.Cu. The ground planes (every layer with a zone
    named "plane_...", In1.Cu and B.Cu) are taken out of the DSN; the pour on F.Cu stays in and
    is what tells the router that a ground pad is served.
"""
import sys, os, re, json, time, zlib, shutil, hashlib, argparse, subprocess, tempfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_KI = os.path.abspath(os.path.join(HERE, ".."))
JAR = os.environ.get("FREEROUTING_JAR") or os.path.join(HERE, "freerouting.jar")
JAR_SHA256 = "9084a4888937a7f31f857ecc12aa7a37407f51160e4d2892dff9c9bb47ae3102"      # freerouting-1.9.0.jar, 5,044,336 bytes
JAR_URL = "https://github.com/freerouting/freerouting/releases/tag/v1.9.0"
# Per-class ROUTING clearances (um) handed to Freerouting = the numbers of the board's
# .kicad_dru, so that the router produces a rule-clean board. The net classes do not carry
# them, because there they would flag fixed pad geometry. Freerouting takes a pair's
# clearance as the larger of the two class values and knows no exceptions, which is why a
# few links stay open for finish_routes.py. Wider values were tried (1.0 mm HighCurrent,
# 0.5 mm HiZ) and left 70 links open: 0.5 mm does not get into a DIP pin between its
# neighbours. Every outer trace lies 0.21 mm over a plane, so 0.6 mm of spacing couples
# like about 2 mm did on the old two-layer boards. Override: --class-clearance HighCurrent=800,HiZ=400
CLASS_CLEARANCE_UM = {"tht": {"HighCurrent": 600, "HiZ": 300, "TankDrive": 800},
                      "smd": {"HighCurrent": 400, "HiZ": 250, "TankDrive": 600}}

def profile_of(pcb):
    """"smd" or "tht", from the board's name or the folder it lies in (not from a folder further up, which is the user's)."""
    folder, name = os.path.split(os.path.abspath(pcb)); return "smd" if os.path.basename(folder) == "smd" or "_smd." in name else "tht"

def seed_ids(tool, pcb=None):
    """Make the identifiers (UUIDs) this process gives to new items repeatable: KiCad draws
    them from a random generator, and sorts the board file by them. The seed is the tool's
    name and the content of the file it starts from -- the same input gives a byte-identical
    output, and two tools (or two runs) on one board never draw the same numbers twice."""
    data = tool.encode() + (open(pcb, "rb").read() if pcb and os.path.exists(pcb) else b"")
    pcbnew.KIID.SeedGenerator(zlib.crc32(data) & 0x7fffffff)

def run_drc(pcb):
    """KiCad's design rule check of a board FILE, as the parsed JSON report. Every tool here
    decides by it whether a change stays, so a run that writes no report ends the job."""
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "drc.json")
        r = subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", out, pcb],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode not in (0, 5) or not os.path.exists(out):
            sys.exit(f"kicad-cli wrote no DRC report for {pcb} (exit {r.returncode}): {r.stdout.strip()[-300:]}")
        return json.load(open(out))

def wrap_display(cmd):
    """Freerouting 1.9 needs an X display even in command-line mode: xvfb-run when there is none."""
    if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        return ["xvfb-run", "-a"] + cmd
    return cmd

def router_problems():
    """What is missing before Freerouting can run: a list of lines, empty = ready."""
    bad = []
    if not shutil.which("java"): bad.append("java not found (needed by the autorouter: version 17 or newer)")
    else:
        r = subprocess.run(["java", "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        m = re.search(r'version "(\d+)', r.stdout)
        if not m or int(m.group(1)) < 17: bad.append(f"java 17 or newer needed, found {m.group(1) if m else 'no version'}")
    if not os.path.exists(JAR): bad.append(f"no Freerouting jar at {JAR} (freerouting-1.9.0.jar from {JAR_URL}, or set FREEROUTING_JAR)")
    elif hashlib.sha256(open(JAR, "rb").read()).hexdigest() != JAR_SHA256:
        bad.append(f"{JAR} is not freerouting-1.9.0.jar (its SHA-256 should be {JAR_SHA256}; from {JAR_URL})")
    if not os.environ.get("DISPLAY") and not shutil.which("xvfb-run"): bad.append("no DISPLAY and no xvfb-run (apt install xvfb): Freerouting opens a window")
    return bad

def refill(board):
    """Fill the zones WITH the project's rules. pcbnew's zone filler asks the board's rule
    engine for every clearance, and in a script that engine is empty until something
    initialises it -- the fill then keeps only each zone's own clearance and ignores the
    net classes, the hole clearance and the .kicad_dru (invisible while every zone had a
    blanket 0.5 mm). WriteDRCReport initialises the engine from the project, so one call
    before filling makes a scripted fill the same as pressing B in the editor."""
    with tempfile.TemporaryDirectory() as d:
        pcbnew.WriteDRCReport(board, os.path.join(d, "x.rpt"), pcbnew.EDA_UNITS_MILLIMETRES, False)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

def refill_file(pcb, tries=3):
    """Fill the zones of a board FILE in a fresh interpreter, and save it.

    gen_pcb.py used to reload its own output and fill it in the same process. After a few
    thousand placement trials that process is not a clean slate: about every second run the
    filler then logged thousands of "Overflow converting value ..." assertions and
    sometimes died on a breakpoint trap (KiCad 8.0.9; found by the from-scratch rebuild
    of 2026-11-12). The same file filled in a new process is clean every time, so that is
    what happens here -- checked, and repeated if the filler complains."""
    code = ("import sys; sys.path.insert(0, %r); import pcbnew, route_board; "
            "b = pcbnew.LoadBoard(%r); route_board.refill(b); pcbnew.SaveBoard(%r, b)") % (HERE, pcb, pcb)
    out = ""
    for k in range(tries):
        r = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out = r.stdout or ""
        if r.returncode == 0 and "Overflow converting" not in out:
            return k + 1
    sys.exit("zone fill failed %d times (exit %s): %s" % (tries, r.returncode, out[-400:]))

def strip_layers(txt, names):
    """Remove copper layers from the DSN text: their (layer ...) definition, (layer_rule ...),
    (plane ...) / (keepout ...) on them and every padstack (shape ...) on them, then
    renumber the remaining layers' (property (index n)). Why: Freerouting 1.9 routes on a
    plane layer whatever (active off) says, and with the layer typed (type power) it treats
    every through-hole pad touching it as already connected -- adjacent same-net pins were
    left open. A plane the router never sees is connected on import by KiCad anyway."""
    lines = txt.split("\n"); out = []; skip_depth = None
    def starts_block(line):
        st = line.lstrip()
        return any(st.startswith(f"({kw} {n}") or st.startswith(f"({kw} \"\" (") and n in st and kw == "keepout"
                   for kw in ("layer", "layer_rule") for n in names) \
            or any(st.startswith("(plane ") and f"(polygon {n} " in st for n in names) \
            or any(st.startswith("(keepout") and f" {n} " in st.split(")")[0] + ")" for n in names) \
            or any(st.startswith("(shape (") and f" {n} " in st for n in names)
    for line in lines:
        if skip_depth is None and starts_block(line):
            skip_depth = line.count("(") - line.count(")")
            if skip_depth <= 0:
                skip_depth = None            # one-liner, dropped
            continue
        if skip_depth is not None:
            skip_depth += line.count("(") - line.count(")")
            if skip_depth <= 0:
                skip_depth = None
            continue
        out.append(line)
    txt = "\n".join(out)
    # renumber (property (index n)) inside the remaining (layer ...) blocks, in order
    idx = [0]
    def renum(m):
        r = f"{m.group(1)}(index {idx[0]})"; idx[0] += 1; return r
    txt = re.sub(r"(\(layer [^\n]*\n\s*\(type \w+\)\n\s*\(property\s*)\(index \d+\)", renum, txt)
    return txt

def inject_autoroute_settings(dsn, src, route, planes, via_cost, class_clearance=None):
    """Freerouting reads its own (autoroute_settings ...) block from the DSN structure, which
    KiCad does not write: preferred direction and cost per signal layer (F.Cu horizontal,
    In2.Cu vertical) and the via cost. The plane layers are taken out (strip_layers), and the
    class clearances of the .kicad_dru rules put in."""
    rules = "".join(f"      (layer_rule {ly}\n        (active on)\n        (preferred_direction {'horizontal' if i % 2 == 0 else 'vertical'})\n"
                    f"        (preferred_direction_trace_costs 1.0)\n        (against_preferred_direction_trace_costs 1.5)\n      )\n" for i, ly in enumerate(route))
    block = ("    (autoroute_settings\n      (fanout off)\n      (autoroute on)\n      (postroute on)\n      (vias on)\n"
             f"      (via_costs {via_cost})\n      (plane_via_costs 5)\n      (start_ripup_costs 100)\n      (start_pass_no 1)\n{rules}    )\n")
    txt = open(dsn).read()
    key = "    (boundary\n"          # after the (layer ...) definitions, which the block refers to
    if key not in txt: sys.exit("unexpected DSN from KiCad: no (boundary ...) block")
    txt = strip_layers(txt.replace(key, block + key, 1), planes)
    print(f"  routing layers {', '.join(route)}; planes {', '.join(planes) or 'none'} hidden from the router; via cost {via_cost}")
    cc = dict(CLASS_CLEARANCE_UM[profile_of(src)])
    if class_clearance:
        cc.update({k: int(v) for k, v in (kv.split("=") for kv in class_clearance.split(","))})
    for cls, clr in cc.items():
        m = re.search(r"\(class %s [^\n]*\n(?:[^\n]*\n)*?\s*\(rule\n\s*\(width \d+\)\n\s*\(clearance (\d+)\)" % re.escape(cls), txt)
        if not m: sys.exit(f"unexpected DSN from KiCad: no net class {cls} with a clearance")
        if int(m.group(1)) < clr:
            txt = txt[:m.start(1)] + str(clr) + txt[m.end(1):]
            print(f"  class {cls}: routing clearance {int(m.group(1))} -> {clr} um")
    open(dsn, "w").write(txt)

def stats(board):
    """(track segments, vias, {layer: mm of track}, open connections)"""
    T = list(board.GetTracks()); segs = [t for t in T if t.GetClass() == "PCB_TRACK"]; mm = {}
    for t in segs: l = board.GetLayerName(t.GetLayer()); mm[l] = mm.get(l, 0.0) + pcbnew.ToMM(t.GetLength())
    board.BuildConnectivity()
    return len(segs), len(T) - len(segs), mm, board.GetConnectivity().GetUnconnectedCount(True)

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--in", dest="src", default=os.path.join(REPO_KI, "cambridge_reverb.kicad_pcb"), help="board to route, in place next to its .kicad_pro / .kicad_dru (default: the THT board)")
    ap.add_argument("--out", dest="dst", default=None, help="default: overwrite the input board")
    ap.add_argument("--passes", type=int, default=150, help="router passes at most (-mp)")
    ap.add_argument("--via-cost", type=int, default=60, help="Freerouting's via cost (default 60; build.sh tries several)")
    ap.add_argument("--class-clearance", default=None,
                    help="per-class routing clearances in um, e.g. 'HighCurrent=600,TankDrive=1200'; overrides CLASS_CLEARANCE_UM")
    ap.add_argument("--work", default=os.path.join(REPO_KI, "routing"), help="folder for DSN, SES and log (git-ignored)")
    ap.add_argument("--ses", default=None, help="import this finished session instead of running the router (to repeat the steps after it)")
    ap.add_argument("--check", action="store_true", help="only say what the router still needs on this machine")
    a = ap.parse_args()
    if a.check or not a.ses:
        bad = router_problems()
        for line in bad: print(line)
        if a.check or bad: sys.exit(2 if bad else 0)
    if not os.path.exists(os.path.splitext(a.src)[0] + ".kicad_pro"):
        # without it pcbnew falls back to the default net class (0.2 mm everywhere): the router
        # then ignores widths and clearances and the result fails DRC by the hundreds
        sys.exit(f"no .kicad_pro next to {a.src}: route the board in place, not a copy of the .kicad_pcb alone")
    seed_ids("route_board", a.src)
    dst = a.dst or a.src; work = os.path.abspath(a.work); ses = a.ses
    if ses is None:
        os.makedirs(work, exist_ok=True)
        dsn, ses = os.path.join(work, "board.dsn"), os.path.join(work, "board.ses")
        for f in (dsn, ses, os.path.join(work, "freerouting.json")):
            if os.path.exists(f): os.remove(f)
        board = pcbnew.LoadBoard(a.src)                 # also loads the .kicad_pro net classes
        planes = {z.GetLayer() for z in board.Zones() if not z.GetIsRuleArea() and z.GetZoneName().startswith("plane_")}
        stack = list(board.GetEnabledLayers().CuStack())
        if not pcbnew.ExportSpecctraDSN(board, dsn): sys.exit("DSN export failed")
        inject_autoroute_settings(dsn, a.src, [board.GetLayerName(l) for l in stack if l not in planes],
                                  [board.GetLayerName(l) for l in stack if l in planes], a.via_cost, a.class_clearance)
        # 1.9.0 keeps its settings in <java.io.tmpdir>/freerouting.json, so with the normal one a
        # file left in /tmp by some other run would change the result: give it the work folder.
        # -da: it sends usage statistics to its authors unless told not to.
        # -mt 1: one optimiser thread, so that the same DSN gives the same session.
        cmd = wrap_display(["java", "-Djava.awt.headless=false", f"-Djava.io.tmpdir={work}", "-jar", os.path.abspath(JAR), "-de", dsn, "-do", ses,
                            "-mp", str(a.passes), "-mt", "1", "-dct", "0", "-da"])
        t0 = time.time()
        with open(os.path.join(work, "freerouting.log"), "w") as log:
            rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=work)
        print(f"  Freerouting: exit {rc} after {time.time() - t0:.0f} s")
        if rc or not os.path.exists(ses):
            sys.exit(f"no session from the router. The end of {os.path.join(work, 'freerouting.log')}:\n" + "".join(open(os.path.join(work, "freerouting.log"), errors="replace").readlines()[-15:]))

    board = pcbnew.LoadBoard(a.src)
    seed_ids("route_board", a.src)          # (once more, and after loading: a session read with --ses gives the same board as the run it is from)
    if not pcbnew.ImportSpecctraSES(board, ses): sys.exit(f"KiCad could not import the session {ses}")
    nb = through_vias(board); z = prune_zero_length(board); d, t = tidy_stubs(board)
    if nb: print(f"  {nb} via(s) came back spanning only the routed layers: made through vias (F.Cu - B.Cu)")
    if z: print(f"  removed {z} zero-length track segment(s) left by the session import")
    if d or t: print(f"  removed {d} duplicate segment(s), trimmed {t} locked stub(s) at the router's T-junction")
    refill(board); pcbnew.SaveBoard(dst, board)
    n, v, mm, unrouted = stats(board)
    print(f"router's result -> {os.path.relpath(dst, os.path.dirname(REPO_KI))}: {n} track segments ({', '.join(f'{l} {x:.0f} mm' for l, x in sorted(mm.items()))}), {v} vias, "
          f"{unrouted} connection(s) still open" + (" -- next: finish_routes.py" if unrouted else ""))

def through_vias(board):
    """Every via a plain through via. The router is shown F.Cu and In2 only (the planes are
    stripped from the DSN), so the vias it returns span F.Cu - In2: BLIND vias, which the
    standard 4-layer process does not make. A through via at the same spot is always legal:
    below In2 there is only the B.Cu ground plane, which opens up around it on refill."""
    n = 0
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" and (t.GetViaType() != pcbnew.VIATYPE_THROUGH or t.TopLayer() != pcbnew.F_Cu or t.BottomLayer() != pcbnew.B_Cu):
            t.SetViaType(pcbnew.VIATYPE_THROUGH); t.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); n += 1
    return n

def prune_zero_length(board, eps_mm=0.001):
    """The SES import occasionally leaves a degenerate (< 1 um) track segment where
    two of Freerouting's wires met on a pad; DRC flags it as `track_dangling`.
    It carries no copper -- drop it."""
    dead = [t for t in board.GetTracks()
            if t.GetClass() == "PCB_TRACK" and pcbnew.ToMM(t.GetLength()) < eps_mm]
    for t in dead:
        board.Delete(t)
    return len(dead)

def tidy_stubs(board):
    """Two more SES-import artefacts around the locked escape stubs: Freerouting
    hands the fixed wire back as a routed wire too (an exact DUPLICATE of the
    locked stub), and it may join the stub from the side instead of at its end,
    leaving the end hanging (`track_dangling`). Drop exact duplicates; then trim a
    locked stub whose far end touches nothing back to the last T-junction on it."""
    segs = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    seen, dups = set(), []
    for t in segs:                                   # locked original wins over the copy
        a, b = t.GetStart(), t.GetEnd()
        key = (t.GetLayer(), t.GetNetCode(), t.GetWidth(), tuple(sorted([(a.x, a.y), (b.x, b.y)])))
        if key in seen and not t.IsLocked():
            dups.append(t)
        else:
            seen.add(key)
    for t in dups:
        board.Delete(t)
    segs = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    ends = {}
    for t in segs:
        for pt in (t.GetStart(), t.GetEnd()):
            ends.setdefault((t.GetLayer(), t.GetNetCode()), []).append((pt, t))
    trimmed = 0
    for stub in [t for t in segs if t.IsLocked()]:
        s0, s1 = stub.GetStart(), stub.GetEnd()
        pts = [(pt, t) for pt, t in ends.get((stub.GetLayer(), stub.GetNetCode()), []) if t is not stub]
        def on_stub(pt):                             # point on the stub's centre line?
            dx, dy = s1.x - s0.x, s1.y - s0.y
            L2 = dx * dx + dy * dy
            u = ((pt.x - s0.x) * dx + (pt.y - s0.y) * dy) / L2
            if u < 0.02 or u > 1.02:
                return None
            px, py = s0.x + u * dx, s0.y + u * dy
            return u if ((pt.x - px) ** 2 + (pt.y - py) ** 2) ** 0.5 < stub.GetWidth() / 2 else None
        far_end_used = any(((pt.x - s1.x) ** 2 + (pt.y - s1.y) ** 2) ** 0.5 < pcbnew.FromMM(0.01) for pt, _ in pts)
        if far_end_used:
            continue
        us = [u for u in (on_stub(pt) for pt, _ in pts) if u is not None and u < 0.98]
        if us:
            u = max(us)
            stub.SetEnd(pcbnew.VECTOR2I(int(s0.x + u * (s1.x - s0.x)), int(s0.y + u * (s1.y - s0.y))))
            trimmed += 1
    return len(dups), trimmed

if __name__ == "__main__":
    main()
