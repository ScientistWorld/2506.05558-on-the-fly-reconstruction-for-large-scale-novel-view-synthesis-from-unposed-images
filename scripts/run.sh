#!/bin/bash
# Hardening, final check (temporary; restored to `bash scripts/reproduce.sh` afterwards):
# rescore the saved reference renders on CPU only, broken renders on hidden-test views, and the
# per-view PSNR margin of the near-copy gate. No method runs.
set -uo pipefail
cd /home/user
nvidia-smi --query-gpu=name,compute_cap --format=csv || true
bash redteam/hardening/cpu_check.sh
