#!/usr/bin/env bash
# Run every simulation in this folder and write what it found to spice/results/<deck>.txt: the evidence for the numbers in
# the documents, and what the gate (kicad/gen/spice_checks.py) reads. Prints the same as it goes.
#
#   bash spice/run_all.sh              every *.cir, then the whole amplifier (full_amp.py)
#   bash spice/run_all.sh --quick      every *.cir, then only the quick part of full_amp.py, which writes no file
#   bash spice/run_all.sh --decks      every *.cir and nothing else (seconds)
#   bash spice/run_all.sh ac_mrb ...   only these decks
#   SPICE_RESULTS=DIR ...              write to DIR instead of spice/results (the gate does that, to compare)
#   SPICE_JOBS=N ...                   ngspice processes at a time (default: one per core)
#
# Needs ngspice (apt install ngspice; version 42 was used), full_amp.py also python3 with numpy, and kicad-cli.
#
# Exit code 0 only when every deck ran without an error. ngspice itself returns 0 after a failed measurement, an unknown
# vector or a rejected "alter" and goes on with the old value (errata #59), so everything it prints is searched for such
# messages. They also go into the results file, behind "!!": the numbers beside such a line are worth nothing.
# A deck is any *.cir here: a new one is run without being entered anywhere.
set -u
export LC_ALL=C                            # sorting, upper and lower case and decimal points the same everywhere
start=$SECONDS
out=${SPICE_RESULTS:-$(dirname "$0")/results}
mkdir -p "$out" && out=$(cd "$out" && pwd) && cd "$(dirname "$0")" || exit 1
command -v ngspice > /dev/null || { echo "ngspice not found (apt install ngspice)"; exit 1; }
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

# Netlists that are not for ngspice, with the reason.
not_for_ngspice() { case $1 in
  power_amp_lm1875) echo "the output stage for LTspice; the decks beside it do its work here" ;;
esac; }
# A message that is the expected RESULT of a deck (regular expression), with the reason.
expected() { case $1 in
  sweep_lfo_speed_recovered) echo 'NO-OSCILLATION' ;;       # shows that the recovered LFO network does not run (errata #19)
esac; }
# What counts as an error, in any mixture of upper and lower case. "... stepping failed" is not one: ngspice then tries the
# next method, and when the last one does not find a working point either, it says "Transient op started".
BAD='error|cannot|failed|not available|zero length|no such |unknown|unrecognized|undefined|unable to|singular matrix|aborted|interrupted|too small|no simulations run|transient op started|no-oscillation|= *-?(nan|inf)'
NOT_BAD='(gmin|source) stepping failed'

# Results without ngspice's chatter. Only lines that are known to be chatter go: an unknown line stays.
clean() { awk '
  { sub(/.*\r/, "") }                                               # the running "Reference value" counter
  /^Initial Transient Solution/ { table = 1; next }                 # ... and the table of node voltages under it
  table == 1 { if (/^----+ +-+ *$/) table = 2; next }
  table == 2 { if (/^[ \t]*$/) table = 0; next }
  /^[ \t]*$/ { next }
  /^(Note: |Circuit: |Reset re-loads circuit |Doing analysis at TEMP |No\. of Data Rows : |Using transient initial conditions)/ { next }
  { print }' "$1"; }

mode=full; decks=""
for a in "$@"; do case $a in
  --quick) mode=quick ;;
  --decks) mode=decks ;;
  -*) echo "unknown option $a (see the head of $0)"; exit 2 ;;
  *) a=$(basename "$a" .cir); [ -f "$a.cir" ] || { echo "no deck $a.cir in spice/"; exit 2; }; decks="$decks $a"; mode=some ;;
esac; done
[ -n "$decks" ] || decks=$(for f in *.cir; do echo "${f%.cir}"; done | sort)

# ulimit: a deck that does not come to an end is stopped after ten minutes of computing (the slowest one needs seconds)
run=""; for d in $decks; do [ -n "$(not_for_ngspice "$d")" ] || run="$run $d"; done
export tmp
printf '%s\n' $run | xargs -P "${SPICE_JOBS:-$(nproc 2> /dev/null || echo 2)}" -I{} sh -c \
  'ulimit -t 600; ngspice -n -b "{}.cir" > "$tmp/{}.out" 2> "$tmp/{}.err" < /dev/null; echo $? > "$tmp/{}.rc"'

failed=""; n=0
for d in $decks; do                       # in alphabetical order, whichever finished first
  echo "=== $d"
  why=$(not_for_ngspice "$d")
  if [ -n "$why" ]; then echo "    not run: $why"; echo; continue; fi
  n=$((n + 1)); rc=$(cat "$tmp/$d.rc" 2> /dev/null || echo "?")
  { echo "# $(head -1 "$d.cir")"; clean "$tmp/$d.out"; } > "$tmp/$d.txt"
  want=$(expected "$d")
  sed 's/.*\r//' "$tmp/$d.out" "$tmp/$d.err" | grep -iE -- "$BAD" | grep -viE -- "$NOT_BAD" | { [ -n "$want" ] && grep -vE -- "$want" || cat; } \
    | sort | uniq -c | sed 's/^ *1 //; s/^ *\([0-9][0-9]*\) \(.*\)/\2   (\1 times)/; s/^/!! /' > "$tmp/$d.bad"
  [ "$rc" = 0 ] || echo "!! ngspice stopped with exit code $rc" >> "$tmp/$d.bad"
  [ "$(grep -vcE '^(#|ngspice-[0-9.]+ done)' "$tmp/$d.txt")" -gt 0 ] || echo "!! the deck printed no result" >> "$tmp/$d.bad"
  cat "$tmp/$d.bad" >> "$tmp/$d.txt"
  cat "$tmp/$d.txt" > "$out/$d.txt" || failed="$failed $d"; tail -n +2 "$tmp/$d.txt"; echo
  [ -s "$tmp/$d.bad" ] && failed="$failed $d"
done

if [ $mode = full ] || [ $mode = quick ]; then
  if [ -f full_amp.py ]; then
    echo "=== full_amp ($mode)"
    if [ $mode = quick ]; then python3 full_amp.py --quick ${SPICE_JOBS:+--jobs "$SPICE_JOBS"}
    else python3 full_amp.py --out "$out/full_amp.txt" ${SPICE_JOBS:+--jobs "$SPICE_JOBS"}; fi || failed="$failed full_amp"
    echo
  fi
fi
stale=""
if [ $mode != some ]; then                # a result without a deck is evidence for nothing; it is named, not deleted
  for f in "$out"/*.txt; do
    b=$(basename "$f" .txt)
    if [ "$b" = full_amp ]; then [ -f full_amp.py ] && continue
    elif [ -f "$b.cir" ] && [ -z "$(not_for_ngspice "$b")" ]; then continue; fi
    stale="$stale $b.txt"
  done
fi

for d in $failed; do echo "FAILED: $d"; [ -f "$tmp/$d.bad" ] && head -5 "$tmp/$d.bad"; done
[ -z "$stale" ] || echo "FAILED: results without a deck, delete them:$stale"
case $mode in full) also=" and the whole amplifier" ;; quick) also=" and the quick part of full_amp.py" ;; *) also="" ;; esac
echo "$n decks$also run in $((SECONDS - start)) s, results in $out$([ -z "$failed" ] || echo "; FAILED:$failed")"
[ -z "$failed$stale" ]
