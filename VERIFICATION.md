# Verification Report

## Initial Assessment

The workspace started at `core_claim_plus` with a valid three-scene MipNeRF360 reproduction. The claimed milestone is justified: the implementation is the official on-the-fly NVS code path, scores are produced from method artifacts, and the reproduced three-scene average is numerically plausible against the paper's MipNeRF360 result.

## Issues Found

- Minor: method-agnostic documents included paper-specific method labels, reported values, and template comments that were not appropriate for from-scratch scientist agents.
- Minor: auxiliary train/test MAE metrics and diagnostic representation metrics had coefficients that were too large relative to the primary image-quality objective.
- Cosmetic/environmental: root metadata files are mounted as read-only device files in this execution environment, but tracked content was already protected with local skip-worktree settings. This is a runner mount artifact, not a repository content issue.

## Fixes Applied

- Rewrote `briefing/evaluation.md`, `scoring/EXPERIMENTS.md`, `scoring/TARGETS.md`, `scoring/CONSTRAINTS.md`, and `scoring/DIRECTION.md` to be concise, method-safe, and gym-facing.
- Adjusted `scoring/reference.json` coefficients so PSNR/SSIM/LPIPS and the unposed-input guardrail dominate scoring, while auxiliary MAE and metadata metrics remain weak guardrails.
- Verified `scripts/download.sh` URLs with `curl -I -L --max-time 15`; all required public sources returned 200 responses.
- Ran `python validate.py --compare`, `bash scripts/evaluate.sh ...`, and shell syntax checks successfully.

## Final Judgment

The workspace is ready to serve as a research gym. Improve-mode agents can build from the official method and existing artifacts; from-scratch agents get a method-agnostic problem/evaluation definition and reusable scoring scripts. The main limitation is coverage: the gym validates the core claim on three MipNeRF360 scenes, but it does not exercise the paper's large-scale anchor behavior or broader dataset matrix.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: high
- Key limitation: MipNeRF360 core-claim coverage only; large-scale and ablation claims are not scored.
