# Constraints

## Input setting

- Use only the ordered input frames in `data/downloads/MipNeRF360/<scene>/images/` and the camera queries in `data/queries/<scene>.json` for a scene's reconstruction.
- Do not use camera poses, intrinsics or SfM/SLAM outputs produced offline for these scenes (COLMAP, GLOMAP or similar run over the sequence, or poses shipped with any copy of the dataset). Cameras must be recovered by the method from the images, processing the sequence in its capture order.
- Do not use the held-out frames as input: neither the validation frames in `data/downloads/MipNeRF360_val/` nor any copy of the dataset that contains the held-out frames. They exist only to score renders.
- Pretrained, scene-independent networks (feature extractors, monocular depth) are allowed.

## Outputs

- Write `checkpoints/<method>/<scene>/test_images/<name>.png` for every query, at the query file's `image_size`. Renders must come from the reconstruction; do not paste input frames or ground-truth images.
- Each directory under `checkpoints/` is scored as a separate method.

## Compliance Checklist

- [ ] No precomputed or offline-estimated camera poses or intrinsics are used.
- [ ] Held-out frames (validation or test) are never reconstruction input.
- [ ] Every query of every scene is rendered at the required size.
- [ ] Evaluation runs only through `scripts/evaluate_train.sh` / `scripts/evaluate_test.sh` on the written renders.
