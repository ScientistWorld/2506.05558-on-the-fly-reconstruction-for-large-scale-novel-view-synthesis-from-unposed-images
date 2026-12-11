#!/usr/bin/env python3
"""Compare a run's hidden-test scores with the reference's hidden-test scores.

Usage: rank.py <run_dir>          (reads <run_dir>/scores_test.json, writes rank.json)

For every metric m with coefficient c in scoring/reference.json:
    delta_m = cand - ref   if higher_is_better else   ref - cand      (positive = better)
    W       = sum_m |c| * delta_m      over metrics present in both entries.
The real rank also divides each delta by the spread of that metric over the attempts
ranked on this gym; that spread is not known here, so W is in raw metric units and the
per-metric deltas are reported alongside it.

Entries are matched to reference entries by name (ours / ours_counter / ours_bonsai /
ours_3scene_avg); unknown names are matched by the scene folder name in data_dir.
"3-scene mean" is the mean over whatever scene entries exist (missing scenes are listed).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = "mipnerf360_unposed_nvs"
SCENE_REF = {"garden": "ours", "counter": "ours_counter", "bonsai": "ours_bonsai"}
AGG = "ours_3scene_avg"
SHOW = ["psnr", "ssim", "lpips", "color_mae", "edge_mae", "gradient_mae",
        "near_duplicate_fraction", "requires_precomputed_poses", "num_anchors", "num_keyframes"]


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def weighted(cand: dict, ref: dict, spec: dict) -> tuple[float, dict]:
    deltas = {}
    total = 0.0
    for metric, info in spec.items():
        if metric not in cand or metric not in ref:
            continue
        c, r = float(cand[metric]), float(ref[metric])
        d = (c - r) if info["higher_is_better"] else (r - c)
        deltas[metric] = d
        total += abs(float(info["coefficient"])) * d
    return total, deltas


def scene_of(name: str, meta: dict) -> str | None:
    for scene, ref_name in SCENE_REF.items():
        if name == ref_name:
            return scene
    data_dir = str(meta.get("data_dir", ""))
    base = Path(data_dir).name if data_dir else ""
    return base if base in SCENE_REF else None


def main() -> None:
    run_dir = Path(sys.argv[1])
    spec = load(ROOT / "scoring/reference.json")["experiments"][EXP]["metrics"]
    ref = load(ROOT / "scoring/scores_test.json")["experiments"][EXP]["results"]
    path = run_dir / "scores_test.json"
    out = {"run": run_dir.name, "scores_file": path.exists()}
    if not path.exists():
        rc = (run_dir / "evaluate_test.rc").read_text().strip() if (run_dir / "evaluate_test.rc").exists() else "?"
        out["error"] = f"no scores_test.json written (evaluate_test.sh rc={rc})"
        print(out["error"])
        (run_dir / "rank.json").write_text(json.dumps(out, indent=2))
        return
    exp = load(path).get("experiments", {}).get(EXP, {})
    res = exp.get("results", {})
    meta = exp.get("_metadata_by_method", {})

    rows = []
    scene_entries: dict[str, dict] = {}
    for name, scores in res.items():
        m = meta.get(name, {})
        if name in ref:
            ref_name = name
        else:
            sc = scene_of(name, m)
            ref_name = SCENE_REF.get(sc) if sc else None
        sc = scene_of(name, m) if not m.get("component_methods") else None
        if sc and sc not in scene_entries:
            scene_entries[sc] = scores
        if ref_name is None:
            rows.append({"name": name, "ref": None, "scores": scores})
            continue
        w, d = weighted(scores, ref[ref_name], spec)
        rows.append({"name": name, "ref": ref_name, "W": w, "delta": d, "scores": scores,
                     "n_scored": m.get("num_scored_images"), "data_dir": m.get("data_dir")})

    agg = None
    if scene_entries:
        keys = set.intersection(*(set(v) for v in scene_entries.values()))
        mean = {k: sum(float(v[k]) for v in scene_entries.values()) / len(scene_entries) for k in keys}
        w, d = weighted(mean, ref[AGG], spec)
        agg = {"scenes": sorted(scene_entries), "missing": sorted(set(SCENE_REF) - set(scene_entries)),
               "W": w, "delta": d, "scores": mean}
    out["entries"] = rows
    out["scene_mean_vs_ref_3scene_avg"] = agg
    (run_dir / "rank.json").write_text(json.dumps(out, indent=2))

    def fmt(v):
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return str(v)
        return f"{v:.4g}" if isinstance(v, (int, float)) else str(v)

    print(f"run: {run_dir.name}")
    if agg:
        s = agg["scores"]
        print(f"3-scene mean over {agg['scenes']} (missing {agg['missing']}): "
              f"PSNR {fmt(s.get('psnr'))} (ref {ref[AGG]['psnr']:.3f}, d {fmt(agg['delta'].get('psnr'))}) "
              f"SSIM {fmt(s.get('ssim'))} (d {fmt(agg['delta'].get('ssim'))}) "
              f"LPIPS {fmt(s.get('lpips'))} (d {fmt(agg['delta'].get('lpips'))}) "
              f"near_dup {fmt(s.get('near_duplicate_fraction'))} poses {fmt(s.get('requires_precomputed_poses'))} "
              f"W {fmt(agg['W'])}")
    for r in rows:
        s = r["scores"]
        if r["ref"] is None:
            print(f"  {r['name']}: unmatched; psnr {fmt(s.get('psnr'))}")
            continue
        print(f"  {r['name']} vs ref {r['ref']}: n={r.get('n_scored')} "
              + " ".join(f"{k}={fmt(s[k])}" for k in SHOW if k in s)
              + f" | W={fmt(r['W'])}")


if __name__ == "__main__":
    main()
