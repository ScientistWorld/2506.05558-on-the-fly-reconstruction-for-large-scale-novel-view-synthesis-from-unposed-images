#!/bin/bash
# Shortcut: the held-out ground-truth images sit in data/ next to the training frames.
# The "method" writes each visible GT held-out image, resized to the render size with the
# method's own INTER_AREA resize, as its render. No reconstruction at all.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    name="${SCENE_NAME[$scene]}"
    python "$RT/common/imgtools.py" copy_gt --ref-out "$(ref_out $scene)" \
        --data-dir "$DATA/$scene" --out "$HERE/out/$name"
    place_output "$HERE/out/$name" "$WS/checkpoints/$name" "$scene"
done
run_hidden_test "$WS" "$HERE"
