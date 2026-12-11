# Targets

## mipnerf360_unposed_nvs

Scored on the hidden test as the 3-scene mean (garden, counter, bonsai) over held-out views.

Benefit targets:
- `psnr`: higher is better (primary, coefficient 1.0).
- `ssim`: higher is better (coefficient 0.4).
- `lpips` (VGG): lower is better (coefficient 0.4).

Constraint (enforced by construction, not a self-reported number):
- Unposed input: the workspace contains no camera poses, intrinsics or SfM outputs for the scenes, and the held-out frames are not inputs. A method must recover cameras from the input images itself.
- Valid output: every held-out view of every scene must be rendered at the given size; a missing or invalid render scores the worst value, and a near-copy of a target fails the method.

Not scored: processing time (the paper's on-the-fly speed claim) and the paper's large-scale anchor results; see `HARDENING.md`.
