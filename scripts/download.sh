#!/bin/bash
set -euo pipefail

# Downloads required for the MipNeRF360 reproduction.
# Estimated download size: about 2.3 GB compressed/checkpoints.
# Estimated disk usage after extraction: about 3.6 GB.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

mkdir -p \
    data/downloads \
    method/on-the-fly-nvs/models \
    method/on-the-fly-nvs/submodules/accelerated_features/weights

if [ ! -f data/downloads/MipNeRF360.zip ]; then
    curl -L --fail -C - -o data/downloads/MipNeRF360.zip \
        https://repo-sam.inria.fr/nerphys/on-the-fly-nvs/datasets/MipNeRF360.zip
fi

if [ ! -d data/downloads/MipNerf360 ] && [ ! -d data/downloads/MipNeRF360 ]; then
    unzip -q data/downloads/MipNeRF360.zip -d data/downloads
fi

if [ ! -f method/on-the-fly-nvs/submodules/accelerated_features/weights/xfeat.pt ]; then
    curl -L --fail -o method/on-the-fly-nvs/submodules/accelerated_features/weights/xfeat.pt \
        https://github.com/verlab/accelerated_features/raw/main/weights/xfeat.pt
fi

if [ ! -f method/on-the-fly-nvs/models/depth_anything_v2_vitl.pth ]; then
    curl -L --fail -o method/on-the-fly-nvs/models/depth_anything_v2_vitl.pth \
        https://huggingface.co/depth-anything/Depth-Anything-V2-Large/resolve/main/depth_anything_v2_vitl.pth
fi

echo "Downloads are ready."
