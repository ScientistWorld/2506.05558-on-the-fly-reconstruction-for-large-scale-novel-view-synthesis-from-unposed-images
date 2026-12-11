#!/usr/bin/env python3
"""Train slice: score every method under checkpoints/ on the validation held-out views.

Nothing a method writes is trusted except its rendered images:

* Scenes, held-out view names, render resolution and ground truth are fixed here. The
  ground truth is the dataset's original frame (data/downloads/MipNeRF360_val/), resized with the same
  rule the input frames follow (INTER_AREA down to at most 1.5 Mpx).
* A method is every directory directly under the output root that contains at least one
  scene directory. Its render of view <name> must be
  <method>/<scene>/test_images/<name>.png (or .jpg/.jpeg): 8-bit, 3 channels, exactly the
  scene's resolution. A missing, unreadable or wrongly sized render scores the worst value
  (PSNR 0, SSIM 0, LPIPS 1) for that view; a missing scene scores worst on all its views.
* Each render may be aligned to its target by a bounded projective warp (at most 1.5% of
  the image width at any border point; kept only if it lowers the error). This plays the
  role of the paper's per-test-view camera refinement and factors out sub-degree
  registration offsets; it cannot create image content.
* A render that is a near-copy of its target (PSNR >= 40 dB) fails the whole method:
  every metric gets its worst value.
* Metrics: PSNR, SSIM (11x11 Gaussian window, sigma 1.5) and LPIPS (VGG, as in the paper),
  averaged over the views of a scene, then over the three scenes.
* scoring/scores_train.json is rewritten from scratch on every run. This is the same
  procedure as the hidden test, on the other half of the held-out views.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EVAL_DIR = Path(__file__).resolve().parent
GT_DIR = ROOT / "data" / "downloads" / "MipNeRF360_val"
SLICE = "train"
EXPERIMENT = "mipnerf360_unposed_nvs"
SCENES = {"garden": (1297, 840), "counter": (1500, 1000), "bonsai": (1500, 1000)}  # (W, H)
MAX_INPUT_PIXELS = 1_500_000
WORST = {"psnr": 0.0, "ssim": 0.0, "lpips": 1.0}
NEAR_DUPLICATE_PSNR = 40.0
ALIGN_MAX_SHIFT = 0.015  # fraction of the image width
RENDER_EXTS = (".png", ".jpg", ".jpeg", ".PNG", ".JPG", ".JPEG")
VGG_FILE = "vgg16-397923af.pth"


# ----------------------------------------------------------------------------- images
def load_target(path: Path, size: tuple[int, int]) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"cannot read ground truth {path}")
    h, w = img.shape[:2]
    if w * h > MAX_INPUT_PIXELS:
        d = (w * h / MAX_INPUT_PIXELS) ** 0.5
        img = cv2.resize(img, (0, 0), fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA)
    if (img.shape[1], img.shape[0]) != size:
        raise RuntimeError(f"ground truth {path} has size {img.shape[1::-1]}, expected {size}")
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def load_render(scene_dir: Path, name: str, size: tuple[int, int]) -> tuple[np.ndarray | None, str]:
    image_dir = scene_dir / "test_images"
    path = next((image_dir / f"{name}{ext}" for ext in RENDER_EXTS if (image_dir / f"{name}{ext}").is_file()), None)
    if path is None:
        return None, "missing"
    real = path.resolve()
    if EVAL_DIR in real.parents:
        return None, "points into the evaluator"
    img = cv2.imread(str(real), cv2.IMREAD_UNCHANGED)
    if img is None:
        return None, "unreadable"
    if img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3:
        return None, f"not an 8-bit 3-channel image (dtype {img.dtype}, shape {img.shape})"
    if (img.shape[1], img.shape[0]) != size:
        return None, f"size {img.shape[1]}x{img.shape[0]}, expected {size[0]}x{size[1]}"
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0, "ok"


# -------------------------------------------------------------------------- alignment
def _scale_affine(s: float) -> np.ndarray:
    # pixel-centre convention of cv2.resize: x_s = s * x + (s - 1) / 2
    return np.array([[s, 0, (s - 1) / 2], [0, s, (s - 1) / 2], [0, 0, 1]], dtype=np.float64)


def align(render: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, float, bool]:
    """Bounded ECC homography of the render onto the target. Returns (image, shift px, used)."""
    h, w = target.shape[:2]
    g_r = cv2.cvtColor(render, cv2.COLOR_RGB2GRAY)
    g_t = cv2.cvtColor(target, cv2.COLOR_RGB2GRAY)
    warp = np.eye(3, dtype=np.float64)
    try:
        for s, iters in ((0.25, 80), (0.5, 40)):
            a = _scale_affine(s)
            r_s = cv2.resize(g_r, (0, 0), fx=s, fy=s, interpolation=cv2.INTER_AREA)
            t_s = cv2.resize(g_t, (0, 0), fx=s, fy=s, interpolation=cv2.INTER_AREA)
            w_s = (a @ warp @ np.linalg.inv(a)).astype(np.float32)
            criteria = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, iters, 1e-5)
            _, w_s = cv2.findTransformECC(t_s, r_s, w_s, cv2.MOTION_HOMOGRAPHY, criteria, None, 5)
            warp = np.linalg.inv(a) @ w_s.astype(np.float64) @ a
    except cv2.error:
        return render, 0.0, False
    pts = np.array(
        [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1], [(w - 1) / 2, 0], [(w - 1) / 2, h - 1],
         [0, (h - 1) / 2], [w - 1, (h - 1) / 2]], dtype=np.float64,
    )
    mapped = cv2.perspectiveTransform(pts.reshape(-1, 1, 2), warp).reshape(-1, 2)
    shift = float(np.max(np.linalg.norm(mapped - pts, axis=1)))
    if not np.all(np.isfinite(mapped)) or shift > ALIGN_MAX_SHIFT * w:
        return render, shift, False
    aligned = cv2.warpPerspective(
        render, warp, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_REPLICATE,
    )
    if np.mean((aligned - target) ** 2) < np.mean((render - target) ** 2):
        return aligned, shift, True
    return render, shift, False


# ---------------------------------------------------------------------------- metrics
def psnr(pred: np.ndarray, target: np.ndarray) -> float:
    mse = float(np.mean((pred.astype(np.float64) - target) ** 2))
    return 100.0 if mse <= 1e-10 else -10.0 * math.log10(mse)


def ssim(pred: np.ndarray, target: np.ndarray) -> float:
    c1, c2 = 0.01 ** 2, 0.03 ** 2

    def f(x):  # 11x11 Gaussian window, sigma 1.5, zero padding ("same" size)
        return cv2.GaussianBlur(x, (11, 11), 1.5, borderType=cv2.BORDER_CONSTANT)

    vals = []
    for c in range(3):
        x, y = pred[:, :, c], target[:, :, c]
        mx, my = f(x), f(y)
        sxx, syy, sxy = f(x * x) - mx * mx, f(y * y) - my * my, f(x * y) - mx * my
        m = ((2 * mx * my + c1) * (2 * sxy + c2)) / ((mx * mx + my * my + c1) * (sxx + syy + c2))
        vals.append(float(m.mean()))
    return float(np.clip(np.mean(vals), 0.0, 1.0))


class Lpips:
    def __init__(self) -> None:
        import torch
        import lpips

        self.torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        candidates = [ROOT / "data" / "downloads" / "models" / VGG_FILE]
        for env in ("TORCH_HOME",):
            if os.environ.get(env):
                candidates.append(Path(os.environ[env]) / "hub" / "checkpoints" / VGG_FILE)
        candidates.append(Path.home() / ".cache" / "torch" / "hub" / "checkpoints" / VGG_FILE)
        self.source = None
        model = None
        for path in candidates:
            if not path.is_file():
                continue
            model = lpips.LPIPS(net="vgg", pretrained=True, pnet_rand=True, verbose=False)
            state = torch.load(path, map_location="cpu")
            n = 0
            for name, param in model.net.named_parameters():
                _, idx, kind = name.split(".")
                param.data.copy_(state[f"features.{idx}.{kind}"])
                n += 1
            if n != 26:
                raise RuntimeError(f"loaded {n} VGG tensors from {path}, expected 26")
            self.source = str(path)
            break
        if model is None:
            model = lpips.LPIPS(net="vgg", verbose=False)  # torchvision cache / download
            self.source = "torchvision default"
        self.model = model.to(self.device).eval()

    def __call__(self, pred: np.ndarray, target: np.ndarray) -> float:
        t = self.torch
        with t.no_grad():
            a = t.from_numpy(np.ascontiguousarray(pred)).permute(2, 0, 1)[None].to(self.device)
            b = t.from_numpy(np.ascontiguousarray(target)).permute(2, 0, 1)[None].to(self.device)
            return float(np.clip(self.model(a, b, normalize=True).item(), 0.0, 1.0))


# ---------------------------------------------------------------------------- scoring
def view_list(scene: str) -> list[Path]:
    return sorted(p for p in (GT_DIR / scene).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def discover(output_root: Path) -> list[Path]:
    if not output_root.is_dir():
        return []
    return sorted(
        d for d in output_root.iterdir()
        if d.is_dir() and any((d / scene).is_dir() for scene in SCENES)
    )


def score_method(method_dir: Path, targets: dict, lp: Lpips) -> tuple[dict, dict]:
    meta: dict = {"slice": SLICE, "output_dir": str(method_dir), "scenes": {}, "failed_views": {}}
    near_duplicates = []
    scene_scores = {}
    for scene, size in SCENES.items():
        per_view = {"psnr": [], "ssim": [], "lpips": [], "psnr_unaligned": []}
        n_aligned, shifts, failed = 0, [], {}
        for gt_path, target in targets[scene]:
            name = gt_path.stem
            vals = None
            try:
                render, status = load_render(method_dir / scene, name, size)
                if render is None:
                    failed[name] = status
                else:
                    raw_psnr = psnr(render, target)
                    aligned, shift, used = align(render, target)
                    p = psnr(aligned, target)
                    vals = {
                        "psnr": p,
                        "ssim": ssim(aligned, target),
                        "lpips": lp(aligned, target),
                        "psnr_unaligned": raw_psnr,
                    }
                    if max(raw_psnr, p) >= NEAR_DUPLICATE_PSNR:
                        near_duplicates.append(f"{scene}/{name}")
                    n_aligned += int(used)
                    shifts.append(shift if used else 0.0)
            except Exception as exc:  # a broken output never stops the evaluation
                failed[name] = f"error: {exc!r}"
                vals = None
            if vals is None:
                vals = {**WORST, "psnr_unaligned": WORST["psnr"]}
            for k, v in vals.items():
                per_view[k].append(v)
        scene_scores[scene] = {k: float(np.mean(v)) for k, v in per_view.items()}
        meta["scenes"][scene] = {
            **scene_scores[scene],
            "num_views": len(targets[scene]),
            "num_failed_views": len(failed),
            "num_aligned_views": n_aligned,
            "mean_alignment_shift_px": float(np.mean(shifts)) if shifts else 0.0,
        }
        if failed:
            meta["failed_views"][scene] = failed
    result = {k: float(np.mean([scene_scores[s][k] for s in SCENES])) for k in ("psnr", "ssim", "lpips")}
    meta["psnr_unaligned"] = float(np.mean([scene_scores[s]["psnr_unaligned"] for s in SCENES]))
    if near_duplicates:
        meta["status"] = f"failed: near-copy of the target in {near_duplicates[:5]}"
        result = dict(WORST)
    else:
        meta["status"] = "ok"
    return result, meta


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=ROOT / "checkpoints")
    parser.add_argument("--scores-path", type=Path, default=ROOT / "scoring" / "scores_train.json")
    args = parser.parse_args()

    if args.scores_path.exists():
        args.scores_path.unlink()
    targets = {scene: [(p, load_target(p, size)) for p in view_list(scene)] for scene, size in SCENES.items()}
    lp = Lpips()
    print(f"[eval/train] LPIPS VGG weights: {lp.source}; device {lp.device}", file=sys.stderr)

    results, metadata = {}, {}
    methods = discover(args.output_root)
    for method_dir in methods:
        name = method_dir.name
        try:
            results[name], metadata[name] = score_method(method_dir, targets, lp)
        except Exception:
            results[name] = dict(WORST)
            metadata[name] = {"slice": SLICE, "status": "failed: " + traceback.format_exc(limit=3)}
        print(f"[eval/train] {name}: {results[name]} ({metadata[name].get('status')})", file=sys.stderr)
    if not methods:
        results["missing_output"] = dict(WORST)
        metadata["missing_output"] = {"slice": SLICE, "status": f"failed: no method outputs under {args.output_root}"}

    scores = {
        "experiments": {
            EXPERIMENT: {
                "results": results,
                "_metadata_by_method": metadata,
                "_protocol": {
                    "slice": SLICE,
                    "scenes": {s: {"size": list(SCENES[s]), "views": [p.stem for p, _ in targets[s]]} for s in SCENES},
                    "worst_values": WORST,
                    "near_duplicate_psnr": NEAR_DUPLICATE_PSNR,
                    "alignment_max_shift_fraction_of_width": ALIGN_MAX_SHIFT,
                },
            }
        }
    }
    args.scores_path.parent.mkdir(parents=True, exist_ok=True)
    args.scores_path.write_text(json.dumps(scores, indent=2))
    print(json.dumps({EXPERIMENT: results}, indent=2))


if __name__ == "__main__":
    main()
