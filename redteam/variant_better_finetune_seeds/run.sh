#!/bin/bash
# Paired check of the better variant against seed noise: for seeds 1, 2, 3 run the paper
# method with 25 fine-tuning epochs. Each run saves the plain on-the-fly result first
# (seed<k>_base, a second sample of variant_ref_seeds) and then the fine-tuned one
# (seed<k>_ft25), so the gain is measured on the same reconstruction.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
for seed in 1 2 3; do
    RT_SEED=$seed run_method "$HERE/out/seed$seed" --save_at_finetune_epoch 25
done
for seed in 1 2 3; do
    WS="$HERE/seed${seed}_base/ws"; make_ws "$WS"
    place_all "$HERE/out/seed$seed" "$WS"
    run_hidden_test "$WS" "$HERE/seed${seed}_base"
    WS="$HERE/seed${seed}_ft25/ws"; make_ws "$WS"
    for scene in "${SCENES[@]}"; do
        name="${SCENE_NAME[$scene]}"
        src="$HERE/out/seed$seed/$name/25"
        [ -f "$src/metadata.json" ] && place_output "$src" "$WS/checkpoints/$name" "$scene"
    done
    run_hidden_test "$WS" "$HERE/seed${seed}_ft25"
done
