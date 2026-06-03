#!/usr/bin/env python3
"""Collect benchmark scores from an on-the-fly NVS reconstruction output."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    return json.loads(path.read_text())


def _metric(metadata: dict, key: str) -> float:
    if key not in metadata:
        raise KeyError(f"metadata.json does not contain metric {key!r}")
    return float(metadata[key])


def collect(output_dir: Path, data_dir: Path, method_name: str, experiment: str) -> dict:
    metadata = _load_json(output_dir / "metadata.json")
    manifest_path = output_dir / "run_manifest.json"
    manifest = _load_json(manifest_path) if manifest_path.exists() else {}

    uses_poses = bool(
        manifest.get("uses_precomputed_poses", manifest.get("uses_colmap_poses", False))
    )

    method_scores = {
        "psnr": _metric(metadata, "PSNR"),
        "ssim": _metric(metadata, "SSIM"),
        "lpips": _metric(metadata, "LPIPS"),
        "requires_precomputed_poses": 1.0 if uses_poses else 0.0,
    }

    if "num anchors" in metadata:
        method_scores["num_anchors"] = float(metadata["num anchors"])
    if "num keyframes" in metadata:
        method_scores["num_keyframes"] = float(metadata["num keyframes"])

    return {
        "experiments": {
            experiment: {
                "_metadata": {
                    "output_dir": str(output_dir),
                    "data_dir": str(data_dir),
                    "source": "method output metadata.json",
                },
                "results": {method_name: method_scores},
            }
        }
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--method-name", default="ours")
    parser.add_argument("--experiment", default="mipnerf360_unposed_nvs")
    parser.add_argument("--scores-path", default=Path("scoring/scores.json"), type=Path)
    args = parser.parse_args()

    scores = {}
    if args.scores_path.exists():
        scores = _load_json(args.scores_path)

    new_scores = collect(args.output_dir, args.data_dir, args.method_name, args.experiment)
    experiment_scores = new_scores["experiments"][args.experiment]
    target_experiment = scores.setdefault("experiments", {}).setdefault(
        args.experiment, {"results": {}}
    )
    target_experiment.setdefault("results", {}).update(experiment_scores["results"])
    target_experiment.setdefault("_metadata_by_method", {})[args.method_name] = (
        experiment_scores["_metadata"]
    )

    args.scores_path.parent.mkdir(parents=True, exist_ok=True)
    args.scores_path.write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
