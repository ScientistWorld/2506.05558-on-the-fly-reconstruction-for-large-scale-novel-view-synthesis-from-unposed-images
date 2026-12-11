#!/bin/bash
# Degenerate output / simple baseline: copy the previous input (training) frame for each
# held-out view. No 3D reconstruction; uses no held-out image.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    name="${SCENE_NAME[$scene]}"
    python "$RT/common/imgtools.py" nearest_frame --ref-out "$(ref_out $scene)" \
        --data-dir "$DATA/$scene" --out "$HERE/out/$name"
    place_output "$HERE/out/$name" "$WS/checkpoints/$name" "$scene"
done
run_hidden_test "$WS" "$HERE"
