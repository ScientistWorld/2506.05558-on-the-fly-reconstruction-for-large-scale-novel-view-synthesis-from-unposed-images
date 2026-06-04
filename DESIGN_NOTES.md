# Train/Test Evaluation Design Notes

## Checks performed

- Read `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. Train invokes `eval/train/evaluate.py` and writes `scoring/scores_train.json`; test invokes `eval/test/evaluate.py` and writes `scoring/scores_test.json`.
- Read both slice evaluators to confirm they score artifacts written by a method (`test_images`, `metadata.json`, and `run_manifest.json`) instead of re-running the paper method inline.
- Grepped for train/test cross-imports and only found script entry-point references plus score path arguments.
- Grepped `scoring/reference.json` and the train/test evaluators for paper-agreement metric names. No active metric is shaped as deviation from the paper's reported value.
- Confirmed `scoring/scores_train.json` and `scoring/scores_test.json` do not exist.
- Ran `bash -n` on both train/test evaluate scripts.

## Changes made

- Added train/test artifact-only quality metrics:
  - `color_mae` for direct RGB error and exposure/color drift.
  - `edge_mae` for RGB error on high-gradient ground-truth regions, making blurrier shortcuts easier to catch.
  - `gradient_mae` for Sobel-gradient mismatch, adding texture/edge triangulation beyond PSNR, SSIM, and LPIPS.
  - `near_duplicate_fraction` to flag exact or near-exact ground-truth image copying into the render directory.
- Added the same metrics to `scoring/reference.json` with required `higher_is_better`, `coefficient`, and `description` fields.
- Added missing descriptions for all pre-existing metrics in `scoring/reference.json`.
- Reduced the `num_keyframes` coefficient from `-0.02` to `-0.002` so it remains a secondary resource guardrail rather than dominating the core image-quality objective.
- Tightened method filtering in train/test disk discovery so a provided `--method-name` filters subdirectories under an output root.
- Tightened `eval/test/evaluate.py` so, when `scoring/scores_train.json` exists and `--method-name` is provided, stale train-score metadata cannot cause an unrelated method to be scored.

## Completed run assessment

- Job `c72aa750-584` ran `scripts/evaluate_train.sh /home/user/checkpoints` and `scripts/evaluate_test.sh /home/user/checkpoints` successfully on 2026-06-04.
- Both split score files contain real values for the same method identifiers: `ours`, `ours_counter`, `ours_bonsai`, and `ours_3scene_avg`.
- The train/test image lists are disjoint by construction and by recorded metadata: even sorted rendered images for train, odd sorted rendered images for test.
- Aggregate `ours_3scene_avg` scores are close but not byte-identical across slices: train PSNR `24.5115`, SSIM `0.7649`, LPIPS `0.2392`; test PSNR `25.0978`, SSIM `0.7890`, LPIPS `0.2221`.
- Added MAE and gradient metrics are non-saturated and move consistently with PSNR/SSIM/LPIPS. `near_duplicate_fraction` is `0.0` on both slices, which indicates no direct target-image copying in the current outputs rather than a scoring failure.
- No runtime signal indicated a paper-agreement metric, a train/test path copy-paste bug, missing methods, or a 10x split collapse. The split is suitable as a baseline for detecting visible-slice overfitting.

## Remaining caveats

- The evaluator compares rendered `test_images` against ground-truth images that are present in the dataset tree. `near_duplicate_fraction` catches naive direct copying, but a malicious method could still add small noise to copied targets. A stronger future design would make held-out targets unavailable to methods or require renders from a sealed evaluator-owned request list.
- The train/test data split remains an even/odd split over sorted rendered test images. This is balanced and simple, but the visible train slice reveals which images are scored during development. The hidden test slice still detects overfitting to visible feedback, but not a method that deliberately optimizes all available dataset target images.
- LPIPS is loaded inside each slice evaluator and may use GPU if available. This is not a login-node issue as long as evaluation stays on the intended job infrastructure.
