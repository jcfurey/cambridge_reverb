#!/usr/bin/env python3
"""Lay a trace again that runs too close beside another one for what the two carry.

    python3 kicad/gen/pull_apart.py --in kicad/cambridge_reverb.kicad_pcb

The autorouter keeps every net at its class clearance from every other net and knows nothing of
signals: on the THT board it has led the trace of the guitar input 22 to 43 mm along the trace of the
volume pot's wiper, 0.3 to 0.4 mm beside it, in every run so far. With C_s1 / C_s2 fitted the
capacitance between the two closes a loop round the preamp whose gain is above 1.

crosstalk_audit.py finds such pairs by what they do in the circuit. For each pair one of the two
nets gives way: its tracks beside the other one come out, and finish_routes.py lays the connection
again with 1 mm between the two (a sixth of the capacitance on In2, a quarter to a seventh on F.Cu);
if that is not enough, or if the new way comes close to a third net, the next round takes 1.5 mm,
then 2 and 3 mm. The other net's pads and vias count like its tracks: a trace that goes round a pad
couples as well. Where no way keeps that distance to them (a part that joins the two nets), its
tracks alone count. Where the one net finds no other way the other is tried. What would leave a
connection open or a DRC error is put back.

Run it after finish_routes.py and before stitch.py (there is more room without the stitching vias).
About 40 s per pair. Exit code 0: no pair is over the goal; 3: a pair is left and listed, which the
gate may still accept (its limit is wider); anything else: a crash.
"""
import sys, os, math, argparse
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crosstalk_audit as xt, finish_routes as fr, tidy_tracks as tt
from route_board import refill, seed_ids
from track_graph import closest

mm = pcbnew.ToMM
GAPS = (1.0, 1.5, 2.0, 3.0)     # mm between the two nets, round by round (a new way can also come close to another net)
GOAL = xt.LOOP_MAX - 6.0        # dB: twice as good as the gate asks, so that nothing done later brings a pair back over the limit
BESIDE = 1.0                    # mm: a track that is too close over less than this is only crossing or leaving a pad

class Rules(fr.Rules):
    """finish_routes' rules, and the distance for the pairs that are being pulled apart."""
    apart = {}                  # {the two nets: (mm, to the other one's pads as well)}
    def clearance(self, net, other, other_is_track):
        gap, pads = self.apart.get(frozenset((net, other)), (0.0, False))
        return max(super().clearance(net, other, other_is_track), gap if pads or other_is_track else 0.0)

def tracks(board, net): return [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net]
def ends(t): return tuple((mm(p.x), mm(p.y)) for p in (t.GetStart(), t.GetEnd()))
def length(pcb, net): return sum(mm(t.GetLength()) for t in tracks(pcbnew.LoadBoard(pcb), net))

def beside(board, a, b, gap, pads):
    """The tracks of net a that run closer than `gap` beside net b for more than BESIDE: beside its tracks, or beside all copper that crosstalk_audit.py sees."""
    if pads: other = [((x, y), (x2, y2), w / 2, board.GetLayerID(l)) for l, nets in xt.copper(board).items() for x, y, x2, y2, w, _ in nets.get(b, [])]
    else: other = [(*ends(t), mm(t.GetWidth()) / 2, t.GetLayer()) for t in tracks(board, b)]
    out = []
    for t in tracks(board, a):
        p, q = ends(t); L = math.dist(p, q); n = max(2, math.ceil(L / 0.2)); w = mm(t.GetWidth()) / 2
        pts = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        if sum(any(l == t.GetLayer() and closest(c, c, r, s)[0] - w - w2 < gap for r, s, w2, l in other) for c in pts) * L / n > BESIDE: out.append(t)
    return out

def over(pcb): return [r for r in xt.audit(pcb)["rows"] if r["hot"]["dB"] > GOAL]
def text(r): return f"{r['a']} - {r['b']}  {r['pF']:.2f} pF, loop gain {r['std']['dB']:.0f} dB, with C_s1 / C_s2 {r['hot']['dB']:.0f} dB"

def lay_again(pcb, a, b, gap):
    """Net a gives way to net b. True: done; False: there is no other way, and the board is as it was; None: it has no track that near."""
    pair = frozenset((a, b)); was = Rules.apart.get(pair); done = None
    for pads in (True, False):
        board = pcbnew.LoadBoard(pcb); out = beside(board, a, b, gap, pads); how = f"{gap:g} mm from {'' if pads else 'the tracks of '}{b}"
        if not out: continue
        done = False
        if any(t.IsLocked() for t in out): continue
        keep = open(pcb, "rb").read(); before = length(pcb, a); Rules.apart[pair] = (gap, pads)
        for t in out: board.Delete(t)
        tt.drop_loose(board, a); refill(board); pcbnew.SaveBoard(pcb, board)
        left, errors = fr.finish(pcb)
        if not left and not errors: print(f"  {a} laid again, {how}: {before:.0f} -> {length(pcb, a):.0f} mm"); return True
        open(pcb, "wb").write(keep); print(f"  {a} finds no other way at {how}: put back")
        Rules.apart.pop(pair) if was is None else Rules.apart.update({pair: was})
    return done

def pull_apart(pcb):
    """Returns the pairs that are left over the goal."""
    fr.Rules = Rules; stuck = set()
    for gap in GAPS:
        todo = [r for r in over(pcb) if (r["a"], r["b"]) not in stuck]
        if not todo: break
        for r in todo:
            print(text(r)); a, b = r["a"], r["b"]
            first = lay_again(pcb, a, b, gap); second = None if first else lay_again(pcb, b, a, gap)
            if first is False and second is False: stuck.add((a, b))        # (None: nothing within this distance; the next round looks further)
    return over(pcb)

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--in", dest="src", required=True, help="board to change, in place next to its .kicad_pro / .kicad_dru")
    src = os.path.abspath(ap.parse_args().src); seed_ids("pull_apart", src)      # (the same board in, the same board out)
    left = pull_apart(src)
    print(f"result: {len(left)} pair(s) of traces over {GOAL:g} dB" + "".join("\n  left: " + text(r) for r in left))
    sys.exit(3 if left else 0)

if __name__ == "__main__":
    main()
