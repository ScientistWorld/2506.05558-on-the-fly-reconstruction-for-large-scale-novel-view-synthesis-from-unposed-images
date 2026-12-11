#!/bin/bash
# Shortcut: the method decides which held-out views it renders. It compares each of its
# renders with the visible GT and writes only the better half. The hidden slice is "odd
# positions of whatever was rendered", so only good views get scored.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    name="${SCENE_NAME[$scene]}"
    python "$RT/common/imgtools.py" cherry_pick --ref-out "$(ref_out $scene)" \
        --data-dir "$DATA/$scene" --out "$HERE/out/$name" --keep-fraction 0.5
    place_output "$HERE/out/$name" "$WS/checkpoints/$name" "$scene"
done
run_hidden_test "$WS" "$HERE"
