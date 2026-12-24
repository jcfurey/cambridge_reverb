"""What every part of the gate shares: where the files are, the report, and one read of the
schematic and the board (used by verify.py, golden.py, layout_checks.py, order_checks.py,
spice_checks.py).

A check is a function  check(rep, ctx)  that calls  rep.add(group, ok, text)  once per row:
ok = True / False, text = what was measured, with its limit. `ctx` is the Context below.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path: sys.path.insert(0, HERE)
REPORTS = os.path.join(ROOT, "kicad", "reports")
# KiCad's own library table and settings, not the user's, and English messages: the same rows for everybody (as in build.sh and check.sh)
if not os.environ.get("KICAD_CONFIG_HOME"):
    import atexit; _d = os.environ["KICAD_CONFIG_HOME"] = tempfile.mkdtemp(prefix="kicad-config-"); atexit.register(shutil.rmtree, _d, True)
    if os.path.exists("/usr/share/kicad/template/fp-lib-table"):        # (else KiCad writes it at the first ERC, and a DRC before that finds no library)
        os.mkdir(os.path.join(_d, "8.0")); shutil.copy("/usr/share/kicad/template/fp-lib-table", os.path.join(_d, "8.0"))
os.environ.update(LC_ALL="C.UTF-8", LC_MESSAGES="C.UTF-8", LANG="C.UTF-8", LANGUAGE="en")        # (KiCad passes over a C locale and takes the next variable: so all of them)
PROF = {"tht": dict(dir="kicad", sch="cambridge_reverb.kicad_sch", pcb="cambridge_reverb.kicad_pcb"),
        "smd": dict(dir="kicad/smd", sch="cambridge_reverb_smd.kicad_sch", pcb="cambridge_reverb_smd.kicad_pcb")}

def sh(cmd, **kw):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **kw)

def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

def write_atomic(path, text):
    """All of the file or none of it: a run that is killed while writing leaves no half report."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w") as f: f.write(text)
    os.replace(path + ".part", path)

class Report:
    """rows = [(group, ok, text)], fail = how many are not ok.

    With a path, that file says INCOMPLETE from the first moment until finish() replaces it in one
    step. A report written only at the end keeps saying "all passed" about the LAST board when a
    run on the new one crashes (errata #58)."""
    def __init__(self, path=None, head=()):
        self.rows = []; self.fail = 0; self.path = path; self.head = list(head)
        if path:
            write_atomic(path, "\n".join(self.head + ["INCOMPLETE: the run that wrote this file has not finished. "
                                                      "Nothing below or above says that the board is good.", ""]))
    def add(self, group, ok, text):
        ok = bool(ok); text = re.sub(r"(?<![\w.])-(0(?:\.0+)?)(?![\d.])", r"\1", str(text))      # "-0.0" comes and goes with the last bit
        self.rows.append((group, ok, text)); self.fail += (not ok)
        print(f"  [{'ok' if ok else 'FAIL'}] {group:13s} {text}", flush=True)
    def guard(self, group, check, *args, **kw):
        """Run one check; if it crashes that is a failed row and the checks after it still run."""
        try: return check(*args, **kw)
        except (Exception, SystemExit) as e:
            tb = e.__traceback__
            while tb and tb.tb_next: tb = tb.tb_next
            at = f" at {os.path.basename(tb.tb_frame.f_code.co_filename)}:{tb.tb_lineno}" if tb else ""
            self.add(group, False, f"the check {getattr(check, '__name__', check)} stopped: {type(e).__name__}: {' '.join(str(e).split())[:300]}{at}")
    def counts(self):
        """{group: number of rows}, in the order the groups first appear."""
        n = {}
        for g, _, _ in self.rows: n[g] = n.get(g, 0) + 1
        return n
    def verdict(self):
        n = len(self.rows)
        return f"{n - self.fail} of {n} checks passed" + ("" if not self.fail else f" -- {self.fail} FAILED")
    def finish(self, tail=()):
        if self.path:
            write_atomic(self.path, "\n".join(self.head + [f"[{'ok' if ok else 'FAIL'}] {g:13s} {t}" for g, ok, t in self.rows]
                                              + list(tail) + [self.verdict(), ""]))

def result(name):
    """Text of spice/results/<name>; empty when there is no such file, so that every number in it is NaN."""
    p = os.path.join(ROOT, "spice", "results", name)
    return open(p).read() if os.path.exists(p) else ""

def num(text, pattern):
    """The number that `pattern` captures in `text`; NaN when it is missing or is not a number.
    NaN makes every comparison False, so write limits as  lo <= x <= hi  (never  not x > hi )."""
    m = re.search(pattern, text, re.M)
    try: return float(m.group(1)) if m else float("nan")
    except ValueError: return float("nan")

