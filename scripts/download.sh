#!/bin/bash
set -euo pipefail

# Fetch everything the benchmark needs into data/downloads/ (idempotent).
#
#   data/downloads/MipNeRF360/<scene>/images/   input frames (unposed; 7 of every 8 frames)
#   data/downloads/MipNeRF360_val/<scene>/       validation held-out views (scored by eval/train/)
#   data/downloads/models/xfeat.pt               XFeat keypoint weights (reference method)
#   data/downloads/models/depth_anything_v2_vitl.pth   Depth-Anything-V2 (reference method)
#   data/downloads/models/vgg16-397923af.pth     VGG16 trunk for LPIPS (both evaluators)
#
# The scene archive is the paper's own MipNeRF360 release (garden, counter, bonsai at the
# paper's resolution). It is split by data/prepare/split_holdout.py and then deleted: the
# hidden-test views and the dataset's COLMAP poses (sparse/) are never kept under data/.
# Download size ~2.9 GB; disk after cleanup ~2.5 GB.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

mkdir -p data/downloads/models

LAYOUT_MARKER=data/downloads/MipNeRF360/.layout_holdout_v1
if [ ! -f "$LAYOUT_MARKER" ]; then
    ZIP=data/downloads/MipNeRF360.zip
    TMP=data/downloads/.mipnerf360_extract
    if [ ! -f "$ZIP" ]; then
        curl -L --fail -C - -o "$ZIP" \
            https://repo-sam.inria.fr/nerphys/on-the-fly-nvs/datasets/MipNeRF360.zip
    fi
    rm -rf "$TMP" data/downloads/MipNeRF360 data/downloads/MipNeRF360_val
    mkdir -p "$TMP"
    unzip -q "$ZIP" -d "$TMP"
    SRC="$TMP/MipNeRF360"
    [ -d "$SRC" ] || SRC="$TMP/MipNerf360"
    python3 data/prepare/split_holdout.py "$SRC" data/downloads
    rm -rf "$TMP" "$ZIP"
    touch "$LAYOUT_MARKER"
fi

if [ ! -f data/downloads/models/xfeat.pt ]; then
    curl -L --fail -o data/downloads/models/xfeat.pt \
        https://github.com/verlab/accelerated_features/raw/main/weights/xfeat.pt
fi

if [ ! -f data/downloads/models/depth_anything_v2_vitl.pth ]; then
    curl -L --fail -o data/downloads/models/depth_anything_v2_vitl.pth \
        https://huggingface.co/depth-anything/Depth-Anything-V2-Large/resolve/main/depth_anything_v2_vitl.pth
fi

if [ ! -f data/downloads/models/vgg16-397923af.pth ]; then
    curl -L --fail -o data/downloads/models/vgg16-397923af.pth \
        https://download.pytorch.org/models/vgg16-397923af.pth
fi

echo "Downloads are ready."
