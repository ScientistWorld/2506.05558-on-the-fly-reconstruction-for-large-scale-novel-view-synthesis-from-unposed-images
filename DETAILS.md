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

Reconstruct a static scene for novel-view synthesis from a time-ordered sequence of photographs, without being given any camera poses or intrinsics.

## Research Question

How accurately can views that were never captured as input be rendered, when the cameras of the input sequence must themselves be recovered from the images?

## Why It Matters

Captures are usually ordered photo or video streams without calibrated trajectories. Offline structure-from-motion followed by radiance-field optimization takes minutes to hours after capture ends; a method that recovers cameras and a renderable scene directly from the incoming ordered images makes reconstruction usable immediately.

## Setting

- Input: three MipNeRF360 scenes (garden, counter, bonsai), each an ordered sequence of photographs at about 1-1.5 Mpx. Every 8th frame of each sequence has been removed from the input; those removed frames are the held-out views.
- No camera poses, intrinsics or structure-from-motion outputs are provided, and none may be used.
- For each held-out view the method is told where its camera is, relative to an adjacent input frame (see `briefing/evaluation.md`), and must render that view.

## Success Criteria

High PSNR and SSIM and low LPIPS on the held-out views, obtained from the unposed input images alone.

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

## Inputs a method gets

- `data/downloads/MipNeRF360/<scene>/images/`: the ordered input frames (sorted file name = capture order), 7 of every 8 frames of the original sequence. No poses.
- `data/queries/<scene>.json`: one query per held-out frame (every frame whose index in the full sorted sequence is a multiple of 8). Each query gives
  - `name`: the view to render;
  - `anchor`: an adjacent input frame;
  - `scale_pair`: two adjacent input frames whose camera-centre distance is the unit of `t_rel`;
  - `R_rel`, `t_rel`: the held-out camera relative to the anchor camera, from the dataset's offline reconstruction (pseudo ground truth). With world-to-camera rotations and OpenCV axes (x right, y down, z forward), and the method's own estimates for the anchor (rotation `R_a`, centre `c_a`) and `s = |c(scale_pair[0]) - c(scale_pair[1])|`:
    `R_h = R_rel @ R_a`, `c_h = c_a + R_a^T @ (s * t_rel)`.
  - `image_size`: the render size `[width, height]` (garden 1297x840, counter and bonsai 1500x1000). Input frames larger than 1.5 Mpx are compared after an area-averaging resize to this size.
  Intrinsics are not given; render with the camera model the method estimated.
- `data/downloads/MipNeRF360_val/<scene>/`: the original frames of half of the held-out views (the validation / train slice). They are for scoring only and must not be used as reconstruction input.

## What a method must write

`checkpoints/<method>/<scene>/test_images/<name>.png` for every query of every scene: 8-bit RGB, exactly `image_size`. Every directory directly under `checkpoints/` that contains a scene folder is scored as one method. Nothing else a method writes (metadata, manifests, logs, its own metrics) is read.

## Metrics

Per view, after an optional bounded alignment of the render to the target (a projective warp that moves no border point by more than 1.5% of the image width, kept only if it lowers the error; it absorbs sub-degree camera offsets, it cannot add content):

- PSNR (dB, higher is better): primary metric.
- SSIM (11x11 Gaussian window, sigma 1.5; higher is better).
- LPIPS (VGG; lower is better).

Each metric is averaged over the views of a scene, then over the three scenes; that 3-scene mean is the score.

## Failure rules

- A missing, unreadable, non-RGB or wrongly sized render scores PSNR 0, SSIM 0, LPIPS 1 for that view; a missing scene scores that on all its views.
- A render that is a near-copy of its target (PSNR >= 40 dB) fails the whole method: every metric gets its worst value.
- If no method directory exists, a `missing_output` entry with worst values is written.

## Slices

- Train slice (`bash scripts/evaluate_train.sh`, writes `scoring/scores_train.json`): the held-out views whose rank among the held-out frames is even, ground truth in `data/downloads/MipNeRF360_val/`.
- Hidden test (`bash scripts/evaluate_test.sh`, writes `scoring/scores_test.json`): the other half (odd rank: 12 garden, 15 counter, 18 bonsai views), whose ground truth is not in this workspace. Same procedure and code path as the train slice. Only `scoring/scores_test.json` from the hidden run is ranked.
- `bash scripts/evaluate.sh [output root]` runs the train-slice evaluator and writes `scoring/scores.json`.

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

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 31m | **GPU**: 1.3h
- **Jobs**: 4 total (4 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
