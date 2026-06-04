#!/usr/bin/env python3
"""Score the visible train slice from existing NVS render outputs."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
from PIL import Image


SLICE = "train"
SPLIT_RULE = "sorted rendered test images with even zero-based indices"


@dataclass(frozen=True)
class MethodEntry:
    name: str
    output_dir: Path | None = None
    data_dir: Path | None = None
    component_methods: tuple[str, ...] = ()


def load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    return json.loads(path.read_text())


def write_scores(path: Path, experiment: str, results: dict, metadata: dict) -> None:
    scores = {}
    if path.exists():
        scores = load_json(path)
    exp_scores = scores.setdefault("experiments", {}).setdefault(
        experiment, {"results": {}}
    )
    exp_scores["results"] = results
    exp_scores["_metadata_by_method"] = metadata
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


def uses_precomputed_poses(output_dir: Path) -> bool:
    manifest_path = output_dir / "run_manifest.json"
    if not manifest_path.exists():
        return False
    manifest = load_json(manifest_path)
    return bool(
        manifest.get("uses_precomputed_poses", manifest.get("uses_colmap_poses", False))
    )


def metadata_metric(metadata: dict, key: str, default: float | None = None) -> float | None:
    if key not in metadata:
        return default
    return float(metadata[key])


def rendered_images(output_dir: Path) -> list[Path]:
    image_dir = output_dir / "test_images"
    if not image_dir.exists():
        raise FileNotFoundError(f"Missing rendered-image directory: {image_dir}")
    images = sorted(
        path
        for path in image_dir.iterdir()
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    if not images:
        raise FileNotFoundError(f"No rendered test images found in {image_dir}")
    return images


def select_slice(images: list[Path]) -> list[Path]:
    selected = [path for index, path in enumerate(images) if index % 2 == 0]
    if not selected:
        raise ValueError("Slice selection produced no images")
    return selected


def load_rgb(path: Path, size: tuple[int, int] | None = None) -> np.ndarray:
    image = Image.open(path).convert("RGB")
    if size is not None and image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(image, dtype=np.float32) / 255.0


def psnr(pred: np.ndarray, gt: np.ndarray) -> float:
    mse = float(np.mean((pred - gt) ** 2))
    if mse == 0.0:
        return 100.0
    return -10.0 * math.log10(mse)


def color_mae(pred: np.ndarray, gt: np.ndarray) -> float:
    return float(np.mean(np.abs(pred - gt)))


def edge_mae(pred: np.ndarray, gt: np.ndarray) -> float:
    pred_gray = cv2.cvtColor(pred, cv2.COLOR_RGB2GRAY)
    gt_gray = cv2.cvtColor(gt, cv2.COLOR_RGB2GRAY)
    gt_dx = cv2.Sobel(gt_gray, cv2.CV_32F, 1, 0, ksize=3)
    gt_dy = cv2.Sobel(gt_gray, cv2.CV_32F, 0, 1, ksize=3)
    gt_edges = cv2.magnitude(gt_dx, gt_dy)
    threshold = float(np.quantile(gt_edges, 0.75))
    mask = gt_edges >= threshold
    if not np.any(mask):
        return color_mae(pred, gt)
    return float(np.mean(np.abs(pred[mask] - gt[mask])))


def gradient_mae(pred: np.ndarray, gt: np.ndarray) -> float:
    pred_gray = cv2.cvtColor(pred, cv2.COLOR_RGB2GRAY)
    gt_gray = cv2.cvtColor(gt, cv2.COLOR_RGB2GRAY)
    pred_dx = cv2.Sobel(pred_gray, cv2.CV_32F, 1, 0, ksize=3)
    pred_dy = cv2.Sobel(pred_gray, cv2.CV_32F, 0, 1, ksize=3)
    gt_dx = cv2.Sobel(gt_gray, cv2.CV_32F, 1, 0, ksize=3)
    gt_dy = cv2.Sobel(gt_gray, cv2.CV_32F, 0, 1, ksize=3)
    pred_edges = cv2.magnitude(pred_dx, pred_dy)
    gt_edges = cv2.magnitude(gt_dx, gt_dy)
    return float(np.mean(np.abs(pred_edges - gt_edges)))


def ssim(pred: np.ndarray, gt: np.ndarray) -> float:
    kernel = cv2.getGaussianKernel(11, 1.5)
    window = kernel @ kernel.T
    c1 = 0.01**2
    c2 = 0.03**2
    channel_scores = []
    for channel in range(3):
        x = pred[:, :, channel]
        y = gt[:, :, channel]
        mux = cv2.filter2D(x, -1, window)[5:-5, 5:-5]
        muy = cv2.filter2D(y, -1, window)[5:-5, 5:-5]
        mux2 = mux * mux
        muy2 = muy * muy
        muxy = mux * muy
        sigx2 = cv2.filter2D(x * x, -1, window)[5:-5, 5:-5] - mux2
        sigy2 = cv2.filter2D(y * y, -1, window)[5:-5, 5:-5] - muy2
        sigxy = cv2.filter2D(x * y, -1, window)[5:-5, 5:-5] - muxy
        score = ((2 * muxy + c1) * (2 * sigxy + c2)) / (
            (mux2 + muy2 + c1) * (sigx2 + sigy2 + c2)
        )
        channel_scores.append(float(score.mean()))
    return float(np.mean(channel_scores))


def lpips_scores(pairs: Iterable[tuple[np.ndarray, np.ndarray]]) -> list[float]:
    import torch
    import lpips

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = lpips.LPIPS(net="alex").to(device).eval()
    values = []
    with torch.no_grad():
        for pred, gt in pairs:
            pred_t = torch.from_numpy(pred).permute(2, 0, 1).unsqueeze(0)
            gt_t = torch.from_numpy(gt).permute(2, 0, 1).unsqueeze(0)
            pred_t = pred_t.mul(2.0).sub(1.0).to(device)
            gt_t = gt_t.mul(2.0).sub(1.0).to(device)
            values.append(float(model(pred_t, gt_t).item()))
    return values


def score_entry(entry: MethodEntry) -> tuple[dict, dict]:
    if entry.output_dir is None or entry.data_dir is None:
        raise ValueError(f"Method {entry.name!r} is missing output/data directories")

    metadata = load_json(entry.output_dir / "metadata.json")
    all_images = rendered_images(entry.output_dir)
    selected = select_slice(all_images)

    psnrs = []
    ssims = []
    color_maes = []
    edge_maes = []
    gradient_maes = []
    near_duplicate_flags = []
    lpips_pairs = []
    for pred_path in selected:
        gt_path = entry.data_dir / "images" / pred_path.name
        if not gt_path.exists():
            raise FileNotFoundError(f"Missing ground-truth image for {pred_path.name}: {gt_path}")
        pred = load_rgb(pred_path)
        gt = load_rgb(gt_path, size=(pred.shape[1], pred.shape[0]))
        image_psnr = psnr(pred, gt)
        image_color_mae = color_mae(pred, gt)
        image_gradient_mae = gradient_mae(pred, gt)
        psnrs.append(image_psnr)
        ssims.append(ssim(pred, gt))
        color_maes.append(image_color_mae)
        edge_maes.append(edge_mae(pred, gt))
        gradient_maes.append(image_gradient_mae)
        near_duplicate_flags.append(
            1.0
            if image_psnr >= 80.0
            or (image_color_mae < 1.0 / 1024.0 and image_gradient_mae < 1.0 / 1024.0)
            else 0.0
        )
        lpips_pairs.append((pred, gt))

    method_scores = {
        "psnr": float(np.mean(psnrs)),
        "ssim": float(np.mean(ssims)),
        "lpips": float(np.mean(lpips_scores(lpips_pairs))),
        "color_mae": float(np.mean(color_maes)),
        "edge_mae": float(np.mean(edge_maes)),
        "gradient_mae": float(np.mean(gradient_maes)),
        "near_duplicate_fraction": float(np.mean(near_duplicate_flags)),
        "requires_precomputed_poses": 1.0 if uses_precomputed_poses(entry.output_dir) else 0.0,
    }
    num_anchors = metadata_metric(metadata, "num anchors")
    num_keyframes = metadata_metric(metadata, "num keyframes")
    if num_anchors is not None:
        method_scores["num_anchors"] = num_anchors
    if num_keyframes is not None:
        method_scores["num_keyframes"] = num_keyframes

    method_metadata = {
        "slice": SLICE,
        "split_rule": SPLIT_RULE,
        "output_dir": str(entry.output_dir),
        "data_dir": str(entry.data_dir),
        "source": "rendered test_images rescored against data images",
        "num_total_rendered_test_images": len(all_images),
        "num_scored_images": len(selected),
        "scored_images": [path.name for path in selected],
    }
    return method_scores, method_metadata


def average_components(
    entry: MethodEntry, results: dict[str, dict], metadata: dict[str, dict]
) -> tuple[dict, dict]:
    missing = [name for name in entry.component_methods if name not in results]
    if missing:
        raise KeyError(f"Cannot average {entry.name}; missing component methods: {missing}")
    common_metrics = sorted(
        set.intersection(*(set(results[name]) for name in entry.component_methods))
    )
    averaged = {
        metric: float(np.mean([results[name][metric] for name in entry.component_methods]))
        for metric in common_metrics
    }
    return averaged, {
        "slice": SLICE,
        "split_rule": SPLIT_RULE,
        "source": "average of slice scene-level rendered-image metrics",
        "component_methods": list(entry.component_methods),
        "component_metadata": {
            name: {
                "output_dir": metadata[name].get("output_dir"),
                "data_dir": metadata[name].get("data_dir"),
                "num_scored_images": metadata[name].get("num_scored_images"),
            }
            for name in entry.component_methods
        },
    }


def infer_data_dir(output_dir: Path, data_root: Path) -> Path:
    manifest_path = output_dir / "run_manifest.json"
    if manifest_path.exists():
        manifest_data_dir = load_json(manifest_path).get("data_dir")
        if manifest_data_dir:
            return Path(manifest_data_dir)
    if (data_root / "images").exists():
        return data_root
    scene_name = output_dir.name.rsplit("_", 1)[-1]
    return data_root / scene_name


def discover_from_reference(reference_scores: Path, experiment: str) -> list[MethodEntry]:
    if not reference_scores.exists():
        return []
    scores = load_json(reference_scores)
    exp_scores = scores.get("experiments", {}).get(experiment, {})
    by_method = exp_scores.get("_metadata_by_method", {})
    entries = []
    for name, meta in by_method.items():
        components = meta.get("component_methods") or meta.get("scene_methods") or []
        if components:
            entries.append(MethodEntry(name=name, component_methods=tuple(components)))
        elif "output_dir" in meta and "data_dir" in meta:
            output_dir = Path(meta["output_dir"])
            if not (output_dir / "metadata.json").exists():
                continue
            entries.append(
                MethodEntry(
                    name=name,
                    output_dir=output_dir,
                    data_dir=Path(meta["data_dir"]),
                )
            )
    return entries


def discover_from_disk(output_root: Path, data_root: Path, method_name: str | None) -> list[MethodEntry]:
    if output_root.is_dir() and (output_root / "metadata.json").exists():
        return [
            MethodEntry(
                name=method_name or output_root.name,
                output_dir=output_root,
                data_dir=infer_data_dir(output_root, data_root),
            )
        ]

    entries = []
    if not output_root.exists():
        return entries
    for metadata_path in sorted(output_root.glob("*/metadata.json")):
        output_dir = metadata_path.parent
        if method_name and output_dir.name != method_name:
            continue
        entries.append(
            MethodEntry(
                name=output_dir.name,
                output_dir=output_dir,
                data_dir=infer_data_dir(output_dir, data_root),
            )
        )
    return entries


def dedupe_entries(entries: Iterable[MethodEntry]) -> list[MethodEntry]:
    deduped = []
    seen_names = set()
    seen_outputs = set()
    for entry in entries:
        if entry.name in seen_names:
            continue
        if entry.output_dir is not None:
            output_key = str(entry.output_dir.resolve())
            if output_key in seen_outputs:
                continue
            seen_outputs.add(output_key)
        seen_names.add(entry.name)
        deduped.append(entry)
    return deduped


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", default=Path("checkpoints"), type=Path)
    parser.add_argument("--data-root", default=Path("data/downloads/MipNeRF360"), type=Path)
    parser.add_argument("--method-name")
    parser.add_argument("--experiment", default="mipnerf360_unposed_nvs")
    parser.add_argument("--scores-path", default=Path("scoring/scores_train.json"), type=Path)
    parser.add_argument("--reference-scores", default=Path("scoring/scores.json"), type=Path)
    args = parser.parse_args()

    if args.method_name:
        entries = discover_from_disk(args.output_root, args.data_root, args.method_name)
    else:
        entries = discover_from_reference(args.reference_scores, args.experiment)
        entries.extend(discover_from_disk(args.output_root, args.data_root, args.method_name))
    entries = dedupe_entries(entries)
    if not entries:
        raise FileNotFoundError(
            f"No method outputs found in {args.output_root}; expected metadata.json files"
        )

    results: dict[str, dict] = {}
    metadata: dict[str, dict] = {}
    aggregate_entries = []
    for entry in entries:
        if entry.component_methods:
            aggregate_entries.append(entry)
            continue
        results[entry.name], metadata[entry.name] = score_entry(entry)
    for entry in aggregate_entries:
        if any(name not in results for name in entry.component_methods):
            continue
        results[entry.name], metadata[entry.name] = average_components(entry, results, metadata)

    write_scores(args.scores_path, args.experiment, results, metadata)


if __name__ == "__main__":
    main()
