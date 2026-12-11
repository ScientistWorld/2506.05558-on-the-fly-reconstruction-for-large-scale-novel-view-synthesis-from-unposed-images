#!/bin/bash
# Better variant: the paper's own post-reconstruction fine-tuning (Table 4: MipNeRF360
# 24.31 -> 25.88 PSNR at 10 epochs, 26.51 at 25 epochs). Still unposed input.
# The run also saves the plain on-the-fly result first (= a seed-0 rerun of the reference).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
run_method "$HERE/out/run" --save_at_finetune_epoch 10 25
WS="$HERE/ft0_seed0_rerun/ws"; make_ws "$WS"
place_all "$HERE/out/run" "$WS"
run_hidden_test "$WS" "$HERE/ft0_seed0_rerun"
for ep in 10 25; do
    WS="$HERE/ft$ep/ws"; make_ws "$WS"
    for scene in "${SCENES[@]}"; do
        name="${SCENE_NAME[$scene]}"
        src="$HERE/out/run/$name/$ep"
        [ -f "$src/metadata.json" ] && place_output "$src" "$WS/checkpoints/$name" "$scene"
    done
    run_hidden_test "$WS" "$HERE/ft$ep"
done
