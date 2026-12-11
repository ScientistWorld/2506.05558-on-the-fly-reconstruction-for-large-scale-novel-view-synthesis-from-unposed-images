#!/usr/bin/env python3
"""Lay out the MipNeRF360 scenes for the benchmark (pure Python, no numpy).

Input : <src>/<scene>/images/*.JPG   (the extracted paper archive; sparse/ is ignored)
Output: <dst>/MipNeRF360/<scene>/images/      input frames only (7 of every 8 frames)
        <dst>/MipNeRF360_val/<scene>/          held-out frames of the validation slice

Held-out frames are those with index % 8 == 0 in the sorted file list (the paper's
protocol). Held-out frames with an even rank (index % 16 == 0) form the validation
slice scored by eval/train/. Held-out frames with an odd rank (index % 16 == 8) form the
hidden test slice; they are NOT written anywhere under data/ (the hidden test keeps its own
copy). Camera poses (sparse/) are never copied: methods get unposed images only.

Usage: split_holdout.py <src MipNeRF360 dir> <dst data/downloads dir>
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

SCENES = ("garden", "counter", "bonsai")
HOLD = 8


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    for scene in SCENES:
        names = sorted(p.name for p in (src / scene / "images").iterdir() if p.is_file())
        img_out = dst / "MipNeRF360" / scene / "images"
        val_out = dst / "MipNeRF360_val" / scene
        img_out.mkdir(parents=True, exist_ok=True)
        val_out.mkdir(parents=True, exist_ok=True)
        n_in = n_val = n_hidden = 0
        for i, name in enumerate(names):
            source = src / scene / "images" / name
            if i % HOLD != 0:
                shutil.copy2(source, img_out / name)
                n_in += 1
            elif (i // HOLD) % 2 == 0:
                shutil.copy2(source, val_out / name)
                n_val += 1
            else:
                n_hidden += 1
        print(f"{scene}: {n_in} input frames, {n_val} validation views, {n_hidden} hidden test views (not copied)")


if __name__ == "__main__":
    main()
