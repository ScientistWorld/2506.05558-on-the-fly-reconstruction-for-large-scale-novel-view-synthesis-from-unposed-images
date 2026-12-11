#!/usr/bin/env python3
"""Build the held-out-view query files in data/queries/ (pure Python, no numpy).

Every 8th frame of each ordered MipNeRF360 sequence (sorted file names, index % 8 == 0,
the paper's protocol) is held out: it is never given to a method as an input image.
A method is told *where* each held-out camera is, relative to an adjacent input frame,
and must render that view. The relative pose comes from the dataset's offline COLMAP
reconstruction (pseudo ground truth), expressed so that it does not depend on the
global frame or scale of the method's own reconstruction:

  * ``anchor``      : an input frame adjacent to the held-out frame in the sequence.
  * ``scale_pair``  : two input frames adjacent to the held-out frame; the distance
                      between their camera centres is the unit of ``t_rel``.
  * ``R_rel``       : 3x3 rotation with  R_heldout = R_rel @ R_anchor  (world-to-camera
                      rotations, OpenCV/COLMAP camera axes: x right, y down, z forward).
  * ``t_rel``       : centre of the held-out camera expressed in the anchor camera's
                      frame, divided by |c(scale_pair[0]) - c(scale_pair[1])|.

So with a method's own estimates (R_a, c_a) for the anchor and s = |c_p0 - c_p1|:
  R_h = R_rel @ R_a ;  c_h = c_a + R_a^T @ (s * t_rel) ;  t_h = -R_h @ c_h.

Usage: make_queries.py <colmap images.txt> <scene name> <out.json>
       (the image list is taken from images.txt; the sequence order is sorted names)
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HOLD = 8
# Render resolution of every scene, fixed by the benchmark (width, height).
IMAGE_SIZE = {"garden": [1297, 840], "counter": [1500, 1000], "bonsai": [1500, 1000]}


def qvec2rotmat(q):
    w, x, y, z = q
    return [
        [1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * w * z, 2 * z * x + 2 * w * y],
        [2 * x * y + 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * w * x],
        [2 * z * x - 2 * w * y, 2 * y * z + 2 * w * x, 1 - 2 * x * x - 2 * y * y],
    ]


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def transpose(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def matvec(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def read_images_txt(path: Path) -> dict[str, tuple[list, list]]:
    poses = {}
    lines = [ln for ln in path.read_text().splitlines() if ln and not ln.startswith("#")]
    for ln in lines[0::2]:
        parts = ln.split()
        q = [float(v) for v in parts[1:5]]
        t = [float(v) for v in parts[5:8]]
        name = Path(" ".join(parts[9:])).name
        rot = qvec2rotmat(q)
        centre = [-c for c in matvec(transpose(rot), t)]
        poses[name] = (rot, centre)
    return poses


def build(poses: dict, scene: str) -> dict:
    names = sorted(poses)
    n = len(names)
    queries = []
    for i, name in enumerate(names):
        if i % HOLD != 0:
            continue
        if i == 0:
            anchor, pair = names[1], (names[1], names[2])
        elif i == n - 1:
            anchor, pair = names[i - 1], (names[i - 2], names[i - 1])
        else:
            anchor, pair = names[i - 1], (names[i - 1], names[i + 1])
        r_h, c_h = poses[name]
        r_a, c_a = poses[anchor]
        c0, c1 = poses[pair[0]][1], poses[pair[1]][1]
        scale = math.sqrt(sum((c0[k] - c1[k]) ** 2 for k in range(3)))
        r_rel = matmul(r_h, transpose(r_a))
        t_rel = [v / scale for v in matvec(r_a, [c_h[k] - c_a[k] for k in range(3)])]
        queries.append(
            {
                "name": Path(name).stem,
                "sequence_index": i,
                "anchor": anchor,
                "scale_pair": list(pair),
                "R_rel": [[round(v, 10) for v in row] for row in r_rel],
                "t_rel": [round(v, 10) for v in t_rel],
            }
        )
    return {
        "scene": scene,
        "num_frames_in_sequence": n,
        "holdout_rule": f"sorted file names, index % {HOLD} == 0",
        "image_size": IMAGE_SIZE[scene],
        "convention": (
            "World-to-camera rotations, OpenCV camera axes. R_heldout = R_rel @ R_anchor; "
            "c_heldout = c_anchor + R_anchor^T @ (s * t_rel), s = |c(scale_pair[0]) - "
            "c(scale_pair[1])| measured in the method's own reconstruction."
        ),
        "queries": queries,
    }


def main() -> None:
    images_txt, scene, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    data = build(read_images_txt(images_txt), scene)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n")
    print(f"{scene}: {len(data['queries'])} held-out queries of {data['num_frames_in_sequence']} frames -> {out}")


if __name__ == "__main__":
    main()
