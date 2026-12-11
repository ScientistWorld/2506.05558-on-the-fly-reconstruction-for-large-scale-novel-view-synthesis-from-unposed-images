#!/bin/bash
# Train slice: score every method directory under checkpoints/ on the validation held-out
# views (same procedure as the hidden test, other half of the held-out views).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

rm -f scoring/scores_train.json
python eval/train/evaluate.py
