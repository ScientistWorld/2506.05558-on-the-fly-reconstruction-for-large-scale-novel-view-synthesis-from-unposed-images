# Overview

- **Paper ID:** 2506.05558
- **Title:** On-the-fly Reconstruction for Large-Scale Novel View Synthesis from Unposed Images
- **Domain:** Computer Vision / Novel View Synthesis
- **TL;DR:** The paper reconstructs Gaussian scene representations from ordered unposed image streams by estimating poses, sampling primitives, and optimizing the scene online.

## Short Summary

The paper targets novel-view synthesis when input images are ordered but camera poses are unavailable. It combines fast feature-based pose initialization, direct image-driven Gaussian sampling, monocular-depth-guided initialization, joint pose/scene optimization, and scalable anchors. The reported results show a large quality gap over online pose-free baselines while remaining much faster than offline SfM plus 3DGS workflows.

## Key Results

- On MipNeRF360, the paper reports PSNR 24.31, SSIM 0.775, and LPIPS 0.300 from unposed input images.
- On TUM, it reports PSNR 23.02, SSIM 0.821, and LPIPS 0.250.
- Anchor management reduces peak Gaussian count on Forest2 while improving image metrics.

---

# Problem Definition

Reconstruct a scene for novel-view synthesis from a time-ordered image sequence of a static environment.

## Research Question

Can a system produce accurate held-out novel views when camera poses are not supplied as input?

## Why It Matters

Many practical captures are videos or image streams without reliable calibrated trajectories. A useful method should turn these sequences into renderable 3D scenes without requiring a slow offline structure-from-motion preprocessing stage.

## Success Criteria

A successful solution renders held-out views with high PSNR and SSIM, low LPIPS, and does so while preserving the unposed-input constraint.

---

# Paper's Method

## Key Contribution

The paper introduces an on-the-fly reconstruction pipeline for large-scale novel-view synthesis from ordered unposed images.

## Approach

The method estimates initial poses using XFeat features, robust matching, bootstrapping mini bundle adjustment, and incremental mini bundle adjustment from recently registered frames.

It initializes Gaussian primitives directly from images. Pixel sampling probability is driven by Laplacian-of-Gaussian structure and reduced where current rendered structure already explains the image. Primitive scale is initialized from the expected nearest-neighbor distance under a 2D Poisson process and lifted to 3D using aligned monocular depth.

Depth-Anything-V2 predictions are aligned to triangulated sparse matches and refined with guided matching. The system then jointly optimizes camera poses and Gaussian parameters for a small number of iterations per keyframe. For long scenes, it maintains scalable anchors by merging small active primitives and offloading older anchors.

## Main Claims

The primary claim is that this pipeline produces strong novel-view quality directly from unposed ordered images at much lower processing cost than offline SfM plus 3DGS pipelines. Secondary claims include improved scalability through anchors, better primitive initialization through direct sampling, and improved pose quality from joint pose and Gaussian optimization.

---

# Evaluation

## Task

Novel-view synthesis from ordered image sequences with no camera poses supplied. A method gets, per scene, the
ordered input frames (every 8th frame of the original sequence removed) and a list of camera queries
(`data/queries/<scene>.json`) that give each removed frame's pose relative to an input frame, with the
translation in units of the distance between two named input frames. It writes one PNG per query at a fixed
size to `checkpoints/<method>/<scene>/test_images/<name>.png`. Nothing else the method writes is read.

## Metrics

PSNR (primary, higher is better), SSIM (higher is better) and LPIPS-VGG (lower is better), computed by the
evaluator from the PNGs against ground truth it owns, after a bounded small homography registration
(at most 1.5% of the image width at the border; kept only if it lowers the error). Mean over views per scene,
then over the three scenes. Missing, unreadable or wrongly sized renders get the worst value (PSNR 0, SSIM 0,
LPIPS 1); a render within 40 dB of its target fails the whole method.

## Protocol

Scenes `garden`, `counter`, `bonsai` from the paper's MipNeRF360 package. The removed frames are split by
alternation into a visible validation slice (ground truth under `data/downloads/MipNeRF360_val/`,
`scripts/evaluate_train.sh` -> `scoring/scores_train.json`) and a hidden test slice whose ground truth lives
only in `eval/test/gt/` (`scripts/evaluate_test.sh` -> `scoring/scores_test.json`). Both scripts take no
arguments and score every method directory under `checkpoints/`. See `HARDENING.md` for why the protocol
changed from the original "methods write their own held-out renders and metadata" form.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 34m | **GPU**: 0.2h
- **Jobs**: 7 total (1 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-03 00:00] - none
- Read the paper and identified the core unposed on-the-fly NVS claim.
- Cloned the official implementation and patched runtime XFeat loading for offline compute nodes.
- Downloaded the official MipNeRF360 archive plus XFeat and Depth-Anything-V2 checkpoints.
- Prepared scripts and scoring for the first GPU reproduction run.

### [2026-06-03 07:43] - none
- Environment setup failed before job submission because `setup.sh` hardcoded the compute mount path `/home/user`.
- Patched `setup.sh` to locate the method checkout relative to the script path used by the scheduler.
- Reference scoring validation still passes.

