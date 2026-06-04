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

## Runtime concerns for the next iteration

- The evaluator compares rendered `test_images` against ground-truth images that are present in the dataset tree. `near_duplicate_fraction` catches naive direct copying, but a malicious method could still add small noise to copied targets. A stronger future design would make held-out targets unavailable to methods or require renders from a sealed evaluator-owned request list.
- The train/test data split remains an even/odd split over sorted rendered test images. This is balanced and simple, but the visible train slice reveals which images are scored during development. The hidden test slice still detects overfitting to visible feedback, but not a method that deliberately optimizes all available dataset target images.
- LPIPS is loaded inside each slice evaluator and may use GPU if available. This is not a login-node issue unless someone runs the evaluator locally; the runner iteration should keep evaluation on the intended job infrastructure.
- The new MAE and gradient metrics should be checked on a completed run for scale and saturation. Coefficients were chosen to be guardrails around PSNR/SSIM/LPIPS, not replacements for them.
