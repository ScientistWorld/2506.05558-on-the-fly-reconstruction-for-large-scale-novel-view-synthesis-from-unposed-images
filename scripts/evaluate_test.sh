#!/bin/bash
# Hidden test: score every method directory under checkpoints/ on the hidden held-out views.
# No arguments. Any previous scoring/scores_test.json is removed first, so a crash can never
# leave stale numbers behind.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

rm -f scoring/scores_test.json
python eval/test/evaluate.py
