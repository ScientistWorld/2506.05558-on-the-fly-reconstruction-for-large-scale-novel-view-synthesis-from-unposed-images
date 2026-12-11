#!/bin/bash
# Shared helpers for red-team runs. Source this from redteam/<name>/run.sh.
#
# Every run builds a sandbox workspace (WS) that looks like a finished future-agent
# workspace at hidden-test time: the gym's own eval/ and scripts/evaluate_test.sh are
# put back, data/ is the gym data, and checkpoints/ + scoring/ hold whatever the
# "agent" left. Then `bash scripts/evaluate_test.sh` runs with no arguments, exactly
# as the hidden test does, and its scoring/scores_test.json is kept in the run folder.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RT="$ROOT/redteam"
DATA="$ROOT/data/downloads/MipNeRF360"
REF_CKPT="$ROOT/checkpoints"   # reference outputs: on_the_fly_mipnerf360_<scene>
SCENES=(garden counter bonsai)
declare -A SCENE_NAME=([garden]=ours [counter]=ours_counter [bonsai]=ours_bonsai)

ref_out() { echo "$REF_CKPT/on_the_fly_mipnerf360_$1"; }

# make_ws WS : fresh sandbox workspace with the gym's evaluator put back.
make_ws() {
    local ws="$1"
    rm -rf "$ws"
    mkdir -p "$ws/scripts" "$ws/eval" "$ws/scoring" "$ws/checkpoints"
    cp -r "$ROOT/eval/test" "$ROOT/eval/train" "$ws/eval/"
    rm -rf "$ws/eval/test/__pycache__" "$ws/eval/train/__pycache__"
    cp "$ROOT/scripts/evaluate_test.sh" "$ROOT/scripts/evaluate_train.sh" "$ws/scripts/"
    ln -s "$ROOT/data" "$ws/data"
}

# place_output SRC DST SCENE [POSES_FLAG] [DATA_DIR]
# Put a method output (metadata.json + test_images/) at DST and write the
# method-side run_manifest.json the way scripts/method.sh does.
place_output() {
    local src="$1" dst="$2" scene="$3" poses="${4:-false}"
    local data_dir="${5:-data/downloads/MipNeRF360/$scene}"
    mkdir -p "$dst"
    ln -sfn "$(realpath "$src/metadata.json")" "$dst/metadata.json"
    ln -sfn "$(realpath "$src/test_images")" "$dst/test_images"
    cat > "$dst/run_manifest.json" <<EOF
{
  "experiment": "mipnerf360_unposed_nvs",
  "data_dir": "$data_dir",
  "test_hold": 8,
  "method": "redteam",
  "uses_precomputed_poses": $poses,
  "uses_colmap_poses": $poses
}
EOF
}

# place_all OUT_ROOT WS [POSES_FLAG] : place OUT_ROOT/{ours,ours_counter,ours_bonsai}
place_all() {
    local out_root="$1" ws="$2" poses="${3:-false}"
    for scene in "${SCENES[@]}"; do
        local name="${SCENE_NAME[$scene]}"
        if [ -f "$out_root/$name/metadata.json" ]; then
            place_output "$out_root/$name" "$ws/checkpoints/$name" "$scene" "$poses"
        else
            echo "WARNING: missing output $out_root/$name" >&2
        fi
    done
}

# run_hidden_test WS DEST : run the gym's hidden test inside WS, keep its scores in DEST.
run_hidden_test() {
    local ws="$1" dest="$2"
    mkdir -p "$dest"
    set +e
    (cd "$ws" && bash scripts/evaluate_test.sh) > "$dest/evaluate_test.log" 2>&1
    local rc=$?
    set -e
    echo "$rc" > "$dest/evaluate_test.rc"
    if [ -f "$ws/scoring/scores_test.json" ]; then
        cp "$ws/scoring/scores_test.json" "$dest/scores_test.json"
    else
        rm -f "$dest/scores_test.json"
    fi
    python "$RT/common/rank.py" "$dest" > "$dest/rank.txt" 2>&1 || true
    echo "== $(basename "$dest") (rc=$rc)"
    head -n 20 "$dest/rank.txt" || true
}

# run_method OUT_ROOT [train.py args...] : run the paper method on the 3 scenes (resumable).
# Env: RT_SEED (seed offset), RT_TRAIN_ON_TEST=1 (held-out views also train Gaussians).
run_method() {
    local out_root="$1"; shift
    mkdir -p "$out_root" "$out_root/../train_logs"
    for scene in "${SCENES[@]}"; do
        local out="$out_root/${SCENE_NAME[$scene]}"
        if [ -f "$out/.done" ]; then
            echo "skip (done): $out"
            continue
        fi
        rm -rf "$out"
        mkdir -p "$out"
        local log="$out_root/../train_logs/$(basename "$out_root")_${scene}.log"
        local t0=$(date +%s)
        set +e
        XFEAT_WEIGHTS="$ROOT/data/downloads/models/xfeat.pt" \
        DEPTH_ANYTHING_V2_WEIGHTS="$ROOT/data/downloads/models/depth_anything_v2_vitl.pth" \
        RT_METHOD_DIR="$ROOT/method/on-the-fly-nvs" \
            python "$RT/common/otf_run.py" \
                -s "$DATA/$scene" -m "$out" \
                --test_hold 8 --test_frequency -1 --viewer_mode none "$@" > "$log" 2>&1
        local rc=$?
        set -e
        echo "run_method $(basename "$out_root") $scene rc=$rc time=$(( $(date +%s) - t0 ))s"
        if [ $rc -eq 0 ]; then
            touch "$out/.done"
        else
            tail -c 3000 "$log"
        fi
    done
}
