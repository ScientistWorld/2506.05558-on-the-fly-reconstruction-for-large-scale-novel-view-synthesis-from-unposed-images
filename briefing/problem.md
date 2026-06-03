# Problem Definition

Reconstruct a scene for novel-view synthesis from a time-ordered image sequence of a static environment.

## Research Question

Can a system produce accurate held-out novel views when camera poses are not supplied as input?

## Why It Matters

Many practical captures are videos or image streams without reliable calibrated trajectories. A useful method should turn these sequences into renderable 3D scenes without requiring a slow offline structure-from-motion preprocessing stage.

## Success Criteria

A successful solution renders held-out views with high PSNR and SSIM, low LPIPS, and does so while preserving the unposed-input constraint.
