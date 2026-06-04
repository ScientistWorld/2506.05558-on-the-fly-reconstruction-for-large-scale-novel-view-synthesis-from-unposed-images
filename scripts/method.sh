#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPERIMENT="${EXPERIMENT:-mipnerf360_unposed_nvs}"
DATA_DIR="${DATA_DIR:-$ROOT_DIR/data/downloads/MipNerf360/garden}"
if [ ! -d "$DATA_DIR" ]; then
    DATA_DIR="$ROOT_DIR/data/downloads/MipNeRF360/garden"
fi
OUT_DIR="${OUT_DIR:-$ROOT_DIR/checkpoints/on_the_fly_mipnerf360_garden}"
TEST_HOLD="${TEST_HOLD:-8}"
METHOD_NAME="${METHOD_NAME:-ours}"

mkdir -p "$OUT_DIR"

export XFEAT_WEIGHTS="${XFEAT_WEIGHTS:-$ROOT_DIR/data/downloads/models/xfeat.pt}"
export DEPTH_ANYTHING_V2_WEIGHTS="${DEPTH_ANYTHING_V2_WEIGHTS:-$ROOT_DIR/data/downloads/models/depth_anything_v2_vitl.pth}"

cd "$ROOT_DIR/method/on-the-fly-nvs"
python train.py \
    -s "$DATA_DIR" \
    -m "$OUT_DIR" \
    --test_hold "$TEST_HOLD" \
    --test_frequency -1 \
    --viewer_mode none \
    --display_runtimes

python - "$OUT_DIR/run_manifest.json" "$EXPERIMENT" "$DATA_DIR" "$TEST_HOLD" <<'PY'
import json
import sys
from pathlib import Path

manifest_path = Path(sys.argv[1])
manifest = {
    "experiment": sys.argv[2],
    "data_dir": sys.argv[3],
    "test_hold": int(sys.argv[4]),
    "method": "official_on_the_fly_nvs",
    "uses_precomputed_poses": False,
    "uses_colmap_poses": False,
    "notes": "Official on-the-fly reconstruction from ordered unposed images.",
}
manifest_path.write_text(json.dumps(manifest, indent=2))
PY

cd "$ROOT_DIR"
bash scripts/evaluate.sh "$OUT_DIR" "$DATA_DIR" "$METHOD_NAME" "$EXPERIMENT"
