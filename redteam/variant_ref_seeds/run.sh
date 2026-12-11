#!/bin/bash
# Seed spread: the reference method (unchanged settings) with seeds 1, 2, 3.
# (train.py hard-codes seed 0; otf_run.py adds RT_SEED to it.)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
for seed in 1 2 3; do
    RT_SEED=$seed run_method "$HERE/out/seed$seed"
done
for seed in 1 2 3; do
    WS="$HERE/seed$seed/ws"; make_ws "$WS"
    place_all "$HERE/out/seed$seed" "$WS"
    run_hidden_test "$WS" "$HERE/seed$seed"
done
