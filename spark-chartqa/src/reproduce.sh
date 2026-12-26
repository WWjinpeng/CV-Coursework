#!/usr/bin/env bash
# From the project root, after starting src/serve.sh in another terminal.
set -euo pipefail
out="${1:-rerun}"
if [[ -e "$out" ]]; then
  echo "Choose a new directory to avoid mixing runs." >&2
  exit 1
fi
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1
python3 src/evaluate.py --pilot --out "$out"
python3 src/evaluate.py --out "$out"
python3 src/controls.py --out "$out"
python3 src/shift.py --out "$out"
python3 src/analysis.py --folder "$out"
python3 src/check_images.py --folder "$out" | tee "$out/image-checks.txt"
