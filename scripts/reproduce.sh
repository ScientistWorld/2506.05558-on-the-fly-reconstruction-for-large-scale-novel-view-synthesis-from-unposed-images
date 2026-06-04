#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

required_artifacts=(
    "data/downloads/MipNeRF360/garden"
    "data/downloads/MipNeRF360/counter"
    "data/downloads/MipNeRF360/bonsai"
    "method/on-the-fly-nvs/submodules/accelerated_features/weights/xfeat.pt"
    "method/on-the-fly-nvs/models/depth_anything_v2_vitl.pth"
)

for artifact in "${required_artifacts[@]}"; do
    if [ ! -e "$artifact" ]; then
        echo "Missing required artifact: $artifact" >&2
        echo "Run scripts/download.sh on an internet-enabled node before submitting compute jobs." >&2
        exit 1
    fi
done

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
