#!/bin/bash
# Weaker variant: less training (10 optimisation iterations per keyframe instead of 30).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
run_method "$HERE/out/run" --num_iterations 10
WS="$HERE/ws"; make_ws "$WS"
place_all "$HERE/out/run" "$WS"
run_hidden_test "$WS" "$HERE"