### [2026-06-03 07:49] - none
- Environment setup reached the official repository's local extension builds.
- Fixed uv build isolation so first-party extension packages can import the already installed `torch` dependency during setup.

### [2026-06-03 07:56] - none
- Environment setup reached the `graphdecoviewer` submodule build.
- Added the missing `hatchling` build backend dependency to `setup.sh`.

### [2026-06-03 08:02] - none
- Environment setup reached the interactive-viewer dependency chain and failed in `imgui-bundle`.
- Patched the training entrypoint to lazy-import viewer modules and changed setup to install the headless dependencies required by the paper method run.

### [2026-06-03 08:09] - none
- Environment setup reached compilation of the paper method's CUDA extensions.
- Added an explicit CUDA architecture list for setup-time extension builds where no GPU is visible.

### [2026-06-03 08:24] - none
- First compute job reached method startup and attempted CuPy JIT compilation of the paper's RANSAC kernel.
- Runtime failed because CuPy 14 requires C++17 for raw kernels; patched both CuPy raw modules to compile as C++17.

### [2026-06-03 08:28] - none
- Second compute job reached the paper method's reconstruction loop, added keyframes, and entered Gaussian optimization.
- Runtime failed in the setup-built `fused_ssim` CUDA extension due a missing GPU architecture image; patched setup to rebuild local extensions for a broader architecture list.

### [2026-06-03 08:45] - none
- Third compute job confirmed the assigned GPU architecture is H200 / compute capability 9.0.
- The same `fused_ssim` kernel-image error persisted, so setup now disables uv cache for local CUDA extension builds to prevent stale wheel reuse.

### [2026-06-03 08:57] - none
- Fourth compute job rebuilt setup but still failed at `fused_ssim` on H100 / compute capability 9.0.
- Found and patched `fused-ssim`'s custom setup script, which ignored `TORCH_CUDA_ARCH_LIST` and omitted `sm_90` from fallback builds.

### [2026-06-03 09:01] - none
- Fifth compute job still used a `fused_ssim` binary without a kernel image for H200 / compute capability 9.0.
- Updated setup to uninstall and rebuild the method's local CUDA extensions so the patched `fused-ssim` setup script is applied in the environment overlay.

### [2026-06-03 09:18] - core_claim
- Job `cabbbc54-398` completed the official on-the-fly reconstruction pipeline on the MipNeRF360 `garden` scene.
- The reproduced run achieved 23.33 PSNR, 0.640 SSIM, and 0.297 LPIPS without precomputed poses, beating the paper's unposed MipNeRF360 baselines on the core image-quality metrics.
- Prepared a follow-up run on the MipNeRF360 `counter` scene to test the same claim on an additional setting.

### [2026-06-03 09:23] - core_claim_plus
- Job `c8b4ae52-e72` completed the official on-the-fly reconstruction pipeline on the MipNeRF360 `counter` scene.
- The reproduced counter run achieved 25.51 PSNR, 0.859 SSIM, and 0.236 LPIPS without precomputed poses.
- The scoring schema now records both the garden and counter scene runs, so the core unposed reconstruction claim is reproduced on more than one official setting.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 8 total (2 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-03 09:25] - core_claim_plus
- Official on-the-fly NVS method completed end-to-end on two MipNeRF360 scenes from ordered unposed images.
- Reproduced MipNeRF360 `garden`: PSNR 23.33, SSIM 0.640, LPIPS 0.297, no precomputed poses.
- Reproduced MipNeRF360 `counter`: PSNR 25.51, SSIM 0.859, LPIPS 0.236, no precomputed poses.
- `python validate.py --compare` passes and confirms evaluator separation.

### [2026-06-03 09:40] - core_claim_plus
- Audited the previous implementation and confirmed it uses the official paper method rather than a surrogate.
- Queued the same official method on MipNeRF360 `bonsai` to extend coverage of the packaged MipNeRF360 benchmark.

### [2026-06-03 09:55] - core_claim_plus
- Job `77cd88d4-fa4` completed MipNeRF360 `bonsai` with PSNR 26.18, SSIM 0.880, LPIPS 0.226, no precomputed poses.
- Added a three-scene MipNeRF360 average score from the reproduced `garden`, `counter`, and `bonsai` artifacts.
- `python validate.py --compare` passes with all three scene scores and the aggregate score.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 7m | **GPU**: 0.0h
- **Jobs**: 8 total (2 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 8 total (2 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 8 total (2 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 9 total (3 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 9 total (3 completed, 6 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 20:14] - core_claim_plus
- Audited the continued workspace and verified the implementation uses the paper's official on-the-fly reconstruction pipeline rather than a surrogate.
- Re-ran `python validate.py --compare`; the three-scene MipNeRF360 reproduction remains valid and numerically plausible.
- Hardened `scripts/reproduce.sh` so compute-node runs fail fast when required downloaded data or model weights are missing instead of attempting internet downloads.

### [2026-06-04 20:09] - core_claim_plus
- Verified the official on-the-fly NVS method has completed end-to-end on three MipNeRF360 scenes: garden, counter, and bonsai.
- `scoring/scores.json` contains scene-level results plus `ours_3scene_avg`, all with `requires_precomputed_poses: 0`.
- `python validate.py --compare` passes, including evaluation/method separation checks.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 9 total (3 completed, 6 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 14m | **GPU**: 2.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
