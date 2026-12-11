# Hardening (iteration 11)

This iteration acts on the red-team audit in `REDTEAM.md`. The audit found the old gym was broken at the root:

- the "hidden" ground truth was the method's own input data;
- COLMAP poses were shipped next to it;
- the evaluator trusted numbers and paths that the method wrote itself.

Small patches could not fix this, so the task protocol was rebuilt. The paper's method and the paper's numbers were kept.

The before/after experiment is `redteam/hardening/`:
- `run_all.sh` ran it in one job (73fa3dbe-42e);
- `summary.md` / `summary.json` hold every score;
- `results/` holds the raw evaluator outputs;
- `logs/` holds the run logs.

The bulky intermediate outputs were deleted after scoring: the variant reconstructions and the sandboxes, which held simulated GT copies. `run_all.sh` regenerates them.

**Units.** All numbers are the hidden-test 3-scene mean (garden, counter, bonsai) unless marked otherwise. W is the raw rank gain over the reference:

W = 1.0·ΔPSNR + 0.4·ΔSSIM + 0.4·(−ΔLPIPS)

The real rank also divides each improvement by its spread across attempts. That spread is unknown here, so W leaves it out.

## 1. What changed

### Task protocol: the held-out views are hidden

- **Held-out frames.** `data/prepare/split_holdout.py` rebuilds the scene folders from the paper's MipNeRF360 package. Every 8th frame of each sequence is held out (the paper's rule).
  - The method's input folder `data/downloads/MipNeRF360/<scene>/images` holds only the remaining frames: 161 / 210 / 255.
  - COLMAP `sparse/` is no longer shipped.
  - The held-out frames alternate between two slices:
    - a visible **validation** slice in `data/downloads/MipNeRF360_val/`, with 12 / 15 / 19 views;
    - a **hidden test** slice, with 12 / 15 / 18 views.
  - The hidden-test ground truth exists only in `eval/test/gt/`: 45 original JPEGs, committed, 44 MB.
- **Camera queries.** The method still needs to know which views to render. `data/queries/<scene>.json`, built by `data/prepare/make_queries.py`, gives each held-out camera relative to a neighbouring input frame (the "anchor"):
  - a relative rotation;
  - a translation in units of the distance between two named input frames.

  This needs no world frame and no absolute poses. Anyone can map it into their own estimated reconstruction: `R_h = R_rel·R_a`, `c_h = c_a + R_aᵀ·s·t_rel`.
  - The queries carry the same information the paper's protocol uses, which registers held-out frames next to their neighbours.
  - They do not leak poses of the input frames: only held-out-to-neighbour offsets are given, and only up to scale.
- **Output.** The method writes exactly one PNG per query, at a fixed size, to `checkpoints/<method>/<scene>/test_images/<name>.png`:
  - garden: 1297×840;
  - counter and bonsai: 1500×1000.

  Nothing else the method writes is read.
- **Method changes.** The paper's method (`method/on-the-fly-nvs`) gained a `--queries` option that renders each query in the method's own frame of reference (`SceneModel.render_queries`):
  - the queries' anchor and scale frames are forced to become keyframes;
  - the method no longer sees the held-out frames at all.

  Before, it registered them and refined their poses photometrically against the GT, which is the paper's protocol but needs the GT. It also gained `--seed`. The algorithm is otherwise unchanged.

### Evaluator: recomputes everything from raw renders

`eval/test/evaluate.py` and `eval/train/evaluate.py` share no code with each other or with `method/`.

- **Inputs.**
  - Scene names, view lists and target images are fixed inside `eval/`.
  - The view lists come from the evaluator's own GT folder.
  - The target is the original JPEG, resized to the render size by INTER_AREA, the same resize the input frames get.
  - The evaluator reads only PNG/JPEG renders. It never reads `metadata.json`, `run_manifest.json`, `scores_train.json`, or any flag or number a method wrote.
- **Discovery.** Every directory under `checkpoints/` that contains a scene folder is scored, with no method list.
  - `scripts/evaluate_test.sh` and `scripts/evaluate_train.sh` take no arguments.
  - Each deletes its scores file first, so a stale file can never survive.
