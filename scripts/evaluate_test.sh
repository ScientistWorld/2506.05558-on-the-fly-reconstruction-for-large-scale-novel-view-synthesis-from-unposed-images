#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

OUTPUT_ROOT="${1:-checkpoints}"
DATA_ROOT="${2:-data/downloads/MipNeRF360}"
METHOD_NAME="${3:-}"
EXPERIMENT="${4:-mipnerf360_unposed_nvs}"

CMD=(
    python eval/test/evaluate.py
    --output-root "$OUTPUT_ROOT"
    --data-root "$DATA_ROOT"
    --experiment "$EXPERIMENT"
    --scores-path scoring/scores_test.json
    --train-scores scoring/scores_train.json
)

if [ -n "$METHOD_NAME" ]; then
    CMD+=(--method-name "$METHOD_NAME")
fi

"${CMD[@]}"
