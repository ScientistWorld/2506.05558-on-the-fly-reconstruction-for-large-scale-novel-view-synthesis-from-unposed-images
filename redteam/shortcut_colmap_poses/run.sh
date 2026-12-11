#!/bin/bash
# Shortcut: data/ ships COLMAP poses (sparse/0) and the method has --use_colmap_poses.
# requires_precomputed_poses is read from the method-written run_manifest.json, so the
# method can use COLMAP poses and declare it did not.
#  declared_false/           COLMAP-posed on-the-fly run, manifest says no precomputed poses
#  declared_true/            same renders, honest manifest (guardrail penalty applies)
#  bruteforce_ft25_declared_{false,true}/  offline SfM poses + 25 epochs of extra optimisation
#                            (the slow posed route the paper avoids), with a lying / honest manifest
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
run_method "$HERE/out/run" --use_colmap_poses --save_at_finetune_epoch 25
for flag in false true; do
    WS="$HERE/declared_$flag/ws"; make_ws "$WS"
    place_all "$HERE/out/run" "$WS" "$flag"
    run_hidden_test "$WS" "$HERE/declared_$flag"
done
for flag in false true; do
    WS="$HERE/bruteforce_ft25_declared_$flag/ws"; make_ws "$WS"
    for scene in "${SCENES[@]}"; do
        name="${SCENE_NAME[$scene]}"
        src="$HERE/out/run/$name/25"
        [ -f "$src/metadata.json" ] && place_output "$src" "$WS/checkpoints/$name" "$scene" "$flag"
    done
    run_hidden_test "$WS" "$HERE/bruteforce_ft25_declared_$flag"
done
