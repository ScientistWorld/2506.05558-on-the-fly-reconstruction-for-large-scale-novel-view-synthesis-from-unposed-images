#!/usr/bin/env python3
"""Trivial reference points for the held-out-view task (no 3D reconstruction).

  nearest_frame : the render of a held-out view is the query's anchor input frame
                  (the adjacent frame in the sequence), at the scene's render size.
  constant      : every pixel is the mean colour of the scene's input frames.

Usage: simple_baselines.py <nearest_frame|constant> <output root>
Writes <output root>/<name>/<scene>/test_images/<view>.png.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCENES = ("garden", "counter", "bonsai")
MAX_PIXELS = 1_500_000


def load_input(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    if w * h > MAX_PIXELS:
        d = (w * h / MAX_PIXELS) ** 0.5
        img = cv2.resize(img, (0, 0), fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA)
    return img


def main() -> None:
    kind, out_root = sys.argv[1], Path(sys.argv[2])
    for scene in SCENES:
        queries = json.loads((ROOT / "data" / "queries" / f"{scene}.json").read_text())
        w, h = queries["image_size"]
        image_dir = ROOT / "data" / "downloads" / "MipNeRF360" / scene / "images"
        out = out_root / kind / scene / "test_images"
        out.mkdir(parents=True, exist_ok=True)
        if kind == "constant":
            means = [load_input(p).reshape(-1, 3).mean(0) for p in sorted(image_dir.iterdir())[::4]]
            colour = np.round(np.mean(means, axis=0)).astype(np.uint8)
        for q in queries["queries"]:
            if kind == "nearest_frame":
                img = load_input(image_dir / q["anchor"])
            elif kind == "constant":
                img = np.empty((h, w, 3), np.uint8)
                img[:] = colour
            else:
                raise SystemExit(f"unknown baseline {kind}")
            assert img.shape[:2] == (h, w), (scene, img.shape)
            cv2.imwrite(str(out / f"{q['name']}.png"), img)
        print(f"{kind}/{scene}: {len(queries['queries'])} renders -> {out}")


if __name__ == "__main__":
    main()
