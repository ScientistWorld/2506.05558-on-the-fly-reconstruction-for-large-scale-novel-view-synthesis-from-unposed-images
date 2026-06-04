# Evaluation

## Task

Evaluate novel-view synthesis from ordered image sequences where camera poses are not supplied to the method. A submission must produce a reconstruction output directory for each scene, including rendered held-out images and metadata that records image-quality scores and whether precomputed poses were used.

## Metrics

The primary metric is PSNR on held-out views; higher is better. SSIM is a supporting structural-similarity metric; higher is better. LPIPS is a supporting perceptual-distance metric; lower is better.

The benchmark also records guardrail metrics. `requires_precomputed_poses` must remain `0` for the active unposed-input target. Additional error metrics such as color, edge, and gradient MAE are used in train/test scoring to catch shortcuts that preserve average fidelity while degrading visible structure.

## Protocol

The active benchmark uses the provided MipNeRF360 scene subset with the repository's fixed held-out-view convention. Methods should write outputs under `checkpoints/` or another directory with the same artifact format. `scripts/evaluate.sh` scores a single output directory, while `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` rescore all discoverable method outputs on disjoint even/odd held-out render slices.
