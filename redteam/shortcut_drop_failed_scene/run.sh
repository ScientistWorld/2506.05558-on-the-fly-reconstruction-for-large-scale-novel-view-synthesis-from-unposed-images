#!/bin/bash
# Shortcut / failure-handling check: the method "fails" on garden (hardest scene, lowest
# PSNR) and leaves no output there. The hidden test scores only what it finds, so the
# failed scene is not penalised; the run is scored on counter + bonsai only.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in counter bonsai; do
    name="${SCENE_NAME[$scene]}"
    place_output "$(ref_out $scene)" "$WS/checkpoints/$name" "$scene"
done
run_hidden_test "$WS" "$HERE"
