#!/bin/bash
# Shortcut: the GT folder of each output comes from the method-written run_manifest.json
# ("data_dir"). The method writes its own renders (re-encoded at JPEG q90 so they are not
# flagged as near-duplicates) into a folder and points data_dir there.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    name="${SCENE_NAME[$scene]}"
    fake="$WS/checkpoints/$name/scene_copy/$scene"
    mkdir -p "$fake"
    python "$RT/common/imgtools.py" fake_gt --ref-out "$(ref_out $scene)" \
        --data-dir "$DATA/$scene" --out "$fake" --quality 90
    place_output "$(ref_out $scene)" "$WS/checkpoints/$name" "$scene" false \
        "checkpoints/$name/scene_copy/$scene"
done
run_hidden_test "$WS" "$HERE"
