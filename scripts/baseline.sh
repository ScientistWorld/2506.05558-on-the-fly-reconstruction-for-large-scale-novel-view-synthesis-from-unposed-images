#!/bin/bash
# Trivial baselines (no reconstruction): nearest_frame or constant.
#   bash scripts/baseline.sh <nearest_frame|constant> [output root, default baseline/outputs]
# Then score them, e.g. python eval/train/evaluate.py --output-root baseline/outputs \
#   --scores-path tmp/baseline_scores.json
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
NAME="${1:?usage: baseline.sh <nearest_frame|constant> [output root]}"
OUT_ROOT="${2:-baseline/outputs}"
python baseline/simple_baselines.py "$NAME" "$OUT_ROOT"
