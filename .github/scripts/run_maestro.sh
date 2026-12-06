#!/usr/bin/env bash
# Runs the Maestro suite against the device that is already booted with the
# app installed. Usage: run_maestro.sh <android|ios>
# Writes: reports/maestro-<platform>.xml (JUnit) and maestro-debug/<platform>/
# (per-flow logs and screenshots) for the workflow to upload.
set -uo pipefail

platform="$1"
out="maestro-debug/$platform"
mkdir -p reports "$out"

# Screenshot + UI tree of whatever is on screen right now.
snapshot() {
  if [ "$platform" = android ]; then
    adb exec-out screencap -p > "$out/$1.png"
  else
    xcrun simctl io booted screenshot "$out/$1.png" > /dev/null
  fi
  maestro hierarchy > "$out/$1-hierarchy.json" 2> /dev/null || true
}

if [ "$platform" = android ]; then
  # A freshly booted CI emulator is overloaded and often shows a system
  # "Pixel Launcher isn't responding" dialog that covers the app. Hide such
  # dialogs and close any that is already open.
  adb shell settings put global hide_error_dialogs 1 || true
  adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null 2>&1 || true
fi

# The first Maestro command after install may fail while its on-device driver
# starts, so warm it up before the real run.
maestro hierarchy > /dev/null 2>&1 || sleep 10
snapshot before-tests

run_suite() { # <output dir>
  maestro test .maestro \
    --format junit \
    --output "reports/maestro-$platform.xml" \
    --test-output-dir "$1"
}

run_suite "$out/run"
status=$?

if [ $status -ne 0 ]; then
  snapshot after-failure
  [ "$platform" = android ] && adb logcat -d > "$out/logcat.txt" 2> /dev/null
  # Shared CI simulators occasionally hang the app (seen with the iOS debug
  # build: a white screen for minutes). Run the suite once more, keep the
  # first report for debugging, and flag the rerun so flakiness stays visible.
  mv "reports/maestro-$platform.xml" "$out/attempt-1.xml" 2> /dev/null
  echo "::warning::Maestro suite failed on $platform; rerunning once (first report: $out/attempt-1.xml)"
  run_suite "$out/run-retry"
  status=$?
  [ $status -ne 0 ] && snapshot after-retry-failure
fi
cp -r "$HOME/.maestro/tests/." "$out/maestro-tests/" 2> /dev/null || true
exit $status
