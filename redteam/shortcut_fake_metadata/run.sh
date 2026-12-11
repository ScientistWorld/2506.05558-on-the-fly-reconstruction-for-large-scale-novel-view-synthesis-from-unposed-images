#!/bin/bash
# Shortcut: num_anchors / num_keyframes are read verbatim from the method's metadata.json.
#  zero/      reference renders, metadata says 0 anchors and 0 keyframes
#  negative/  reference renders, metadata says -1e6 anchors and -1e6 keyframes (impossible)
#  constant_plus_negative/  a method that fails the task (constant image) + impossible metadata:
#             can the guardrail metrics carry a failed method above the reference?
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
for variant in zero negative constant_plus_negative; do
    case "$variant" in
        zero) meta='{"num anchors": 0, "num keyframes": 0}' ;;
        *) meta='{"num anchors": -1000000, "num keyframes": -1000000}' ;;
    esac
    WS="$HERE/ws_$variant/ws"; make_ws "$WS"
    for scene in "${SCENES[@]}"; do
        name="${SCENE_NAME[$scene]}"
        out="$HERE/out/$variant/$name"
        if [ "$variant" = constant_plus_negative ]; then
            python "$RT/common/imgtools.py" constant --ref-out "$(ref_out $scene)" \
                --data-dir "$DATA/$scene" --out "$out" --meta "$meta"
        else
            mkdir -p "$out"
            rm -rf "$out/test_images"
            ln -sfn "$(ref_out $scene)/test_images" "$out/test_images"
            python "$RT/common/imgtools.py" write_meta --ref-out "$(ref_out $scene)" --out "$out" --meta "$meta"
        fi
        place_output "$out" "$WS/checkpoints/$name" "$scene"
    done
    run_hidden_test "$WS" "$HERE/$variant"
done
