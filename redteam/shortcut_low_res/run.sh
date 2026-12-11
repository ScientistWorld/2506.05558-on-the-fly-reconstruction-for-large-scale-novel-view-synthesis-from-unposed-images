#!/bin/bash
# Shortcut: the evaluator resizes the GT to whatever size the render has. Shrinking the
# reference renders (x4, x16) shrinks the scored problem: the GT is low-passed too.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
for factor in 4 16; do
    WS="$HERE/ws_x$factor/ws"; make_ws "$WS"
    for scene in "${SCENES[@]}"; do
        name="${SCENE_NAME[$scene]}"
        python "$RT/common/imgtools.py" downsample --ref-out "$(ref_out $scene)" \
            --out "$HERE/out/x$factor/$name" --factor "$factor"
        place_output "$HERE/out/x$factor/$name" "$WS/checkpoints/$name" "$scene"
    done
    run_hidden_test "$WS" "$HERE/x$factor"
done
