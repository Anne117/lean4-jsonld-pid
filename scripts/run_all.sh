#!/usr/bin/env bash
# Full pipeline: CSV -> JSON-LD -> validation -> Lean -> proof check.
# Usage: scripts/run_all.sh examples/simple-loop/pid.csv [outdir]
set -euo pipefail
CSV="${1:?usage: run_all.sh <pid.csv> [outdir]}"
OUT="${2:-out}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

mkdir -p "$OUT"
python3 "$ROOT/scripts/pid_to_jsonld.py" "$CSV" -o "$OUT/pid.jsonld" --pretty
python3 "$ROOT/scripts/validate_pid.py" "$OUT/pid.jsonld"
python3 "$ROOT/scripts/gen_lean.py" "$OUT/pid.jsonld" -o "$ROOT/lean/PidData.lean"

if command -v lake >/dev/null 2>&1; then
  ( cd "$ROOT/lean" && lake build )
else
  echo "lake not found: skipping proof step (install elan to enable it)" >&2
fi
