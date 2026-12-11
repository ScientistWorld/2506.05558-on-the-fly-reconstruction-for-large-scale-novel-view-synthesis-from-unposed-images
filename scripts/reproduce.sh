#!/bin/bash
# Reference run: the paper's on-the-fly method on the three MipNeRF360 scenes, written to
# checkpoints/ours/<scene>/, then scored on the validation (train) and hidden (test) views.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

for artifact in data/downloads/MipNeRF360/garden/images data/downloads/MipNeRF360/counter/images \
        data/downloads/MipNeRF360/bonsai/images data/downloads/MipNeRF360_val \
        data/downloads/models/xfeat.pt data/downloads/models/depth_anything_v2_vitl.pth \
        data/downloads/models/vgg16-397923af.pth; do
    if [ ! -e "$artifact" ]; then
        echo "Missing $artifact: run scripts/download.sh on a node with internet first." >&2
        exit 1
    fi
done

for scene in garden counter bonsai; do
    rm -rf "checkpoints/ours/$scene"
    SCENE="$scene" OUT_DIR="$ROOT_DIR/checkpoints/ours/$scene" bash scripts/method.sh
done

bash scripts/evaluate_train.sh
cp scoring/scores_train.json scoring/scores.json
if [ -d eval/test ]; then
    bash scripts/evaluate_test.sh
fi
python validate.py --compare || true