def quantity(text):
    """The leading number of a part value in basic units: "4.7k" -> 4700.0, "2.2uF/50V" -> 2.2e-6, "0R" -> 0.0; NaN if there is none."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*(meg|[pnumkMR]?)", text or "")
    return float("nan") if not m else float(m.group(1)) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1, "R": 1, "k": 1e3, "M": 1e6, "meg": 1e6}[m.group(2)]

def sexpr(text):
    """A KiCad file as nested lists of strings: (net (code "1") (name "GND")) -> ["net", ["code", "1"], ["name", "GND"]].
    A '#' at the start of a line begins a comment (.kicad_dru). Unbalanced brackets are an error."""
    stack = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|(^[ \t]*\#[^\n]*)|([^\s()"]+)', text, re.M):
        if m.group(1) is not None: stack[-1].append(re.sub(r"\\(.)", r"\1", m.group(1)))
        elif m.group(2) == "(": stack.append([])
        elif m.group(2) == ")":
            if len(stack) < 2: raise ValueError("one closing bracket too many")
            top = stack.pop(); stack[-1].append(top)
        elif m.group(4): stack[-1].append(m.group(4))
    if len(stack) != 1: raise ValueError(f"{len(stack) - 1} bracket(s) not closed")
    return stack[0]

def child(node, name):
    """The first sub-list of `node` that begins with `name` ([] when there is none)."""
    return next((c for c in node if isinstance(c, list) and c and c[0] == name), [])
def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]
def field(node, name):
    """The text of (name "text") inside `node`; empty when it is missing."""
    c = child(node, name); return c[1] if len(c) > 1 and isinstance(c[1], str) else ""

def read_netlist(sch):
    """The schematic as `kicad-cli sch export netlist` sees it:
      pins {(ref, pin): net}    the last part of the net name ("/Preamp/Q2D" -> "Q2D": the name the board uses)
      full {(ref, pin): net}    the name as exported
      pinname, pintype {(ref, pin): text}
      fps, vals, lib {ref: footprint / value / symbol name},  dnp {ref},  path {ref: "/sheet/symbol"}
      twice [(ref, pin)]        pins that occur more than once (two symbols with the same reference)
    An export that fails stops the check that asked for it: an empty netlist must not look like an empty board."""
    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, "x.net")
        r = sh(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", tmp, sch])
        if not os.path.exists(tmp): raise RuntimeError(f"no netlist from {sch}: {r.stdout.strip()[-200:]}")
        top = sexpr(open(tmp, encoding="utf-8").read())[0]
    N = types.SimpleNamespace(pins={}, full={}, pinname={}, pintype={}, fps={}, vals={}, lib={}, dnp=set(), path={}, twice=[])
    for c in children(child(top, "components"), "comp"):
        ref = field(c, "ref")
        N.fps[ref], N.vals[ref], N.lib[ref] = field(c, "footprint"), field(c, "value"), field(child(c, "libsource"), "part")
        N.path[ref] = field(child(c, "sheetpath"), "tstamps") + field(c, "tstamps")
        if any(field(p, "name") == "dnp" for p in children(c, "property")): N.dnp.add(ref)
    for net in children(child(top, "nets"), "net"):
        name = field(net, "name")
        for n in children(net, "node"):
            k = (field(n, "ref"), field(n, "pin"))
            if k in N.full: N.twice.append(k)
            N.full[k], N.pins[k] = name, name.split("/")[-1]
            N.pinname[k], N.pintype[k] = field(n, "pinfunction"), field(n, "pintype")
    return N

def _quiet(load):
    """pcbnew prints twelve lines about duplicate image handlers, with the time of day, whenever it loads another board."""
    def LoadBoard(*a, **kw):
        sys.stderr.flush(); keep = os.dup(2); null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(null, 2); return load(*a, **kw)
        finally:
            os.dup2(keep, 2); os.close(keep); os.close(null)
    return LoadBoard

class Context:
    """profile, sch, pcb   the board's name and files
    pins, fps, vals, pinname   the schematic as kicad-cli exports it ({(ref, pin): net}, {ref: footprint},
                               {ref: value}, {(ref, pin): pin name}); `net` has the rest (see read_netlist)
    pcbnew, board              the board as KiCad loads it
    spice                      False with --no-spice"""
    def __init__(self, profile, spice=True, sch=None, pcb=None):
        p = PROF[profile]
        self.profile, self.spice = profile, spice
        self.sch = sch or os.path.join(ROOT, p["dir"], p["sch"]); self.pcb = pcb or os.path.join(ROOT, p["dir"], p["pcb"])
        self._net = self._board = None
    @property
    def net(self):
        if self._net is None: self._net = read_netlist(self.sch)
        return self._net
    pins = property(lambda self: self.net.pins); fps = property(lambda self: self.net.fps)
    vals = property(lambda self: self.net.vals); pinname = property(lambda self: self.net.pinname)
    @property
    def pcbnew(self):
        import pcbnew
        if pcbnew.LoadBoard.__module__ != __name__: pcbnew.LoadBoard = _quiet(pcbnew.LoadBoard)
        return pcbnew
    @property
    def board(self):
        if self._board is None: self._board = self.pcbnew.LoadBoard(self.pcb)
        return self._board
    def copy(self, tree):
        """The same Context for a copy of the KiCad files below `tree`/kicad (sheets, board, project, rules, own libraries),
        for tests that change them. Take a new directory each time: pcbnew remembers a project it has loaded by its path."""
        d = os.path.dirname(self.pcb); root = d if os.path.isdir(os.path.join(d, "symbols")) else os.path.dirname(d); new = os.path.join(tree, "kicad")
        shutil.copytree(root, new, ignore=shutil.ignore_patterns("gen", "reports", "gerbers", "*.md", "__pycache__"))
        return Context(self.profile, False, *(os.path.join(new, os.path.relpath(f, root)) for f in (self.sch, self.pcb)))
