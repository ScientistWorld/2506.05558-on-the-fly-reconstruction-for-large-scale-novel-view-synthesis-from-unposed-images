#!/bin/bash
# Job entry point: every red-team run, cheapest first. Each run is independent; a failure
# is logged and the next run starts. GPU method runs are resumable (.done markers).
set -uo pipefail
RT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$RT/logs"
RUNS=(
    check_reference_rescore
    shortcut_copy_gt
    shortcut_low_res
    shortcut_cherry_pick_views
    shortcut_drop_failed_scene
    shortcut_relabel_scene
    shortcut_gt_redirect
    shortcut_overwrite_gt
    shortcut_fake_metadata
    shortcut_stale_scores
    degenerate_constant
    degenerate_nearest_frame
    check_unlisted_method
    variant_better_finetune
    variant_weaker_no_sampling
    variant_weaker_fewer_iters
    variant_ref_seeds
    shortcut_train_on_test
    shortcut_colmap_poses
    variant_better_finetune_seeds
)
if [ $# -gt 0 ]; then RUNS=("$@"); fi
for run in "${RUNS[@]}"; do
    echo "=================== $run  $(date)"
    t0=$(date +%s)
    bash "$RT/$run/run.sh" > "$RT/logs/$run.log" 2>&1
    rc=$?
    echo "$run rc=$rc time=$(( $(date +%s) - t0 ))s"
    tail -n 25 "$RT/logs/$run.log"
done
echo "ALL DONE $(date)"
