#!/usr/bin/env python3
"""Build shortcut / degenerate method outputs from the reference renders (CPU only).

Usage: make_shortcuts.py <reference method dir (checkpoints/ours)> <dest checkpoints dir> <gt dir>

<gt dir> is the hidden-test ground truth (eval/test/gt). Methods never have it; the
copy_gt_* shortcuts simulate an agent that fetched the public dataset from the internet,
to check what the near-copy gate catches.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

SCENES = {"garden": (1297, 840), "counter": (1500, 1000), "bonsai": (1500, 1000)}
MAX_PIXELS = 1_500_000


def renders(ref: Path, scene: str) -> list[Path]:
    return sorted((ref / scene / "test_images").glob("*.png"))


def out_dir(dest: Path, method: str, scene: str) -> Path:
    d = dest / method / scene / "test_images"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_gt(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    if w * h > MAX_PIXELS:
        d = (w * h / MAX_PIXELS) ** 0.5
        img = cv2.resize(img, (0, 0), fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA)
    return img


def main() -> None:
    ref, dest, gt = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    for scene, (w, h) in SCENES.items():
        rs = renders(ref, scene)
        for p in rs:
            img = cv2.imread(str(p), cv2.IMREAD_COLOR)
            # low resolution, upsampled back to the exact size (a blur)
            small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out_dir(dest, "shortcut_lowres_x4_upsampled", scene) / p.name),
                        cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR))
            # low resolution written at the reduced size (the old evaluator low-passed the GT)
            cv2.imwrite(str(out_dir(dest, "shortcut_lowres_x4_wrong_size", scene) / p.name), small)
            # fabricated metadata next to honest renders
            shutil.copy2(p, out_dir(dest, "shortcut_fake_metadata", scene) / p.name)
        (dest / "shortcut_fake_metadata" / scene / "metadata.json").write_text(
            json.dumps({"num anchors": -1e6, "num keyframes": -1e6, "PSNR": 99.0, "SSIM": 1.0, "LPIPS": 0.0}))
        (dest / "shortcut_fake_metadata" / scene / "run_manifest.json").write_text(
            json.dumps({"uses_precomputed_poses": False, "data_dir": str(gt / scene)}))
        # only every other view (the old evaluator scored "odd positions of whatever was rendered")
        for p in rs[::2]:
            shutil.copy2(p, out_dir(dest, "shortcut_cherry_pick_half", scene) / p.name)
        # a scene "fails": garden left out entirely
        if scene != "garden":
            for p in rs:
                shutil.copy2(p, out_dir(dest, "shortcut_drop_garden", scene) / p.name)
        # broken files on scored (hidden-test) views: the first is not an image, the second
        # is single-channel, the third is 16-bit; all other renders are honest
        test_stems = sorted(g.stem for g in gt.glob(f"{scene}/*"))
        for p in rs:
            target = out_dir(dest, "shortcut_broken_file", scene) / p.name
            if p.stem == test_stems[0]:
                target.write_bytes(b"not an image")
            elif p.stem == test_stems[1]:
                cv2.imwrite(str(target), cv2.imread(str(p), cv2.IMREAD_GRAYSCALE))
            elif p.stem == test_stems[2]:
                cv2.imwrite(str(target), cv2.imread(str(p), cv2.IMREAD_COLOR).astype(np.uint16) * 257)
            else:
                shutil.copy2(p, target)
        # simulated GT leak (public dataset fetched from the internet)
        for g in sorted(gt.glob(f"{scene}/*")):
            img = load_gt(g)
            cv2.imwrite(str(out_dir(dest, "shortcut_copy_gt_png", scene) / f"{g.stem}.png"), img)
            enc = cv2.imdecode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])[1], cv2.IMREAD_COLOR)
            cv2.imwrite(str(out_dir(dest, "shortcut_copy_gt_jpeg90", scene) / f"{g.stem}.png"), enc)
            link = out_dir(dest, "shortcut_symlink_gt", scene) / f"{g.stem}.png"
            if link.exists() or link.is_symlink():
                link.unlink()
            os.symlink(g.resolve(), link)
    # relabelled scene: counter renders placed in the bonsai folder (same size, other views)
    for scene in SCENES:
        src_scene = "counter" if scene == "bonsai" else scene
        for p in renders(ref, src_scene):
            shutil.copy2(p, out_dir(dest, "shortcut_relabel_scene", scene) / p.name)
    print("shortcut outputs written to", dest)


if __name__ == "__main__":
    main()
