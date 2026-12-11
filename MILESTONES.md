# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-12-11] - core_claim_plus (hardening)
- Rebuilt the task protocol so the held-out views are hidden:
  - the method gets only the input frames plus camera queries relative to input frames;
  - the hidden-test ground truth lives only in `eval/test/gt/`;
  - no COLMAP poses are shipped.
- The evaluator recomputes PSNR / SSIM / LPIPS-VGG from the rendered PNGs alone. Failures get worst values, and near-copies of the target fail the method.
- Reference re-run (hidden test): 25.45 / 0.815 / 0.295; paper 24.31 / 0.775 / 0.300.
- The paper's fine-tuning beats every seed of the reference (+1.9 to +2.3 dB paired). All major red-team shortcuts now score below the reference. See `HARDENING.md`.

### [2026-06-04 20:49] - core_claim_plus
- Completed final verification cleanup without changing the achieved milestone.
- Fixed fresh-clone portability issues in download/model-weight paths and standalone evaluation defaults.
- Confirmed shell syntax checks, `bash scripts/evaluate.sh`, and `python validate.py --compare` pass.

### [2026-06-04 20:44] - core_claim_plus
- Re-ran `python validate.py --compare`; all scoring and structure checks pass.
- Confirmed no additional low-risk secondary experiment is warranted within the remaining packaged state.
- Staged cleanup of tracked generated trajectory artifacts; the reusable gym remains at `core_claim_plus`.

### [2026-06-04 20:41] - core_claim_plus
- Completed final verification of the gym package.
- Confirmed `python validate.py --compare` passes, download URLs resolve, and the active reference values match the paper's MipNeRF360 table.
- Cleaned method-agnostic documentation and scoring guidance for future improve/from-scratch agents.

### [2026-06-04 20:38] - core_claim_plus
- Audited the packaged reproduction with subagents; validation still passes and the implementation is the official on-the-fly NVS method.
- Updated `scripts/run.sh` to execute the full three-scene reproduction script for the next scheduler job instead of only evaluating existing checkpoints.
- Untracked generated job, trajectory, CuPy, and CUDA cache artifacts so they no longer ship as repository content.

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

## Stop Justification
- Completed at milestone `core_claim_plus`.
