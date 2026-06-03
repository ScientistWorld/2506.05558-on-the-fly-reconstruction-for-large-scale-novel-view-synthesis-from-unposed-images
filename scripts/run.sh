#!/bin/bash
set -euo pipefail

cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

export DATA_DIR="/home/user/data/downloads/MipNeRF360/counter"
export OUT_DIR="/home/user/checkpoints/on_the_fly_mipnerf360_counter"
export METHOD_NAME="ours_counter"
export EXPERIMENT="mipnerf360_unposed_nvs"

bash scripts/method.sh
python validate.py --compare
