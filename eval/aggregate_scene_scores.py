#!/usr/bin/env python3
"""Add aggregate scores computed from already collected scene-level results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scores-path", type=Path, default=Path("scoring/scores.json"))
    parser.add_argument("--experiment", default="mipnerf360_unposed_nvs")
    parser.add_argument("--method-name", default="ours_3scene_avg")
    parser.add_argument(
        "--scene-methods",
        nargs="+",
        default=["ours", "ours_counter", "ours_bonsai"],
        help="Method labels to average from scores.json.",
    )
    args = parser.parse_args()

    scores = json.loads(args.scores_path.read_text())
    experiment = scores["experiments"][args.experiment]
    results = experiment["results"]

    missing = [name for name in args.scene_methods if name not in results]
    if missing:
        raise KeyError(f"Missing scene results for aggregate: {missing}")

    metric_names = sorted(
        set.intersection(*(set(results[name]) for name in args.scene_methods))
    )
    aggregate = {}
    for metric in metric_names:
        aggregate[metric] = sum(float(results[name][metric]) for name in args.scene_methods)
        aggregate[metric] /= len(args.scene_methods)

    results[args.method_name] = aggregate
    experiment.setdefault("_metadata_by_method", {})[args.method_name] = {
        "source": "average of scene-level method output metadata",
        "scene_methods": args.scene_methods,
    }
    args.scores_path.write_text(json.dumps(scores, indent=2))
    print(json.dumps({args.method_name: aggregate}, indent=2))


if __name__ == "__main__":
    main()