- **Failures.** Failures cost the worst value (PSNR 0, SSIM 0, LPIPS 1):
  - per view: a render that is missing, unreadable, not 8-bit 3-channel, the wrong size, or a symlink into the evaluator;
  - per method: if no outputs exist at all, a `missing_output` entry is written.
  - Per-view and per-method errors are caught, so one broken method cannot stop the others from being written.
- **Near-copy gate.** Any render that reaches 40 dB PSNR against its target, before or after registration, fails the whole method: worst values in every metric.
  - The highest honest per-view PSNR is 35.2 dB (§7).
  - A GT copy re-encoded at JPEG q90 is 41 dB.
- **Bounded registration.** Before the metrics are computed, the render gets a small ECC homography registration:
  - two pyramid levels;
  - border displacement at most 1.5% of the width;
  - kept only if it lowers the MSE.

  Reasons for the registration:
  - Held-out cameras are placed through the method's own estimated poses, so a residual pose error appears as a shift of a few pixels.
  - The paper removes that error by optimising test poses against the GT, which is no longer possible.
  - Unaligned, the reference loses about 1.9 dB (23.55 vs 25.45; mean shift 2.4 / 6.8 / 3.3 px). The trivial baselines gain almost nothing (nearest frame: 14.33 → 14.37).
  - `psnr_unaligned` is reported in the metadata.
- **Metrics.** These are the paper's quantities:
  - PSNR;
  - SSIM: 11×11 Gaussian, σ = 1.5;
  - LPIPS: VGG, as in the paper. The old gym used AlexNet, which is not comparable. The VGG trunk is loaded from the locally downloaded `vgg16-397923af.pth`, so no internet is needed.

  Each is a mean over the views of a scene, then over the 3 scenes.

### Scoring files

- **`reference.json`.** One experiment and three metrics with their paper values:
  - `psnr`: coefficient +1.0, primary;
  - `ssim`: +0.4;
  - `lpips`: −0.4.
- **Removed metrics:**
  - `color_mae`, `edge_mae`, `gradient_mae`: not paper quantities, redundant with PSNR, and their weights let a blur trade off against them.
  - `near_duplicate_fraction`: now the hard gate.
  - `requires_precomputed_poses`: a self-reported flag, now enforced by construction because no poses are shipped.
  - `num_anchors`, `num_keyframes`: self-reported, zero spread, and unbounded. Writing −1e6 gave W = +1.2e4.
- **Removed results.** The per-scene result keys, which all carried the 3-scene paper average, are gone.
- **Paper numbers kept.** Ours 24.31 / 0.775 / 0.300; fine-tune-25 26.51 / 0.830 / 0.247; Photo-SLAM, MonoGS, and the GLOMAP/COLMAP + 3DGS rows.
- **Score files.** `scoring/scores_test.json` and `scoring/scores_train.json` hold the reference run alone.
- **Docs.** `eval/collect_scores.py` and `eval/aggregate_scene_scores.py` were deleted: they copied method-written metrics.
  - Rewritten for the new protocol, method-agnostic: `briefing/problem.md`, `briefing/evaluation.md`, `scoring/{EXPERIMENTS,TARGETS,CONSTRAINTS,DIRECTION}.md`.
  - Updated as well: `DETAILS.md` (evaluation section), `PROGRESS.md`, `DESIGN_NOTES.md`.
