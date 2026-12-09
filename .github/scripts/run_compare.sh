#!/usr/bin/env bash
# Times Maestro and Appium on the same booted device with the app installed.
# Usage: run_compare.sh <android|ios> <round>   (iOS also needs $UDID)
# Writes compare/<platform>-<round>/times.txt with lines:
#   <tool> <phase> <seconds> <status> [<tests passed>/<tests run>]
# Odd rounds run Maestro first, even rounds Appium first. No reruns: this
# workflow measures raw reliability.
set -uo pipefail

platform="$1"
round="$2"
out="compare/$platform-$round"
mkdir -p "$out"
times="$out/times.txt"
: > "$times"

now() { date +%s; }
record() { echo "$*" | tee -a "$times"; }

# "<passed>/<run>" from a JUnit XML file.
junit_counts() {
  python3 - "$1" <<'PY' 2>/dev/null || echo "0/0"
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
run = sum(int(s.get("tests", 0)) for s in suites)
bad = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) + int(s.get("skipped", 0)) for s in suites)
print(f"{run - bad}/{run}")
PY
}

if [ "$platform" = android ]; then
  adb shell settings put global hide_error_dialogs 1 || true
  adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null 2>&1 || true
fi

# --- Setup (installs only; device drivers start inside each run) ----------
t=$(now)
curl -fsSL "https://get.maestro.mobile.dev" | bash > "$out/maestro-install.log" 2>&1
export PATH="$HOME/.maestro/bin:$PATH"
record maestro setup $(( $(now) - t )) ok

t=$(now)
{
  npm install -g "appium@$APPIUM_VERSION"
  if [ "$platform" = android ]; then
    appium driver install "uiautomator2@$UIAUTOMATOR2_VERSION"
  else
    appium driver install "xcuitest@$XCUITEST_VERSION"
  fi
  python3 -m pip install -r appium/requirements.txt
} > "$out/appium-install.log" 2>&1
appium --log "$out/appium-server.log" --log-level info > /dev/null 2>&1 &
for _ in $(seq 1 60); do curl -fs http://127.0.0.1:4723/status > /dev/null && break; sleep 1; done
record appium setup $(( $(now) - t )) ok

# Each tool's on-device driver is stopped after its suite: on Android both
# use the single UiAutomator connection, so they cannot run side by side.
stop_maestro_driver() {
  if [ "$platform" = android ]; then
    adb shell am force-stop dev.mobile.maestro > /dev/null 2>&1 || true
    adb shell am force-stop dev.mobile.maestro.test > /dev/null 2>&1 || true
  else
    xcrun simctl terminate "$UDID" dev.mobile.maestro-driver-iosUITests.xctrunner > /dev/null 2>&1 || true
  fi
}
stop_appium_driver() {
  if [ "$platform" = android ]; then
    adb shell am force-stop io.appium.uiautomator2.server > /dev/null 2>&1 || true
    adb shell am force-stop io.appium.uiautomator2.server.test > /dev/null 2>&1 || true
  else
    xcrun simctl terminate "$UDID" com.facebook.WebDriverAgentRunner.xctrunner > /dev/null 2>&1 || true
  fi
}

run_maestro() {
  local t status
  t=$(now)
  maestro test .maestro --format junit --output "$out/maestro.xml" \
    --test-output-dir "$out/maestro-run" > "$out/maestro.log" 2>&1
  status=$?
  record maestro suite $(( $(now) - t )) "$([ $status -eq 0 ] && echo ok || echo fail)" "$(junit_counts "$out/maestro.xml")"
  stop_maestro_driver
}

run_appium() {
  local t status
  t=$(now)
  (cd appium && PLATFORM="$platform" IOS_UDID="${UDID:-}" APPIUM_ARTIFACTS="../$out/appium-run" \
    python3 -m pytest -v --junitxml "../$out/appium.xml") > "$out/appium.log" 2>&1
  status=$?
  record appium suite $(( $(now) - t )) "$([ $status -eq 0 ] && echo ok || echo fail)" "$(junit_counts "$out/appium.xml")"
  record appium session-start "$(cat "$out/appium-run/session_start_seconds.txt" 2>/dev/null || echo 0)" ok
  stop_appium_driver
}

if [ $(( round % 2 )) -eq 1 ]; then
  run_maestro; run_appium
else
  run_appium; run_maestro
fi
[ "$platform" = android ] && adb logcat -d > "$out/logcat.txt" 2> /dev/null
exit 0
