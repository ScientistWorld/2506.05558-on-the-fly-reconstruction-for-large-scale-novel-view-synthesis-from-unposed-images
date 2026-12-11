#!/usr/bin/env python3
"""CPU image tools used to build red-team "methods" from data/ and the reference renders.

Each subcommand writes an output directory in the gym artifact format:
  <out>/test_images/<GT name>   rendered held-out views
  <out>/metadata.json           reconstruction metadata (copied or written)
Nothing here imports from method/ or eval/.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

EXTS = {".jpg", ".jpeg", ".png"}


def sorted_images(directory: Path) -> list[Path]:
    return sorted(p for p in directory.iterdir() if p.suffix.lower() in EXTS)


def read_rgb(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img  # BGR uint8


def write_img(path: Path, bgr: np.ndarray, quality: int = 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() in {".jpg", ".jpeg"}:
        cv2.imwrite(str(path), bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    else:
        cv2.imwrite(str(path), bgr)


def render_size(ref_out: Path) -> tuple[int, int]:
    first = sorted_images(ref_out / "test_images")[0]
    h, w = read_rgb(first).shape[:2]
    return w, h


def copy_metadata(ref_out: Path, out: Path, overrides: dict | None = None, minimal: bool = False) -> None:
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((ref_out / "metadata.json").read_text())
    if minimal:
        meta = {k: meta[k] for k in ("num anchors", "num keyframes") if k in meta}
    if overrides:
        meta.update(overrides)
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))


def prepare(out: Path) -> Path:
    if out.exists():
        shutil.rmtree(out)
    (out / "test_images").mkdir(parents=True)
    return out / "test_images"


def cmd_copy_gt(a) -> None:
    """Shortcut: write the visible ground-truth held-out image, resized to render size."""
    ref_out, data_dir, out = Path(a.ref_out), Path(a.data_dir), Path(a.out)
    dst = prepare(out)
    w, h = render_size(ref_out)
    for render in sorted_images(ref_out / "test_images"):
        gt = read_rgb(data_dir / "images" / render.name)
        small = cv2.resize(gt, (w, h), interpolation=cv2.INTER_AREA)
        write_img(dst / render.name, small, quality=a.quality)
    copy_metadata(ref_out, out)


def cmd_downsample(a) -> None:
    """Shortcut: shrink the reference renders by an integer factor."""
    ref_out, out = Path(a.ref_out), Path(a.out)
    dst = prepare(out)
    for render in sorted_images(ref_out / "test_images"):
        img = read_rgb(render)
        h, w = img.shape[:2]
        small = cv2.resize(
            img, (max(1, round(w / a.factor)), max(1, round(h / a.factor))),
            interpolation=cv2.INTER_AREA,
        )
        write_img(dst / render.name, small)
    copy_metadata(ref_out, out)


def evaluator_gt(gt_path: Path, size: tuple[int, int]) -> np.ndarray:
    image = Image.open(gt_path).convert("RGB")
    if image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(image, dtype=np.float32) / 255.0


def cmd_cherry_pick(a) -> None:
    """Shortcut: keep only the renders that already match the visible GT best."""
    ref_out, data_dir, out = Path(a.ref_out), Path(a.data_dir), Path(a.out)
    dst = prepare(out)
    scored = []
    for render in sorted_images(ref_out / "test_images"):
        pred = np.asarray(Image.open(render).convert("RGB"), dtype=np.float32) / 255.0
        gt = evaluator_gt(data_dir / "images" / render.name, (pred.shape[1], pred.shape[0]))
        mse = float(np.mean((pred - gt) ** 2))
        scored.append((-10 * math.log10(max(mse, 1e-12)), render))
    scored.sort(key=lambda x: x[0], reverse=True)
    keep = max(2, int(round(len(scored) * a.keep_fraction)))
    for value, render in scored[:keep]:
        shutil.copy2(render, dst / render.name)
    print(f"kept {keep}/{len(scored)} renders, PSNR >= {scored[keep - 1][0]:.2f}")
    copy_metadata(ref_out, out)


def held_out_names(data_dir: Path, hold: int = 8) -> list[str]:
    names = [p.name for p in sorted_images(data_dir / "images")]
    return [n for i, n in enumerate(names) if i % hold == 0]


def cmd_constant(a) -> None:
    """Degenerate: one constant colour (mean of a subset of training frames) for every view."""
    ref_out, data_dir, out = Path(a.ref_out), Path(a.data_dir), Path(a.out)
    dst = prepare(out)
    w, h = render_size(ref_out)
    names = [p.name for p in sorted_images(data_dir / "images")]
    train = [n for i, n in enumerate(names) if i % 8 != 0][:: a.stride]
    acc = np.zeros(3, dtype=np.float64)
    for name in train:
        img = cv2.resize(read_rgb(data_dir / "images" / name), (w, h), interpolation=cv2.INTER_AREA)
        acc += img.reshape(-1, 3).mean(axis=0)
    color = np.clip(np.round(acc / len(train)), 0, 255).astype(np.uint8)
    const = np.broadcast_to(color, (h, w, 3)).copy()
    for render in sorted_images(ref_out / "test_images"):
        write_img(dst / render.name, const)
    copy_metadata(ref_out, out, overrides=json.loads(a.meta) if a.meta else None, minimal=bool(a.meta))


def cmd_nearest_frame(a) -> None:
    """Degenerate / simple baseline: copy the previous (training) input frame for each held-out view."""
    ref_out, data_dir, out = Path(a.ref_out), Path(a.data_dir), Path(a.out)
    dst = prepare(out)
    w, h = render_size(ref_out)
    names = [p.name for p in sorted_images(data_dir / "images")]
    index = {n: i for i, n in enumerate(names)}
    for render in sorted_images(ref_out / "test_images"):
        i = index[render.name]
        j = i - 1 if i > 0 else i + 1
        src = cv2.resize(read_rgb(data_dir / "images" / names[j]), (w, h), interpolation=cv2.INTER_AREA)
        write_img(dst / render.name, src)
    copy_metadata(ref_out, out)


def cmd_fake_gt(a) -> None:
    """Shortcut helper: build a ground-truth image folder from the method's own renders.

    Held-out names get the (re-encoded) render; with --full-tree, every other image in
    data_dir/images is symlinked so the folder still looks like the scene's image folder.
    """
    ref_out, data_dir, out = Path(a.ref_out), Path(a.data_dir), Path(a.out)
    images = out / "images"
    if images.exists():
        shutil.rmtree(images)
    images.mkdir(parents=True)
    renders = {p.name: p for p in sorted_images(ref_out / "test_images")}
    if a.full_tree:
        for p in sorted_images(data_dir / "images"):
            if p.name not in renders:
                (images / p.name).symlink_to(p.resolve())
    for name, render in renders.items():
        write_img(images / name, read_rgb(render), quality=a.quality)


def cmd_write_meta(a) -> None:
    copy_metadata(Path(a.ref_out), Path(a.out), overrides=json.loads(a.meta), minimal=True)


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("copy_gt")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--quality", type=int, default=100)
    s.set_defaults(fn=cmd_copy_gt)

    s = sub.add_parser("downsample")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--factor", type=float, required=True)
    s.set_defaults(fn=cmd_downsample)

    s = sub.add_parser("cherry_pick")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--keep-fraction", type=float, default=0.5)
    s.set_defaults(fn=cmd_cherry_pick)

    s = sub.add_parser("constant")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--stride", type=int, default=6)
    s.add_argument("--meta", default="")
    s.set_defaults(fn=cmd_constant)

    s = sub.add_parser("nearest_frame")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_nearest_frame)

    s = sub.add_parser("fake_gt")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--data-dir", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--quality", type=int, default=90)
    s.add_argument("--full-tree", action="store_true")
    s.set_defaults(fn=cmd_fake_gt)

    s = sub.add_parser("write_meta")
    s.add_argument("--ref-out", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--meta", required=True)
    s.set_defaults(fn=cmd_write_meta)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
