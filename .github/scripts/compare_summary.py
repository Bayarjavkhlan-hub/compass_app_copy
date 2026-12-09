"""Summarise compare/<platform>-<round>/times.txt into a Markdown table."""
import pathlib
import statistics
import sys

rows = {}  # (platform, tool, phase) -> list of (seconds, status, counts)
for f in sorted(pathlib.Path(sys.argv[1]).glob("*/times.txt")):
    platform = f.parent.name.rsplit("-", 1)[0]
    for line in f.read_text().splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        tool, phase, secs, status = parts[:4]
        counts = parts[4] if len(parts) > 4 else ""
        rows.setdefault((platform, tool, phase), []).append((int(secs), status, counts))

print("## Maestro vs Appium\n")
print("| Platform | Tool | Phase | Median (s) | All rounds (s) | Suites passed | Tests passed per round |")
print("| --- | --- | --- | --- | --- | --- | --- |")
for (platform, tool, phase), vals in sorted(rows.items()):
    secs = [v[0] for v in vals]
    ok = sum(v[1] == "ok" for v in vals)
    counts = ", ".join(v[2] for v in vals if v[2])
    print(f"| {platform} | {tool} | {phase} | {statistics.median(secs):.0f} | "
          f"{', '.join(map(str, secs))} | {ok}/{len(vals)} | {counts} |")
