# Progress

## What Works

- The paper's official code is in `method/on-the-fly-nvs`. It loads XFeat and Depth-Anything-V2 from local weights, so compute nodes need no internet.
- `scripts/download.sh` fetches the paper's MipNeRF360 package and splits it with `data/prepare/split_holdout.py`:
  - input frames (every 8th removed) go to `data/downloads/MipNeRF360/<scene>/images`;
  - the visible validation half of the held-out frames goes to `data/downloads/MipNeRF360_val/`.
  - The hidden-test half lives only in `eval/test/gt/`. No COLMAP `sparse/` is shipped.
- `data/queries/<scene>.json` gives each held-out camera relative to a neighbouring input frame. `scripts/method.sh` runs the method with `--queries`, which renders `checkpoints/<method>/<scene>/test_images/<name>.png`.
- `scripts/reproduce.sh` (called by `scripts/run.sh`) does the full pipeline:
  - runs garden, counter and bonsai;
  - writes `scoring/scores_train.json` and `scoring/scores.json` (visible slice);
  - writes `scoring/scores_test.json` (hidden slice);
  - runs `validate.py --compare`.
- `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` take no arguments. They recompute PSNR / SSIM / LPIPS-VGG from the PNGs of every method under `checkpoints/`.
- `scripts/baseline.sh` writes the constant-colour and nearest-input-frame baselines.

## Results

- Current milestone: `core_claim_plus`.
- Reference (hidden test, 3-scene mean): PSNR 25.45, SSIM 0.815, LPIPS 0.295. Visible train slice: 25.03 / 0.797 / 0.304.
- Per scene (hidden test):

  | Scene | PSNR | SSIM | LPIPS |
  |---|---|---|---|
  | garden | 24.94 | 0.730 | 0.268 |
  | counter | 24.78 | 0.837 | 0.329 |
  | bonsai | 26.64 | 0.879 | 0.289 |

- The paper's fine-tuning (25 epochs, 3 seeds) gives 27.27 mean PSNR, vs the paper's 26.51. Paired gain over the on-the-fly result: +1.86 to +2.28 dB.
- Paper, MipNeRF360 unposed: Ours 24.31 / 0.775 / 0.300; Photo-SLAM 16.54; MonoGS 14.46.
- Trivial baselines: constant 13.23 dB, nearest input frame 14.37 dB.
- Full before/after numbers are in `HARDENING.md`.

## Remaining

- Higher milestones would require additional datasets (TUM, large-scale scenes) or reproducing the paper's ablations.
- The paper's speed claim is not scored: scores must not depend on wall-clock time.

## Issues

- Hardening (2026-12-11): the red-team audit (`REDTEAM.md`) showed the old protocol let a method copy held-out ground truth, use shipped COLMAP poses, and self-report scored numbers. The protocol and evaluator were rebuilt; see `HARDENING.md`.

