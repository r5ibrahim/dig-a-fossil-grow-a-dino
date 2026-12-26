#!/usr/bin/env bash
# Usage: bash tools/blender/style/run.sh <script.py> [args...]   Runs Blender without a window, at most 4 at a time.
blender="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
locks="${TEMP:-/tmp}/rebuild_blender_slots"; mkdir -p "$locks"
slot=""
for _ in $(seq 1 240); do
	for n in 1 2 3 4; do
		if mkdir "$locks/$n" 2>/dev/null; then slot="$locks/$n"; break 2; fi
		# a slot older than 10 minutes belongs to a run that died
		find "$locks/$n" -maxdepth 0 -mmin +10 -exec rmdir {} \; 2>/dev/null
	done
	sleep 1
done
[ -n "$slot" ] || { echo "No free Blender slot after 4 minutes"; exit 1; }
trap 'rmdir "$slot" 2>/dev/null' EXIT
script="$1"; shift
timeout 420 "$blender" --background --factory-startup --python-exit-code 1 --python "$script" -- "$@" 2>&1 | grep -v "^$\|Fra:\|^Saved:\|INFO\|Blender quit\|^Blender 5"
exit "${PIPESTATUS[0]}"
