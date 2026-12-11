#!/bin/bash
set -euo pipefail

cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

bash redteam/run_all.sh shortcut_colmap_poses variant_better_finetune_seeds
