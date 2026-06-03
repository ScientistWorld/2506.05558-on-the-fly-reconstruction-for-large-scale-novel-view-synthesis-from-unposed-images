# Reproduction Milestones

**Current: core_claim_plus**

<!-- Milestone levels (update "Current" above as you progress):
  none             — just started, no meaningful progress yet
  method_runs      — the paper's method executes end-to-end without errors
  core_claim       — minimum experiment supports the paper's central claim
  core_claim_plus  — core claim reproduced on additional settings
  secondary_claims — secondary results or contributions reproduced
  majority         — more than half of reported results reproduced
  near_complete    — most results reproduced, only minor gaps remain
  full             — all reported results reproduced
-->

## Progress Log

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

## Stop Justification
- Stopping at `core_claim_plus`: the official method is packaged and validated on two MipNeRF360 scenes. Higher milestones would require broader dataset coverage or ablations beyond the current budget target.