- Final verification found method labels, paper numbers, and template text in method-agnostic scoring/briefing documents. These files were rewritten to describe only the benchmark task, evaluation contract, constraints, and allowed research direction.
- Final verification adjusted auxiliary metric coefficients so PSNR/SSIM/LPIPS and the unposed-input guardrail drive scoring more than diagnostic metadata or shortcut-catcher MAE metrics.
- Continued-work audit found tracked generated job logs, trajectory files, CuPy kernels, and CUDA compute caches. They are now removed from the git index and explicitly ignored.
- `README.md`, `manifest.json`, and `protocol.md` are mounted as read-only `/dev/null` devices in this execution environment. `README.md` and `manifest.json` are marked skip-worktree locally so git status/diff can ignore the mount artifact; no repository content was changed for those files.
- Continued-work audit found `scripts/reproduce.sh` was calling `scripts/download.sh`; it now checks for required artifacts and instructs users to run downloads on an internet-enabled node before compute submission.
- Shared model storage is read-only in this environment, so pretrained checkpoints are stored in the workspace and fetched by `scripts/download.sh`.
- The first environment setup attempt failed after PyTorch/xFormers/CuPy installed because `setup.sh` used `/home/user/method/on-the-fly-nvs`; setup runs from the scheduler's host workspace path, not the later job mount. Fixed by resolving the method checkout relative to `environment/setup.sh`.
- The second environment setup attempt reached the repository requirements but failed while building local CUDA extensions under uv build isolation; those packages import `torch` from `setup.py`. Fixed by installing the repository requirements with `--no-build-isolation` after torch is installed.
- The third environment setup attempt reached `graphdecoviewer` and failed because that first-party submodule uses the `hatchling` build backend without declaring it for the non-isolated build. Fixed by installing `hatchling` before repository requirements.
- The fourth environment setup attempt reached `imgui-bundle`, a transitive interactive-viewer dependency of `graphdecoviewer`, and failed on another undeclared build backend. The reproduction runs headless with `--viewer_mode none`, so `train.py` now imports viewer modules lazily and `setup.sh` installs only headless method dependencies plus the core rasterization/SSIM/KNN extensions.
- The fifth environment setup attempt reached PyTorch CUDA extension compilation and failed because no GPU was visible during setup, leaving PyTorch unable to infer CUDA architectures. Fixed by setting `TORCH_CUDA_ARCH_LIST` explicitly and bounding `MAX_JOBS`.
- Job `57cdb7ed-07b` reached method startup on GPU and failed while CuPy JIT-compiled the paper's RANSAC CUDA kernel. CuPy 14's bundled CUDA C++ headers require C++17, while the official code requested C++14. Fixed both CuPy raw modules (`ransac.py` and `guided_mvs.py`) to compile with C++17.
- Job `ec5cfce9-f7f` progressed further: the method compiled the feature extractor, began reconstruction, created seven keyframes, and reached the first Gaussian optimization loop. It failed in `fused_ssim` with "no kernel image is available for execution on the device", meaning the setup-built CUDA extensions did not include the assigned GPU architecture. Fixed by adding Pascal architectures to `TORCH_CUDA_ARCH_LIST`, forcing local extension reinstall/rebuilds, and cleaning stale template commands from `scripts/run.sh`.
- Job `3e9da387-88e` ran on NVIDIA H200 GPUs (compute capability 9.0) and failed at the same `fused_ssim` kernel launch, indicating the prior setup likely reused cached local extension wheels instead of recompiling with the updated architecture list. Fixed by adding `--no-cache` to the local CUDA extension install command so setup must rebuild them.
- Job `5d9a30bb-e15` rebuilt setup but still failed at `fused_ssim` on NVIDIA H100 (compute capability 9.0). Inspection showed `submodules/fused-ssim/setup.py` ignores `TORCH_CUDA_ARCH_LIST` and hardcodes fallback architectures only through `sm_89`. Fixed the first-party setup script to honor `TORCH_CUDA_ARCH_LIST` and include `sm_90`/PTX fallback flags.
- Job `f61d4719-793` still failed at the same `fused_ssim` kernel launch on NVIDIA H200, which indicates the previous source patch did not force the scheduler environment overlay to rebuild the already installed extension. Updated `environment/setup.sh` to uninstall and reinstall the local CUDA extensions on the next setup pass, and removed stale template text from `scripts/method.sh`.
- Job `cabbbc54-398` succeeded after the forced extension rebuild. The evaluator now merges new results into `scores.json` so additional scenes can be added without overwriting the completed garden run.
- Job `c8b4ae52-e72` completed the additional `counter` scene but exited with code 1 because `validate.py --compare` rejected the new method label before it was listed in `reference.json`. The scoring reference now includes `ours_counter` as a scene-specific reproduction label compared against the paper's reported MipNeRF360 average, since the paper does not publish per-scene Table 1 values.

## Deviations from Paper

<!-- Do not edit this section unless you deviated from the paper's original setup.
     For each deviation, document: what the paper used, what you substituted, and why.

     ACCEPTABLE deviations (data/resource/scale substitutions — milestones still valid):
       - Replaced a proprietary dataset with a public one
       - Used a smaller model of the same architecture
       - Scaled down training (fewer epochs, smaller batch)
       - Used a different library for the same algorithm

     UNACCEPTABLE deviations (algorithm substitutions — milestones above 'none' are void):
       - Replaced the paper's algorithm with a fundamentally different one
       - Wrote a generic model trained to approximate the method's outputs
         instead of implementing the method's computational steps

     The test: could someone reading your code identify which algorithm from
     the paper you implemented? If not, you replaced the method. -->

- The reproduced runs target three of the paper's MipNeRF360 scenes (`garden`, `counter`, `bonsai`) rather than every dataset and ablation in the paper.
- The method implementation is the official released code. Patches:
  - local checkpoint loading instead of runtime internet downloads;
  - a `--seed` option;
  - a `--queries` mode that renders held-out cameras given relative to input frames.
- Held-out views are scored differently from the paper. The paper registers each held-out frame and refines its pose photometrically against that frame before rendering, which requires the ground truth. Here the method never sees held-out frames, and the evaluator applies a bounded small homography registration instead (`HARDENING.md`).
- Only the hidden half of the held-out views is used for the test score; the other half is the visible train slice.
