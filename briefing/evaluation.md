# Evaluation

## Metrics

Novel-view quality is measured with PSNR and SSIM, where higher is better, and LPIPS, where lower is better. The benchmark also records `requires_precomputed_poses`; this must remain `0` for the unposed reconstruction target.

## Baselines and Targets

The active target is the paper's MipNeRF360 evaluation. Table 1 reports the proposed method at PSNR 24.31, SSIM 0.775, and LPIPS 0.300 on the MipNeRF360 average without precomputed poses.

The same table reports pose-free online baselines Photo-SLAM at 16.54/0.505/0.603 and MonoGS at 14.46/0.436/0.663. Offline COLMAP+3DGS reaches higher quality but violates the active unposed-input constraint.

## Evaluation Protocol

The active reproduction target runs the official MipNeRF360 `garden`, `counter`, and `bonsai` scenes with `test_hold=8`. Each run writes a reconstruction output directory containing `metadata.json` and `run_manifest.json`. `scripts/evaluate.sh` reads those artifacts and writes per-scene entries in `scoring/scores.json`; `eval/aggregate_scene_scores.py` then adds the three-scene aggregate used for comparison with the paper's MipNeRF360 average.
