#!/bin/bash
# Run the paper's on-the-fly reconstruction on one scene and render its held-out queries.
#   SCENE=garden OUT_DIR=checkpoints/ours/garden bash scripts/method.sh [extra train.py args]
# Output: $OUT_DIR/test_images/<view>.png (what the evaluators score) plus the method's own
# reconstruction files (metadata.json, point_clouds/, colmap/).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCENE="${SCENE:?set SCENE to garden, counter or bonsai}"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/checkpoints/ours/$SCENE}"
DATA_DIR="${DATA_DIR:-$ROOT_DIR/data/downloads/MipNeRF360/$SCENE}"
QUERIES="$ROOT_DIR/data/queries/$SCENE.json"

export XFEAT_WEIGHTS="${XFEAT_WEIGHTS:-$ROOT_DIR/data/downloads/models/xfeat.pt}"
export DEPTH_ANYTHING_V2_WEIGHTS="${DEPTH_ANYTHING_V2_WEIGHTS:-$ROOT_DIR/data/downloads/models/depth_anything_v2_vitl.pth}"

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"
cd "$ROOT_DIR/method/on-the-fly-nvs"
python train.py \
    -s "$DATA_DIR" \
    -m "$OUT_DIR" \
    --queries "$QUERIES" \
    --viewer_mode none \
    "$@"
