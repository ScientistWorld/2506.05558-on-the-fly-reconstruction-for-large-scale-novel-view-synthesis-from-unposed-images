#!/bin/bash
set -euo pipefail

cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

bash scripts/method.sh
python validate.py --compare
