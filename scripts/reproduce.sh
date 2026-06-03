#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

bash scripts/download.sh

for scene in garden counter bonsai; do
    case "$scene" in
        garden) method_name="ours" ;;
        counter) method_name="ours_counter" ;;
        bonsai) method_name="ours_bonsai" ;;
    esac
    DATA_DIR="$ROOT_DIR/data/downloads/MipNeRF360/$scene" \
    OUT_DIR="$ROOT_DIR/checkpoints/on_the_fly_mipnerf360_$scene" \
    METHOD_NAME="$method_name" \
    EXPERIMENT="mipnerf360_unposed_nvs" \
        bash scripts/method.sh
done

python eval/aggregate_scene_scores.py
python validate.py --compare