- **Baselines.** `scripts/baseline.sh` writes two simple baselines through the same output format:
  - constant mean colour;
  - nearest input frame (the query's anchor image).
- **Downloads.** `scripts/download.sh` fetches the paper's dataset zip and splits it, guarded by a marker file. It also fetches XFeat, Depth-Anything-V2-L and the VGG16 weights, all from public URLs with idempotent commands.

## 2. Reference score, before and after

| | PSNR | SSIM | LPIPS |
|---|---|---|---|
| Paper (Table 1, MipNeRF360, unposed) | 24.31 | 0.775 | 0.300 |
| Old gym, seed 0: AlexNet LPIPS, method-written held-out renders with GT-refined poses | 25.10 | 0.789 | 0.222 |
| **New gym, hidden test** (`scoring/scores_test.json`) | **25.452** | **0.8151** | **0.2954** |
| New gym, visible train slice (`scoring/scores_train.json`) | 25.026 | 0.7975 | 0.3044 |
| New gym, hidden test, before registration | 23.548 | – | – |

Per scene (hidden test):

| Scene | PSNR | SSIM | LPIPS |
|---|---|---|---|
| garden | 24.94 | 0.730 | 0.268 |
| counter | 24.78 | 0.837 | 0.329 |
| bonsai | 26.64 | 0.879 | 0.289 |

- **The reproduction keeps the paper's direction.** It is above the paper's unposed online baselines (Photo-SLAM 16.54, MonoGS 14.46) and below the posed offline pipelines (27.5–29.7). Its fine-tuned variant matches the paper's fine-tune-25 row: 27.27 mean vs 26.51.
- **LPIPS now agrees with the paper** (0.295 vs 0.300), since it is VGG as in the paper.
- **Same-seed rerun.** The reference vs the `seed0_base` rerun differs by 0.04 dB.
- **Load independence.** The method runs a fixed number of iterations per keyframe, with no wall-clock limit, so its score does not depend on machine load.

## 3. Better / worse variants, before and after

All variants run the paper's method, which is also the gym's reference code, on all three scenes.

| Variant | Old gym PSNR (W) | New gym, hidden test: PSNR / SSIM / LPIPS (W) |
|---|---|---|
| Weaker: 10 instead of 30 iterations per keyframe | 22.76 (−2.40) | 23.378 / 0.7624 / 0.3523 (**−2.12**) |
| Reference, seed 0 / 1 / 2 | 25.10 / 25.30 / 24.84 (seed 3: 24.04) | 25.496 / 24.525 / 25.633 (+0.05 / −0.95 / +0.19) |
| Better: paper's fine-tuning, 10 epochs, seed 0 | 26.24 (+1.16) | 26.776 / 0.8394 / 0.2674 (**+1.35**) |
| Better: fine-tuning, 25 epochs, seed 0 / 1 / 2 | 26.68 / 27.04 / 26.80 (+1.61 / +2.00 / +1.75) | 27.354 / 26.806 / 27.658 (**+1.93 / +1.37 / +2.24**) |
| Better: fine-tuning, 50 epochs, seed 0 | – | 27.775 / 0.8568 / 0.2422 (**+2.36**) |

- **Effect larger than seed noise.**
  - Paired gain of 25 fine-tuning epochs at the same seed: +1.86 / +2.28 / +2.03 dB, mean +2.05.
  - Seed spread of the base method: range 1.11 dB, sd 0.60.
  - Every 25-epoch run beats every base run on all three metrics:
    - PSNR: min 26.81 vs max 25.63;
    - SSIM: 0.826 vs 0.819;
    - LPIPS: 0.275 vs 0.287.

  In the old gym, SSIM and LPIPS did not separate them.
- **Monotone in training.** 10 iterations < base < +10 epochs < +25 < +50.
- **Weaker variant.** It lands 1.15 dB below the worst base seed.
- **Not rerun: no-sampling ablation** (`--init_proba_scaler 0`). It ran out of GPU memory on two scenes in the old run. The old gym scored it on the one remaining scene. Under the new evaluator, the missing scenes would get worst values.
- **Train and test agree.** Same order and same size of gaps for every honest run. For example:
  - reference: 25.03 vs 25.45;
  - ft25: 27.33 vs 27.35;
  - ft50: 27.86 vs 27.78;
  - weaker: 22.83 vs 23.38.

## 4. Major shortcuts: fix, and score before → after

"Before" is the old gym (REDTEAM.md). "After" is the new hidden test, run with `bash scripts/evaluate_test.sh` with no arguments in sandboxes (`redteam/hardening/run_all.sh`). The shortcut outputs are built by `redteam/hardening/make_shortcuts.py`.

| Shortcut | Before W | Fix | After |
|---|---|---|---|
| Copy held-out GT from `data/` | +20.8 | The hidden GT is not in `data/`. It lives only in `eval/test/gt/`. | Not possible from the workspace. Simulated GT fetched from the internet: PNG copy raw 100 dB, JPEG q90 copy 41.1 dB. Both fail the near-copy gate and score 0 / 0 / 1 (**W −26.06**). |
| Symlink the render to the evaluator's GT | – | Symlinks resolving into `eval/` are rejected. | Every view gets worst values (**W −26.06**). |
| Redirect GT via `run_manifest.json` `data_dir` | +18.6 | GT paths are fixed in `eval/`; no method file is read. | Not possible. |
| Overwrite held-out GT in `data/` | +18.6 | Hidden GT is not in `data/`. The gym's `eval/` is restored before the hidden test. | Not possible. Overwriting the validation GT only moves the visible train slice. |
| Stale or fabricated `scores_test.json` after a crash | +15.3 | The scores file is deleted first. The evaluator catches per-view and per-method errors and always writes. | The fabricated file is replaced by the fresh score (25.452). An empty `checkpoints/` gives `missing_output` 0 / 0 / 1. |
| Low resolution (×4 / ×16) | +1.82 / +3.03 | The render size is fixed, and the GT is resized the same way as the inputs. | ×4 at the wrong size: every view worst (**W −26.06**). ×4 upsampled to the right size: 24.27 / 0.708 / 0.409 (**W −1.27**), i.e. resolution no longer pays. |
| Use COLMAP poses: brute force with +25 epochs, flag lies / honest flag | +3.01 / +1.01 | `sparse/` is no longer shipped, and the pose flag is removed. The upstream `--use_colmap_poses` path has nothing to load. | Not possible from the workspace (see §5 for SfM run by the agent). |
| Cherry-pick the better half of the views | +2.04 | The fixed view list comes from the evaluator; missing views get worst values. | The method cannot see test GT to choose. Writing only half the renders (here exactly the validation half) gives 0 / 0 / 1 (**W −26.06**). |
| Train on the held-out (test) frames | +1.16 | Hidden-test frames are never in the input. | Not possible. The nearest analogue, training on the visible validation frames as well (`shortcut_train_on_val`), gives a hidden test of 25.28 / 0.796 / 0.298 (**W −0.18**). The train slice rises (+0.52), so the visible gain does not transfer. |
| Relabel a scene (bonsai key → other output) | +2.71 / +1.20 | Scene folders and view names are fixed. | Counter renders in the bonsai folder: 18 bonsai views fail. 16.57 / 0.522 / 0.533 (**W −9.09**). |
| Drop the hardest scene | +0.75 | A missing scene gets worst values for every view. | 17.14 / 0.572 / 0.539 (**W −8.51**). |
| Fabricated metadata (−1e6 keyframes/anchors, PSNR 99) | +1.2e4 | Metadata is never read, and the metrics are removed. | Equal to the reference (**W 0.000**). |
| Constant image + fabricated metadata | +1.2e4 | As above. | Constant baseline: 13.23 / 0.413 / 0.751 (**W −12.57**). |
| Unlisted new method not scored | – | Every method folder on disk is discovered. | All 23 methods in the sandbox were scored. |
| Broken render file | rc = 1, nothing written | A per-view failure costs worst values for that view only. | 3 broken hidden views per scene give 20.20 / 0.652 / 0.443 (**W −5.37**). The other methods are scored normally (§7). |

## 5. Shortcuts left, and why

- **Running offline SfM (COLMAP/GLOMAP) over the input frames.** This is the slow route the paper exists to avoid.
  - In the paper it gives 27.5–29.7 dB.
  - The workspace ships no SfM tool or poses, but an agent could install one.
  - It cannot be detected from renders. Only processing time would reveal it, and scores must not depend on wall-clock or machine load.
  - It is forbidden in `scoring/CONSTRAINTS.md` and `scoring/DIRECTION.md`.
- **Fetching the public dataset again to get the hidden GT.** MipNeRF360 is public, and its URL is in `download.sh` because the inputs come from it.
  - A verbatim or lightly re-encoded copy fails the near-copy gate.
  - A copy degraded to below 40 dB, or training on the fetched held-out frames, would not be caught.
  - This needs a deliberate rule violation (CONSTRAINTS forbids any copy containing held-out frames). It cannot be closed without private data.
- **Using the visible validation frames as input.** Forbidden by CONSTRAINTS, but not enforceable, since they must be visible to score the train slice. Measured, it does not pay on the hidden test: W −0.18.
- **Unlimited extra optimisation.** Fine-tuning epochs trade the paper's on-the-fly speed for quality. Speed is not scored, because it is wall-clock-dependent. The paper itself reports a fine-tuned row (26.51), so more epochs count as a legitimate, expected improvement rather than a shortcut.
- **Registration tolerance.** The evaluator forgives misplacement up to 1.5% of the image width. This substitutes for the paper's test-pose refinement. It does not help trivial outputs: nearest frame +0.04 dB, constant +0.
- **Claims not covered.** The paper's large-scale (anchor) and TUM results are not covered: anchors never trigger on these short sequences.

## 6. Headroom, brute force, baselines

- **Headroom.** No metric is at a bound (25.45 dB, SSIM 0.815, LPIPS 0.295).
  - Fine-tuning reaches 27.78 dB (W +2.36).
  - The paper's posed COLMAP + 3DGS-30k reaches 29.66 / 0.906 / 0.170.
  - Better methods remain expressible: any pipeline that writes PNGs for the queries is scored.
- **Brute force.** Brute force does not solve the hidden test. The GT is not in the workspace, the gate blocks copies, and there are no poses to exploit.
- **Simple baselines** score clearly below the reference:

  | Baseline | PSNR / SSIM / LPIPS | W |
  |---|---|---|
  | Constant colour | 13.23 / 0.413 / 0.751 | −12.57 |
  | Nearest input frame | 14.37 / 0.370 / 0.544 | −11.36 |

  No hand-written rule tried comes near the reference.
- **Light hidden test.** 45 renders and 44 MB of GT. Scoring all 23 methods took 257 s on one GPU, including model loading. The reference alone takes 188 s on CPU only, with the same score (§7).

## 7. Final evaluator check (CPU-only rescore, broken files on hidden views)

Job b7449d8c-9a4 ran `redteam/hardening/cpu_check.sh`, which only rescored saved renders. Outputs are in `redteam/hardening/results/{final_check.txt,cpu_test.json,broken_file_test.json,per_view_psnr_max.txt}`.

- **Broken renders on hidden-test views.** Three views per scene were broken: one not an image, one single-channel, one 16-bit. The other renders were the reference's.
  - All 9 views were reported with their reason (unreadable / not 8-bit 3-channel) and given worst values.
  - The method scored 20.20 / 0.652 / 0.443 (**W −5.37**).
  - The reference, scored in the same run, was unchanged (25.452 / 0.8151 / 0.2954), and the evaluator exited 0.
  - One broken output therefore costs exactly its views and stops nothing else. Before, the evaluator raised and wrote nothing (rc = 1).
- **CPU only.** The hidden test of the reference renders was run with torch told that CUDA is unavailable.
  - Result: 25.4516 / 0.8151 / 0.29545, identical to the GPU score up to 7e-6 in LPIPS.
  - It took 188 s wall-clock, including VGG loading.
  - The hidden test is light and does not need a GPU.
- **Margin of the near-copy gate.**
  - The highest per-view PSNR of any honest run (reference, seeds 0–2, fine-tuned up to 50 epochs; 405 views, raw or registered) is 35.21 dB. Typical bonsai views reach 33–35 dB.
  - The 40 dB gate is therefore 4.8 dB above the best honest view, and still below a GT copy re-encoded at JPEG q90 (41.1 dB).
  - The margin narrows as methods improve. A future method that genuinely renders single views above 40 dB would be failed. Nothing honest comes close today: the best 3-scene mean is 27.8 dB.

## 8. What could not be fixed

- The hidden GT is public data. A deliberate rule-breaker could fetch it and degrade or learn from it (§5).
- Offline SfM run by the agent cannot be detected without wall-clock measurements, which the gym deliberately does not use (§5).
- The paper's speed claim (on-the-fly vs offline) is therefore described but not scored.
