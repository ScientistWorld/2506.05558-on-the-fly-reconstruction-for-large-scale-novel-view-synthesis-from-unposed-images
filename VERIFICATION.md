# Verification Report

## Initial Assessment

The workspace started at `core_claim_plus` with a valid three-scene MipNeRF360 reproduction. The claimed milestone is justified: the implementation is the official on-the-fly NVS code path, scores are produced from method artifacts, and the reproduced three-scene average is numerically plausible against the paper's MipNeRF360 result.

## Issues Found

- Minor: `scripts/evaluate.sh` had a default dataset path with incorrect capitalization, so standalone evaluation could fail on a fresh checkout even though explicit evaluation calls worked.
- Minor: downloaded model checkpoints were fetched under `method/`, and the upstream method still had runtime download fallbacks. That is fragile on compute nodes without internet and blurs the data/download boundary.
- Minor: generated scheduler logs under `jobs/` were tracked even though the directory is ignored.
- Cosmetic/environmental: root metadata files are mounted as read-only device files in this execution environment. This is a runner mount artifact, not a repository content issue.

## Fixes Applied

- Corrected the standalone `scripts/evaluate.sh` default path to `data/downloads/MipNeRF360/garden`.
- Moved the required XFeat and Depth-Anything download targets to `data/downloads/models/`, exported those paths from `scripts/method.sh`, and patched the method to fail fast if the files are missing instead of attempting internet downloads during compute jobs.
- Removed tracked `jobs/` artifacts; `.gitignore` already keeps future scheduler output out of git.
- Verified `scripts/download.sh` URLs with `curl -I -L --max-time 15`; all required public sources returned 200 responses.
- Ran shell syntax checks, `bash scripts/evaluate.sh`, and `python validate.py --compare` successfully after the cleanup.

## Final Judgment

The workspace is ready to serve as a research gym. Improve-mode agents can build from the official method and existing artifacts; from-scratch agents get a method-agnostic problem/evaluation definition and reusable scoring scripts. The main limitation is coverage: the gym validates the core claim on three MipNeRF360 scenes, but it does not exercise the paper's large-scale anchor behavior or broader dataset matrix.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: high
- Key limitation: MipNeRF360 core-claim coverage only; large-scale and ablation claims are not scored.

## Hardening Update (2026-12-11)

The red-team audit (`REDTEAM.md`) found that the judgment above was too optimistic about the scoring:

- the held-out ground truth and COLMAP poses were in the method's input data;
- scored numbers were self-reported.

The protocol and evaluators were rebuilt (`HARDENING.md`):

- the method is unchanged apart from a query-rendering mode;
- the reference reproduces at 25.45 / 0.815 / 0.295 on the hidden test (paper 24.31 / 0.775 / 0.300);
- all major shortcuts now score below the reference.

- Milestone: core_claim_plus
- Ready for gym use: yes
