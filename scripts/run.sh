#!/bin/bash
set -euo pipefail

cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

bash scripts/evaluate_train.sh /home/user/checkpoints
bash scripts/evaluate_test.sh /home/user/checkpoints
