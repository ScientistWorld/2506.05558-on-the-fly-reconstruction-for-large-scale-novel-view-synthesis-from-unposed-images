# Evaluation

## Inputs a method gets

- `data/downloads/MipNeRF360/<scene>/images/`: the ordered input frames (sorted file name = capture order), 7 of every 8 frames of the original sequence. No poses.
- `data/queries/<scene>.json`: one query per held-out frame (every frame whose index in the full sorted sequence is a multiple of 8). Each query gives
  - `name`: the view to render;
  - `anchor`: an adjacent input frame;
  - `scale_pair`: two adjacent input frames whose camera-centre distance is the unit of `t_rel`;
  - `R_rel`, `t_rel`: the held-out camera relative to the anchor camera, from the dataset's offline reconstruction (pseudo ground truth). With world-to-camera rotations and OpenCV axes (x right, y down, z forward), and the method's own estimates for the anchor (rotation `R_a`, centre `c_a`) and `s = |c(scale_pair[0]) - c(scale_pair[1])|`:
    `R_h = R_rel @ R_a`, `c_h = c_a + R_a^T @ (s * t_rel)`.
  - `image_size`: the render size `[width, height]` (garden 1297x840, counter and bonsai 1500x1000). Input frames larger than 1.5 Mpx are compared after an area-averaging resize to this size.
  Intrinsics are not given; render with the camera model the method estimated.
- `data/downloads/MipNeRF360_val/<scene>/`: the original frames of half of the held-out views (the validation / train slice). They are for scoring only and must not be used as reconstruction input.

## What a method must write

`checkpoints/<method>/<scene>/test_images/<name>.png` for every query of every scene: 8-bit RGB, exactly `image_size`. Every directory directly under `checkpoints/` that contains a scene folder is scored as one method. Nothing else a method writes (metadata, manifests, logs, its own metrics) is read.

## Metrics

Per view, after an optional bounded alignment of the render to the target (a projective warp that moves no border point by more than 1.5% of the image width, kept only if it lowers the error; it absorbs sub-degree camera offsets, it cannot add content):

- PSNR (dB, higher is better): primary metric.
- SSIM (11x11 Gaussian window, sigma 1.5; higher is better).
- LPIPS (VGG; lower is better).

Each metric is averaged over the views of a scene, then over the three scenes; that 3-scene mean is the score.

## Failure rules

- A missing, unreadable, non-RGB or wrongly sized render scores PSNR 0, SSIM 0, LPIPS 1 for that view; a missing scene scores that on all its views.
- A render that is a near-copy of its target (PSNR >= 40 dB) fails the whole method: every metric gets its worst value.
- If no method directory exists, a `missing_output` entry with worst values is written.

## Slices

- Train slice (`bash scripts/evaluate_train.sh`, writes `scoring/scores_train.json`): the held-out views whose rank among the held-out frames is even, ground truth in `data/downloads/MipNeRF360_val/`.
- Hidden test (`bash scripts/evaluate_test.sh`, writes `scoring/scores_test.json`): the other half (odd rank: 12 garden, 15 counter, 18 bonsai views), whose ground truth is not in this workspace. Same procedure and code path as the train slice. Only `scoring/scores_test.json` from the hidden run is ranked.
- `bash scripts/evaluate.sh [output root]` runs the train-slice evaluator and writes `scoring/scores.json`.
