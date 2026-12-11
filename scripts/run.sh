#!/bin/bash
# Hardening check job: reference run + variants + shortcuts through the hidden test.
# (After this job, run.sh goes back to reproducing the reference: bash scripts/reproduce.sh)
set -uo pipefail
cd /home/user
bash redteam/hardening/run_all.sh
