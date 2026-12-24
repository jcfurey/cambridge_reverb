#!/usr/bin/env bash
# Rebuild one board from the generator to the order package, and verify it:
#
#   kicad/gen/build.sh smd               # the board that JLCPCB assembles
#   kicad/gen/build.sh tht               # the board for soldering by hand
#   kicad/gen/build.sh smd --no-route    # the same without placing and routing: for the board as it is, after changes
#                                        # by hand in KiCad, or to turn a ...-NOT-VERIFIED.zip into the real thing
#
#   schematics -> placed board -> parts lists -> ERC / DRC -> autoroute -> close the open links -> pull traces apart that
#   disturb each other -> stitch the grounds -> tidy -> part names clear of the vias -> ERC / DRC -> crosstalk and RF
#   audits -> order package -> gate (verify.py)
#
# Everything happens in a copy of this tree in the temporary folder; what the run has written is copied back at the
# end. So whatever goes wrong, this tree is never half old and half new (errata #61):
#   exit 0   all stages done, all checks passed. Board, schematics, parts lists, reports, order package: the new ones
#   exit 1   a stage failed: the last lines name it
#              - before the board was complete: nothing here has changed. The best attempt, if there was one, lies in
#                kicad/routing/<profile>/attempt/ to look at or to finish by hand
#              - after it was complete (0 open connections, 0 DRC errors): the new board and its reports are here, and
#                the Gerber file, if there is one, is called ...-gerbers-NOT-VERIFIED.zip. A Gerber file without that
#                word in its name exists only while the gate has passed the board it was made from
#   exit 2   a tool is missing or not the right version (all of them are listed), or a wrong option: nothing was started
#
# Needs: KiCad 8 (kicad-cli, the pcbnew Python module, the kicad-footprints libraries), python3 with numpy, scipy and
# Pillow, ngspice, Java 17 or newer, freerouting-1.9.0.jar as kicad/gen/freerouting.jar or at $FREEROUTING_JAR (see
# route_board.py), xvfb-run when there is no display. About ten minutes when the first attempt is good, more than half
# of it the autorouter (on one core), and as much again for every attempt that is not: up to an hour.
#
# Freerouting is given one via cost after another until a board is complete AND keeps to the layout rules of the gate
# (closed loops, loop areas, crosstalk ... depend on the way the router takes): 60, 50, 40, 70. VIA_COST="50" pins one,
# "50 40" two. The same tree and the same version of KiCad and its footprint libraries give the same board, byte for byte.
set -euo pipefail
export LC_ALL=C.UTF-8 LC_MESSAGES=C.UTF-8 LANG=C.UTF-8 LANGUAGE=en      # English reports, whatever language the desktop has (KiCad passes over a C locale and takes the next variable: so all of them)

main() {        # (all of it is read before anything runs: the file may be edited meanwhile)
P=${1:-smd}; MODE=${2:-}
case "$P" in
  smd) PCB=kicad/smd/cambridge_reverb_smd.kicad_pcb; BOMF="--jlc";;
  tht) PCB=kicad/cambridge_reverb.kicad_pcb;         BOMF="";;
  *) echo "usage: build.sh smd|tht [--no-route]"; exit 2;;
esac
case "$MODE" in ""|--no-route) ;; *) echo "usage: build.sh smd|tht [--no-route]"; exit 2;; esac
VIAS=${VIA_COST:-"60 50 40 70"}
if [ -n "${FREEROUTING_JAR:-}" ]; then FREEROUTING_JAR=$(realpath -m "$FREEROUTING_JAR"); fi      # (as seen from where the user is)
cd "$(dirname "$0")/../.."; ROOT=$PWD
export FREEROUTING_JAR=${FREEROUTING_JAR:-$ROOT/kicad/gen/freerouting.jar} PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
TMP=$(mktemp -d "${TMPDIR:-/tmp}/build-$P-XXXXXX"); W=$TMP/tree
ENDED=""        # (set at every end that has said its piece)
trap 'rm -rf "$TMP"; [ -n "$ENDED" ] || echo "== STOPPED: build.sh itself failed, see the message above. Nothing in this tree has changed."' EXIT
trap 'ENDED=1; echo; echo "== interrupted. Nothing in this tree has changed."; exit 130' INT TERM HUP
export KICAD_CONFIG_HOME=$TMP/config; mkdir "$KICAD_CONFIG_HOME"      # KiCad's own library table and settings, not the user's: the same result everywhere

