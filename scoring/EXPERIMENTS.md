# Experiments

## mipnerf360_unposed_nvs

This experiment tests whether a method can reconstruct MipNeRF360 scenes from ordered images without supplied camera poses and render held-out views accurately. It measures image quality and records whether the run depended on precomputed poses, so improvements must preserve the unposed-input setting rather than moving the problem to an offline posed reconstruction workflow.
