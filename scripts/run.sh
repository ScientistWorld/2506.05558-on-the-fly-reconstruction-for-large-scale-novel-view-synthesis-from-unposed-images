#!/bin/bash
# Reproduce the reference end to end: the paper's method on the three scenes, then the
# train-slice and hidden-test evaluations (scripts/reproduce.sh).
set -euo pipefail
cd /home/user

nvidia-smi --query-gpu=name,compute_cap --format=csv || true

bash scripts/reproduce.sh
