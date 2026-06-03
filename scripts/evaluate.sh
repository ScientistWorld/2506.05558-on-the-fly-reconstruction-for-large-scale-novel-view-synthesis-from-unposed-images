#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

OUTPUT_DIR="${1:-checkpoints/on_the_fly_mipnerf360_garden}"
DATA_DIR="${2:-data/downloads/MipNerf360/garden}"
METHOD_NAME="${3:-ours}"
EXPERIMENT="${4:-mipnerf360_unposed_nvs}"

python eval/collect_scores.py \
    --output-dir "$OUTPUT_DIR" \
    --data-dir "$DATA_DIR" \
    --method-name "$METHOD_NAME" \
    --experiment "$EXPERIMENT" \
    --scores-path scoring/scores.json
