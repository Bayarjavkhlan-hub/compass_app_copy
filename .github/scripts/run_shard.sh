#!/usr/bin/env bash
# Scaling experiment (maestro-scaling.yml): runs this runner's share of the
# flows on its one emulator and records how long it took.
# Usage: run_shard.sh <shard_count> <shard_index (0-based)>
# Writes scaling/<count>-<index>/times.txt with one line per suite:
#   <suite> <shard_count> <shard_index> <flows_run> <seconds> <exit_status>
set -uo pipefail

count=$1
index=$2
out="scaling/$count-$index"
mkdir -p "$out"

echo "boot $count $index 0 $(( $(date +%s) - $(cat "$RUNNER_TEMP/boot_start") )) 0" >> "$out/times.txt"

# Same emulator preparation as run_maestro.sh.
adb shell settings put global hide_error_dialogs 1 || true
adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null 2>&1 || true
maestro hierarchy > /dev/null 2>&1 || sleep 10

# The "large" suite repeats the 5 flows 4 times, as a stand-in for a 20-flow
# suite. The copies sit next to flows/ so their ../subflows paths still work.
for r in 2 3 4; do
  mkdir -p ".maestro/copy$r"
  cp .maestro/flows/*.yaml ".maestro/copy$r/"
done

failed=0
run_suite() { # <suite name> <flow files...>
  local name=$1
  shift
  local all=("$@") mine=() i
  # Round-robin split: flow i goes to shard (i mod count), like --shard-split.
  for i in "${!all[@]}"; do
    if (( i % count == index )); then mine+=("${all[$i]}"); fi
  done
  echo "::group::$name suite: ${#mine[@]} flows on shard $((index + 1))/$count"
  local start end status
  start=$(date +%s)
  maestro test "${mine[@]}" --format junit --output "$out/$name.xml" \
    --test-output-dir "$out/$name-run"
  status=$?
  end=$(date +%s)
  echo "::endgroup::"
  echo "$name $count $index ${#mine[@]} $((end - start)) $status" >> "$out/times.txt"
  [ $status -eq 0 ] || failed=1
}

base=(.maestro/flows/*.yaml)
run_suite small "${base[@]}"
run_suite large "${base[@]}" .maestro/copy2/*.yaml .maestro/copy3/*.yaml .maestro/copy4/*.yaml

cat "$out/times.txt"
exit $failed
