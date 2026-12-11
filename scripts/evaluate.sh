#!/bin/bash
# Score the methods under an output root (default checkpoints/) on the validation views and
# write scoring/scores.json. Same evaluator as scripts/evaluate_train.sh.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

OUTPUT_ROOT="${1:-checkpoints}"
python eval/train/evaluate.py --output-root "$OUTPUT_ROOT" --scores-path scoring/scores.json
