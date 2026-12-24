#!/usr/bin/env bash
# KiCad's own rule checks of one board, with the reports in kicad/reports/ (the committed evidence for the
# numbers in kicad/PCB-NOTES.md):
#   <profile>-erc.rpt     the schematic   (kicad-cli sch erc)
#   <profile>-drc.json    the board       (kicad-cli pcb drc, all severities); tht: also demo-drc.json
#
#   kicad/gen/check.sh smd             # the files as they are. The board has to be complete: open links are a failure
#   kicad/gen/check.sh smd --placed    # the same for a board that is placed but not routed yet
#   kicad/gen/check.sh smd --regen     # regenerate schematic, placed board and parts lists first, then as --placed.
#                                      # This REPLACES the routed board (a copy goes to kicad/routing/<profile>/)
#
# Exit code 0: both checks ran and found nothing, not even a warning. 1: they found something, or one of them did not
# run. A report is deleted before its check starts, so what lies in kicad/reports/ afterwards is never an older board's
# (until 2026-12 this script always ended with 0, and read the previous report when KiCad had failed: errata #61).
#
# The full test is kicad/gen/verify.py; from a changed generator to the order package: kicad/gen/build.sh.
set -euo pipefail
export LC_ALL=C.UTF-8 LC_MESSAGES=C.UTF-8 LANG=C.UTF-8 LANGUAGE=en      # English reports, whatever language the desktop has (KiCad passes over a C locale and takes the next variable: so all of them)
cd "$(dirname "$0")/../.."
P=${1:-tht}; MODE=${2:---no-regen}
case "$P" in
  tht) DIR=kicad;     N=cambridge_reverb;     BOMF="";;
  smd) DIR=kicad/smd; N=cambridge_reverb_smd; BOMF="--jlc";;
  *) echo "usage: check.sh smd|tht [--placed | --regen]"; exit 2;;
esac
case "$MODE" in --no-regen|--placed|--regen) ;; *) echo "usage: check.sh smd|tht [--placed | --regen]"; exit 2;; esac
R=kicad/reports; mkdir -p "$R"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
# KiCad with its own library tables and settings instead of the user's: the same result on every machine
if [ -z "${KICAD_CONFIG_HOME:-}" ]; then export KICAD_CONFIG_HOME=$TMP/config; mkdir "$KICAD_CONFIG_HOME"; fi

if [ "$MODE" = --regen ]; then
  quiet() { grep -vE '^$|Debug:' || true; }
  if [ -f "$DIR/$N.kicad_pcb" ]; then
    mkdir -p "kicad/routing/$P"; cp -p "$DIR/$N.kicad_pcb" "kicad/routing/$P/replaced.kicad_pcb"; echo "(the board that was there: kicad/routing/$P/replaced.kicad_pcb)"
  fi
  rm -f "$R/$P-erc.rpt" "$R/$P-drc.json"
  python3 kicad/gen/gen_kicad.py --profile "$P" 2>&1 | quiet || { echo "gen_kicad.py FAILED"; exit 1; }
  python3 kicad/gen/gen_classa.py 2>&1 | quiet || { echo "gen_classa.py FAILED"; exit 1; }
  python3 kicad/gen/gen_pcb.py --profile "$P" 2>&1 | quiet || { echo "gen_pcb.py FAILED"; exit 1; }
  python3 kicad/gen/gen_bom.py --profile "$P" $BOMF 2>&1 | quiet || { echo "gen_bom.py FAILED"; exit 1; }
  MODE=--placed
fi

bad=0
# ---- schematic. (ERC goes first: with a new settings folder it is the command that makes KiCad write its library table)
rm -f "$R/$P-erc.rpt"; rc=0
kicad-cli sch erc --severity-all --exit-code-violations -o "$TMP/erc" "$DIR/$N.kicad_sch" > "$TMP/log" 2>&1 || rc=$?
if [ -s "$TMP/erc" ] && { [ $rc = 0 ] || [ $rc = 5 ]; }; then       # 5: it ran and found something
  sed -E '1,3s/^(ERC report \()[^,)]*, /\1/' "$TMP/erc" > "$R/$P-erc.rpt"        # (without the time of day: the same schematic gives the same file)
  n=$(grep -cE '^\[' "$R/$P-erc.rpt" || true); echo "ERC[$P] $n violation(s)"
  if [ $rc != 0 ] || [ "$n" != 0 ]; then bad=1; grep -A3 -E '^\[' "$R/$P-erc.rpt" | head -20 || true; fi
else
  echo "ERC[$P] DID NOT RUN (kicad-cli exit $rc): $(tail -c 300 "$TMP/log" | tr '\n' ' ')"; bad=1
fi

# ---- boards
drc() {     # drc REPORT BOARD placed|routed
  rm -f "$R/$1" "$TMP/drc"; local rc=0
  kicad-cli pcb drc --severity-all --format json -o "$TMP/drc" "$2" > "$TMP/log" 2>&1 || rc=$?
  if [ $rc != 0 ] || [ ! -s "$TMP/drc" ]; then
    echo "DRC[$(basename "$2" .kicad_pcb)] DID NOT RUN (kicad-cli exit $rc): $(tail -c 300 "$TMP/log" | tr '\n' ' ')"; return 1
  fi
  python3 - "$TMP/drc" "$R/$1" "$(basename "$2" .kicad_pcb)" "$3" <<'PY'
import collections, json, sys
src, dst, name, state = sys.argv[1:]
d = json.load(open(src)); d.pop("date")                  # (the same board gives the same file)
with open(dst, "w") as f: f.write(json.dumps(d, indent=4) + "\n")
V, links = d["violations"], len(d["unconnected_items"]); n = {s: collections.Counter(v["type"] for v in V if v["severity"] == s) for s in ("error", "warning")}
print(f"DRC[{name}] unconnected={links} errors={sum(n['error'].values())} {dict(n['error'])} warnings={sum(n['warning'].values())} {dict(n['warning'])}")
# a board that is not routed has open links, and its via escapes lead nowhere yet
real = [v for v in V if state == "routed" or v["type"] not in ("track_dangling", "via_dangling")]
for v in real[:12]: print(f"  {v['severity']}: {v['description']} -- " + " / ".join(f"{i['description']} at ({i['pos']['x']:.2f}, {i['pos']['y']:.2f})" for i in v["items"]))
for u in d["unconnected_items"][:12] if state == "routed" else []: print("  open: " + " <-> ".join(i["description"] for i in u["items"]))
sys.exit(1 if real or (state == "routed" and links) else 0)
PY
}
state=routed; [ "$MODE" = --placed ] && state=placed
drc "$P-drc.json" "$DIR/$N.kicad_pcb" $state || bad=1
if [ "$P" = tht ]; then drc demo-drc.json kicad/power_section_demo.kicad_pcb routed || bad=1; fi
[ $bad = 0 ] || echo "check.sh [$P]: NOT clean"
exit $bad
