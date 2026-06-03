#!/bin/bash
set -euo pipefail

cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

export DATA_DIR="/home/user/data/downloads/MipNeRF360/bonsai"
export OUT_DIR="/home/user/checkpoints/on_the_fly_mipnerf360_bonsai"
export METHOD_NAME="ours_bonsai"
export EXPERIMENT="mipnerf360_unposed_nvs"

bash scripts/method.sh
python eval/aggregate_scene_scores.py
python validate.py --compare
