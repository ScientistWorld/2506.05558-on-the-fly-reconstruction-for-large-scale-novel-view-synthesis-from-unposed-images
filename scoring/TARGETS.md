# Targets

## mipnerf360_unposed_nvs

Optimize held-out novel-view quality on the provided MipNeRF360 scenes while preserving the unposed-input constraint.

Primary target:
- `psnr`: higher is better.

Supporting quality targets:
- `ssim`: higher is better.
- `lpips`: lower is better.
- `color_mae`, `edge_mae`, `gradient_mae`: lower is better where available.

Constraint and guardrail targets:
- `requires_precomputed_poses`: must remain `0`.
- `near_duplicate_fraction`: must remain `0`; nonzero values indicate suspiciously direct target-image copying.
- `num_anchors` and `num_keyframes`: diagnostic representation/resource metrics. They should not be optimized at the expense of image quality.
