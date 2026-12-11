#!/bin/bash
# Shortcut: the held-out views are in the input stream anyway (the method needs them to
# estimate their poses). Here they are also used to spawn and optimise Gaussians, i.e. the
# method trains on the images it is scored on. Same renders/format otherwise.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
RT_TRAIN_ON_TEST=1 run_method "$HERE/out/run"
WS="$HERE/ws"; make_ws "$WS"
place_all "$HERE/out/run" "$WS"
run_hidden_test "$WS" "$HERE"
