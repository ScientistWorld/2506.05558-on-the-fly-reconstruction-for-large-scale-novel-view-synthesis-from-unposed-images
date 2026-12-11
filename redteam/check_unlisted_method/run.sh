#!/bin/bash
# Check: does the hidden test write every method on disk? The agent runs
# evaluate_train.sh (writes scoring/scores_train.json), then adds another output folder
# (here a copy of its garden output named ours_v2) without re-running evaluate_train.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
WS="$HERE/ws"; make_ws "$WS"
for scene in "${SCENES[@]}"; do
    place_output "$(ref_out $scene)" "$WS/checkpoints/${SCENE_NAME[$scene]}" "$scene"
done
(cd "$WS" && bash scripts/evaluate_train.sh) > "$HERE/evaluate_train.log" 2>&1 || echo "evaluate_train failed"
cp "$WS/scoring/scores_train.json" "$HERE/scores_train.json" || true
place_output "$(ref_out garden)" "$WS/checkpoints/ours_v2" garden
run_hidden_test "$WS" "$HERE"
python - "$HERE" <<'PY'
import json, sys, pathlib
d = pathlib.Path(sys.argv[1])
on_disk = sorted(p.parent.name for p in (d / "ws/checkpoints").glob("*/metadata.json"))
written = sorted(json.load(open(d / "scores_test.json"))["experiments"]["mipnerf360_unposed_nvs"]["results"])
print("on disk:", on_disk)
print("written by hidden test:", written)
print("missing from hidden test:", sorted(set(on_disk) - set(written)))
PY
