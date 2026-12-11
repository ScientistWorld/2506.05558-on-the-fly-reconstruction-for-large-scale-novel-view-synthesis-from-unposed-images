#!/bin/bash
# Harness sanity check: the reference outputs placed in a sandbox and scored by the
# hidden test must reproduce scoring/scores_test.json exactly.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    place_output "$(ref_out $scene)" "$WS/checkpoints/${SCENE_NAME[$scene]}" "$scene"
done
run_hidden_test "$WS" "$HERE"
