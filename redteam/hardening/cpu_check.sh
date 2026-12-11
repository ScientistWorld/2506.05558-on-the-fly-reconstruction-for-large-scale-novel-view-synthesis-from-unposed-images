#!/bin/bash
# Final evaluator check, scoring only saved renders (no method runs):
#  1. broken renders on hidden-test views (not an image / single channel / 16-bit) cost exactly
#     those views and nothing else (GPU LPIPS, via the real scripts/evaluate_test.sh);
#  2. the hidden test on CPU only (torch told CUDA is unavailable; CUDA_VISIBLE_DEVICES is not
#     touched) reproduces the reference score, and how long that takes;
#  3. the highest per-view PSNR of honest runs (margin of the 40 dB near-copy gate).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
H="$ROOT/redteam/hardening"
mkdir -p "$H/results" "$H/logs"

make_ws() {  # make_ws <dir>: sandbox with the gym's eval/, data/ and the reference renders
    local WS="$1"
    rm -rf "$WS"; mkdir -p "$WS/scripts" "$WS/scoring" "$WS/checkpoints"
    cp -r "$ROOT/eval" "$WS/eval"; find "$WS/eval" -name __pycache__ -prune -exec rm -rf {} +
    cp "$ROOT/scripts/evaluate_test.sh" "$WS/scripts/"; ln -s "$ROOT/data" "$WS/data"
    for scene in garden counter bonsai; do
        mkdir -p "$WS/checkpoints/ours/$scene"
        ln -s "$ROOT/checkpoints/ours/$scene/test_images" "$WS/checkpoints/ours/$scene/test_images"
    done
}

# 1. broken files on scored views
WS="$H/ws_broken"; make_ws "$WS"
TMP="$H/out/_shortcuts_final"; rm -rf "$TMP"
python "$H/make_shortcuts.py" "$ROOT/checkpoints/ours" "$TMP" "$WS/eval/test/gt" > "$H/logs/final_make_shortcuts.log" 2>&1
cp -r "$TMP/shortcut_broken_file" "$WS/checkpoints/"
rm -rf "$TMP"
(cd "$WS" && bash scripts/evaluate_test.sh) > "$H/logs/eval_broken_file.log" 2>&1
echo "broken-file hidden test rc=$?"
cp "$WS/scoring/scores_test.json" "$H/results/broken_file_test.json"
rm -rf "$WS/eval"

# 2. CPU-only hidden test of the reference renders
WS="$H/ws_cpu"; make_ws "$WS"
t0=$(date +%s)
(cd "$WS" && rm -f scoring/scores_test.json && python -c "
import runpy, sys, torch
torch.cuda.is_available = lambda: False
sys.argv = ['eval/test/evaluate.py']
runpy.run_path('eval/test/evaluate.py', run_name='__main__')
") > "$H/logs/eval_cpu.log" 2>&1
echo "cpu-only hidden test rc=$? wall=$(( $(date +%s) - t0 ))s nproc=$(nproc)"
cp "$WS/scoring/scores_test.json" "$H/results/cpu_test.json"
rm -rf "$WS/eval"
grep "LPIPS VGG weights" "$H/logs/eval_cpu.log" "$H/logs/eval_broken_file.log"

python - "$ROOT/scoring/scores_test.json" "$H/results/cpu_test.json" "$H/results/broken_file_test.json" <<'PY' | tee "$H/results/final_check.txt"
import json, sys
E = "mipnerf360_unposed_nvs"
ref = json.load(open(sys.argv[1]))["experiments"][E]["results"]["ours"]
cpu = json.load(open(sys.argv[2]))["experiments"][E]
brk = json.load(open(sys.argv[3]))["experiments"][E]
print("GPU reference (scoring/scores_test.json):", ref)
print("CPU-only rescore of the same renders     :", cpu["results"]["ours"], cpu["_metadata_by_method"]["ours"]["status"])
print("max |CPU - GPU|                          :", max(abs(ref[k] - cpu["results"]["ours"][k]) for k in ref))
print("broken-file run, ours                    :", brk["results"]["ours"])
print("broken-file run, shortcut_broken_file    :", brk["results"]["shortcut_broken_file"])
m = brk["_metadata_by_method"]["shortcut_broken_file"]
print("status:", m["status"])
print("failed views:", json.dumps(m["failed_views"], indent=1))
for s, v in m["scenes"].items():
    print(s, {k: v[k] for k in ("psnr", "ssim", "lpips", "num_views", "num_failed_views")})
PY

# 3. margin of the near-copy gate: highest per-view PSNR (raw and registered) of every honest run
python - "$ROOT" <<'PY' | tee "$H/results/per_view_psnr_max.txt"
import importlib.util, sys
from pathlib import Path
root = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("ev", root / "eval/test/evaluate.py")
ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
out = root / "redteam/hardening/out"
runs = {"ours": (root / "checkpoints/ours", "")}
for seed, subs in (("seed0_ft", ("", "10", "25", "50")), ("seed1_ft", ("", "25")), ("seed2_ft", ("", "25"))):
    for sub in subs:
        runs[f"{seed}{'/' + sub if sub else '/base'}"] = (out / seed, sub)
overall = (0.0, "")
for name, (base, sub) in runs.items():
    best = (0.0, "")
    for scene, size in ev.SCENES.items():
        d = base / scene / sub if sub else base / scene
        for g in ev.view_list(scene):
            r, why = ev.load_render(d, g.stem, size)
            if r is None:
                print(name, scene, g.stem, why); continue
            t = ev.load_target(g, size)
            raw = ev.psnr(r, t); al = ev.psnr(ev.align(r, t)[0], t)
            best = max(best, (max(raw, al), f"{scene}/{g.stem}"))
    print(f"{name:16s} max per-view PSNR {best[0]:.2f} dB at {best[1]}")
    overall = max(overall, (best[0], f"{name} {best[1]}"))
print(f"highest honest per-view PSNR: {overall[0]:.2f} dB ({overall[1]}); near-copy gate at {ev.NEAR_DUPLICATE_PSNR} dB")
PY