preflight
echo "== copy of the tree in $W"
mkdir "$W"
for f in * .gitignore; do case $f in      # what the chain writes to is copied, the rest (documents, data sheets, photos) only linked
  kicad|bom|production|spice) cp -Rp "$f" "$W/$f";;
  *) ln -s "$ROOT/$f" "$W/$f";;
esac; done
rm -rf "$W/kicad/routing"; find "$W" -name __pycache__ -type d -prune -exec rm -rf {} +
written "$W" > "$TMP/before"
cd "$W"
# no report and no Gerber file of an older board may be taken for this one's
rm -f kicad/reports/"$P"-* kicad/reports/*-"$P".* production/"$P"/*.zip

STATE=unrouted
stage "schematics" python3 kicad/gen/gen_kicad.py --profile "$P"
stage "Class-A sheet" python3 kicad/gen/gen_classa.py      # it shares the output stage with the boards' schematic (errata #60)
if [ -z "$MODE" ]; then stage "placement" python3 kicad/gen/gen_pcb.py --profile "$P"; fi
stage "parts lists" python3 kicad/gen/gen_bom.py --profile "$P" $BOMF
if [ -z "$MODE" ]; then
  stage "rules, before routing" bash kicad/gen/check.sh "$P" --placed
  route_board
  STATE=routed; echo "== ROUTED: 0 open connections, 0 DRC errors"
  rm -f "kicad/reports/$P-drc.json" kicad/reports/*-"$P".*      # (of the placed board and of the attempts)
  stage "part names clear of the vias" python3 kicad/gen/gen_pcb.py --profile "$P" --names
  stage "rules, finished board" bash kicad/gen/check.sh "$P"
else
  stage "rules, the board as it is" bash kicad/gen/check.sh "$P"
  STATE=routed; echo "== ROUTED: 0 open connections, 0 DRC errors"
fi
TAIL=3 stage "crosstalk audit" python3 kicad/gen/crosstalk_audit.py --board "$PCB" --md "kicad/reports/crosstalk-$P.md"
TAIL=3 stage "RF audit" python3 kicad/gen/rf_audit.py --board "$PCB" --md "kicad/reports/rf-$P.md"
stage "order package" python3 kicad/gen/fab_jlcpcb.py --profile "$P"      # (it calls the zip ...-NOT-VERIFIED)
rename_zip gerbers gerbers-NOT-VERIFIED
stage "gate" python3 kicad/gen/verify.py "$P"
rename_zip gerbers-NOT-VERIFIED gerbers
ENDED=1; publish || exit 1
echo "== $P board built and verified in $((SECONDS / 60)) min $((SECONDS % 60)) s"
}

quiet() { grep --line-buffered -vE '^$|Debug:' || true; }

# ---- before anything is touched: is everything there?
preflight() {
  local bad="" v; miss() { bad="$bad"$'\n'"  - $*"; }
  v=$(kicad-cli version 2> /dev/null || true)
  case "$v" in 8.*) ;; "") miss "kicad-cli (KiCad 8)";; *) miss "KiCad 8: kicad-cli is version $v";; esac
  if ! command -v python3 > /dev/null; then miss "python3"; else
    v=$(python3 - 2>&1 <<'PY'
import importlib
for m, what in (("numpy", "python3-numpy"), ("scipy.ndimage", "python3-scipy"), ("PIL.ImageFont", "Pillow, python3-pil"), ("pcbnew", "comes with KiCad 8")):
    try: importlib.import_module(m)
    except Exception as e: print(f"the Python module {m} ({what}): {e}"); continue
    if m == "pcbnew":
        import pcbnew
        if not pcbnew.GetBuildVersion().startswith("8."): print(f"KiCad 8: the Python module pcbnew is version {pcbnew.GetBuildVersion()}")
PY
    ) || v="$v (python3 stopped)"
    if [ -n "$v" ]; then while IFS= read -r l; do miss "$l"; done <<< "$v"
    else        # (these two load pcbnew)
      v=$(python3 kicad/gen/gen_pcb.py --profile "$P" --check 2>&1 | quiet) || miss "footprints: $(tail -n 5 <<< "$v")"
      if [ -z "$MODE" ]; then v=$(python3 kicad/gen/route_board.py --check 2>&1 | quiet) || while IFS= read -r l; do miss "$l"; done <<< "$v"; fi
    fi
  fi
  command -v ngspice > /dev/null || miss "ngspice (the gate runs the simulations)"
  if [ -n "$bad" ]; then ENDED=1; echo "build.sh cannot start. Missing or not right:$bad"; echo "Nothing has been changed."; exit 2; fi
}

# ---- one stage of the chain
stage() {       # stage [-l] NAME COMMAND...: run it and show what it prints (TAIL=n: the last n lines). A failure ends the chain;
  local may="" rc=0; if [ "$1" = -l ]; then may=1; shift; fi      # -l: exit code 3, "something is left", is handed back to the caller
  local name=$1; shift; echo "== $name"
  if [ -n "${TAIL:-}" ]; then
    "$@" > "$TMP/log" 2>&1 || rc=$?
    quiet < "$TMP/log" | tail -n "$([ $rc = 0 ] && echo "$TAIL" || echo 40)"
  else "$@" 2>&1 | quiet || rc=${PIPESTATUS[0]}; fi
  if [ $rc = 3 ] && [ -n "$may" ]; then return 3; fi
  [ $rc = 0 ] || stop "$name" "$rc"
}

stop() {        # stop STAGE [EXIT CODE]: the end of a run that did not succeed
  ENDED=1; echo; echo "== STOPPED at: $1${2:+ (exit code $2)}, after $((SECONDS / 60)) min $((SECONDS % 60)) s"
  if [ "$STATE" = routed ]; then
    rename_zip gerbers gerbers-NOT-VERIFIED        # (the order package script may have failed after writing it)
    echo "   The board is complete (0 open connections, 0 DRC errors), but it is not verified:"
    if ls production/"$P"/*-NOT-VERIFIED.zip > /dev/null 2>&1; then echo "   its Gerber file is called ...-NOT-VERIFIED.zip. Do not order from it."; else echo "   there is no order package."; fi
    publish "NOT VERIFIED: " || true
    echo "   When the cause is removed:  kicad/gen/build.sh $P --no-route"
  else
    echo "   There is no complete board. Nothing in this tree has changed."
    if [ -d "$TMP/attempt" ]; then
      rm -rf "$ROOT/kicad/routing/$P/attempt"; mkdir -p "$ROOT/kicad/routing/$P"; cp -R "$TMP/attempt" "$ROOT/kicad/routing/$P/"
      echo "   The best attempt: kicad/routing/$P/attempt/ (the next run that fails overwrites it)"
    fi
  fi
  exit 1
}

rename_zip() { local f; for f in production/"$P"/*-"$1".zip; do if [ -f "$f" ]; then mv "$f" "${f%-"$1".zip}-$2.zip"; fi; done; }

# ---- autorouter, open links, ground vias, tidy; again with the next via cost when something is left
route_board() {
  local via score best="" ran links left rules
  cp "$PCB" "$TMP/placed"
  for via in $VIAS; do
    cp "$TMP/placed" "$PCB"; score=0; left=""; rules=0; ran=1
    stage "autoroute, via cost $via" python3 kicad/gen/route_board.py --in "$PCB" --via-cost "$via" --work "$TMP/routing-$via"
    if stage -l "close the open links" python3 kicad/gen/finish_routes.py --in "$PCB"; then
      stage -l "pull traces apart" python3 kicad/gen/pull_apart.py --in "$PCB" || true      # (what is left of it: the layout rules below decide)
      stage "stitch the grounds" python3 kicad/gen/stitch.py --in "$PCB"
      stage -l "tidy the tracks" python3 kicad/gen/tidy_tracks.py --in "$PCB" || { score=100; left=", something the tidy stage could not mend"; }
    fi
    links=$(open_links) || { tail -n 5 "$TMP/log"; stop "DRC of the routed board"; }
    if [ "$links" = 0 ]; then
      echo "== layout rules of the gate"
      python3 - "$P" > "$TMP/log" 2>&1 <<'PY' || true
import contextlib, io, sys
sys.path.insert(0, "kicad/gen"); P = sys.argv[1]
import gate, gen_kicad as g, layout_checks
g.set_profile(P); g.COMPONENTS.clear(); g.build(); rep = gate.Report()
with contextlib.redirect_stdout(io.StringIO()): layout_checks.run(rep, gate.Context(P))
for group, ok, text in rep.rows:
    if not ok: print(f"  not met: {group}: {text}")
print(f"{len(rep.rows) - rep.fail} of {len(rep.rows)} met")
PY
      quiet < "$TMP/log" | tail -n 30
      rules=$(grep -c '^  not met: ' "$TMP/log" || true)
      if ! grep -qE '^[0-9]+ of [0-9]+ met$' "$TMP/log"; then ran=0; fi      # they did not run: no other routing helps, the gate will say why
    fi
    score=$((score + rules + 1000 * links))
    if [ -z "$best" ] || [ $score -lt "$best" ]; then
      best=$score; rm -rf "$TMP/attempt"; mkdir "$TMP/attempt"
      cp "${PCB%.kicad_pcb}".kicad_{pcb,pro,dru} "$TMP/attempt/"; cp "$TMP/routing-$via"/*.{dsn,ses,log} "$TMP/attempt/"
    fi
    if [ $score = 0 ] || [ $ran = 0 ]; then break; fi
    echo "== via cost $via is not good enough: $links open connection(s) or DRC error(s)$left, $rules layout rule(s) not met"
  done
  cp "$TMP/attempt/$(basename "$PCB")" "$PCB"
  if [ "$best" -ge 1000 ]; then stop "routing: $((best / 1000)) open connection(s) or DRC error(s) left in the best attempt"; fi
}
open_links() {  # open connections + DRC errors of the board, as KiCad counts them
  PYTHONPATH=kicad/gen python3 -c 'import sys; from route_board import run_drc; d = run_drc(sys.argv[1]); print(len(d["unconnected_items"]) + sum(v["severity"] == "error" for v in d["violations"]))' "$PCB" 2> "$TMP/log" | tail -n 1
}

# ---- back into the tree: the files this run has changed, and only those
written() {     # "checksum  file" of everything below $1 that the chain can write
  (cd "$1" && find bom kicad production spice -type f ! -path 'kicad/routing/*' ! -name '*.jar' ! -name '*.kicad_prl' ! -name fp-info-cache ! -name '*.pyc' -exec sha256sum {} + | LC_ALL=C sort -k 2)
}
publish() {     # publish [PREFIX]
  trap '' INT TERM HUP
  written "$W" > "$TMP/after"; written "$ROOT" > "$TMP/now"; mkdir -p "$ROOT/kicad/routing/$P"
  if [ -d "$TMP/attempt" ]; then cp "$TMP/attempt"/*.{dsn,ses,log} "$ROOT/kicad/routing/$P/"; fi      # what the router was given and gave back
  python3 - "$TMP" "$W" "$ROOT" "$P" "$PCB" "${1:-}" <<'PY'
import os, shutil, sys
tmp, stage, root, profile, pcb, prefix = sys.argv[1:]
before, after, now = ({l[66:].rstrip("\n"): l[:64] for l in open(os.path.join(tmp, f))} for f in ("before", "after", "now"))
mine = sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))
scratch = os.path.join(root, "kicad", "routing", profile)
clash = [f for f in mine if now.get(f) not in (before.get(f), after.get(f))]
if clash:       # somebody worked on them while the run was going on
    new = os.path.join(scratch, "new"); shutil.rmtree(new, ignore_errors=True)
    for f in mine:
        if f in after: os.makedirs(os.path.dirname(os.path.join(new, f)), exist_ok=True); shutil.copy2(os.path.join(stage, f), os.path.join(new, f))
    print("== NOT copied back, because these files have been changed here in the meantime:\n   " + "\n   ".join(clash))
    print(f"   The files of this run are in {os.path.relpath(new, root)}/")
    sys.exit(1)
late = [f for f in before if f.startswith(("kicad/gen/", "spice/")) and f not in mine and now.get(f) != before[f]]
if pcb in mine and pcb in now: shutil.copy2(os.path.join(root, pcb), os.path.join(scratch, "replaced.kicad_pcb"))
parts = [(os.path.join(root, f) + ".part", os.path.join(root, f)) for f in mine if f in after]
try:            # all of them beside their places first: when the disk is full nothing has changed yet
    for part, to in parts: os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy2(os.path.join(stage, os.path.relpath(to, root)), part)
except OSError as e:
    for part, _ in parts:
        if os.path.exists(part): os.remove(part)
    sys.exit(f"== NOT copied back, nothing in this tree has changed: {e}")
for part, to in parts: os.replace(part, to)
for f in mine:
    if f not in after and os.path.exists(os.path.join(root, f)): os.remove(os.path.join(root, f))
print(f"== {prefix}{len(mine)} file(s) of this tree renewed" + (f"; the board that was there is kept as kicad/routing/{profile}/replaced.kicad_pcb" if pcb in mine and pcb in now else ""))
for f in mine: print("   " + f + ("" if f in after else "   (deleted: it belonged to the board before)"))
if late: print("== NOTE: changed here while the run was going on. The board is made and checked with what they were before; run build.sh again:\n   " + "\n   ".join(late))
PY
}

main "$@"; exit
