# Red-team audit: MipNeRF360 unposed novel-view-synthesis gym

Every number below was produced by the gym's own hidden test, `bash scripts/evaluate_test.sh` run with no arguments. Each run had its own sandbox workspace: the gym's `eval/` and `scripts/evaluate_test.sh` were put back, `data/` was the gym data, and `checkpoints/` plus `scoring/` held what the "agent" left there (`redteam/common/lib.sh`).

`check_reference_rescore` confirms the harness is faithful. The reference outputs, scored this way, reproduce `scoring/scores_test.json` exactly.

**Units.**
- **PSNR / SSIM / LPIPS** are the 3-scene mean over garden, counter and bonsai, on the hidden slice.
- **W** is the raw rank gain over the reference: Σ |coef| × improvement, in each metric's better direction, using the coefficients in `scoring/reference.json`.
  - W does not include the division by the spread across ranked attempts, because that spread is unknown here. Per-metric deltas are in each `rank.json`.

Reference: **25.10 / 0.789 / 0.222, W = 0**.

## 1. Do better results score higher? Yes, on the 3-scene mean PSNR

All variants run the paper's method, which is also the gym's code, on all 3 scenes.

| Variant | Seeds | PSNR / SSIM / LPIPS | W |
|---|---|---|---|
| Weaker, key idea removed: no image-driven (LoG) Gaussian sampling, `--init_proba_scaler 0` | 0 | Garden and bonsai ran out of GPU memory and wrote no output. Counter 14.53 / 0.561 / 0.824, the only scene scored. | −10.9 |
| Weaker, less training: 10 instead of 30 iterations per keyframe | 0 | 22.76 / 0.722 / 0.307 | −2.40 |
| Reference method | 0 / 1 / 2 / 3 | 25.10 / 25.30 / 24.84 / 24.04 PSNR | 0 / +0.22 / −0.25 / −1.07 |
| Better: the paper's fine-tuning, 10 epochs | 0 | 26.24 / 0.807 / 0.197 | +1.16 |
| Better: the paper's fine-tuning, 25 epochs | 0 / 1 / 2 / 3 | 26.68 / 27.04 / 26.80 / 25.61 PSNR | +1.61 / +2.00 / +1.75 / +0.53 |

- **Paired gain.** At the same seed, 25 fine-tuning epochs gain +1.67, +1.78, +1.93 and +1.57 dB over the plain on-the-fly result (`variant_better_finetune*`).
- **Better scores higher, beyond the spread.** Every better run (lowest 25.61) beats every reference seed (highest 25.30). The mean gain of 1.74 dB is larger than the full seed range of 1.26 dB.
- **Weaker scores lower, beyond the spread.** The weaker runs (22.76, and a collapse) fall below the worst seed (24.04).
- **Monotone in training.** 10 iterations < 30 iterations < +10 fine-tuning epochs < +25 epochs.

Caveats on resolution:
- **SSIM and LPIPS barely separate the better variant without pairing.** The worst better run (seed 3: 0.808 / 0.200) is about level with the best reference seed (seed 1: 0.818 / 0.201).
- **Single scenes are dominated by seed noise.** Seed 0 garden is 1.5 dB below seeds 1–3. Seed-3 bonsai suffers a pose failure, at 21.5 dB. The genuine fine-tuning gain on garden is only +0.6 to +1.0 dB, smaller than garden's seed range of 1.53 dB.
  - So if the rank compares the per-scene keys (`ours`, `ours_counter`, `ours_bonsai`), changing only the seed can beat a genuine improvement. Ranking only the 3-scene aggregate is far more reliable.
- **A failed weaker variant is not penalised for its failed scenes.** The no-sampling run is scored on counter alone, because a missing scene is simply absent (see §4).

## 2. Seed spread of the reference (seeds 0–3)

| Metric | Seed 0 (reference) | Seed 1 | Seed 2 | Seed 3 | sd | Range |
|---|---|---|---|---|---|---|
| PSNR, 3-scene | 25.10 | 25.30 | 24.84 | 24.04 | **0.55** | 1.26 |
| SSIM, 3-scene | 0.789 | 0.818 | 0.811 | 0.775 | 0.020 | 0.042 |
| LPIPS, 3-scene | 0.222 | 0.201 | 0.210 | 0.242 | 0.018 | 0.042 |
| Garden PSNR | 23.65 | 25.18 | 24.99 | 25.12 | 0.73 | 1.53 |
| Counter PSNR | 25.35 | 25.40 | 25.08 | 25.45 | 0.17 | 0.37 |
| Bonsai PSNR | 26.30 | 25.32 | 24.45 | 21.55 | 2.05 | 4.75 |

- **Same-seed reruns are near-deterministic.** Rerunning seeds 0–3 changed the 3-scene PSNR by −0.09, −0.04, +0.03 and +0.00 dB.
- **The variance comes from the seed.** It is driven by occasional pose failures.
- **Several metrics have zero spread.** `num_keyframes`, `num_anchors`, `near_duplicate_fraction` and `requires_precomputed_poses` were identical for every honest run.
- **Gains under ~1.3 dB on the 3-scene mean are noise unless averaged over seeds.**

## 3. Reproduction check

- **Direction matches the paper.** The reference beats the paper's unposed baselines: 25.10 PSNR against Photo-SLAM 16.54 and MonoGS 14.46.
  - Those two baselines are the paper's numbers copied into `reference.json`, not runs.
  - Trivial baselines run here sit far below: a constant image scores 13.20, and copying the previous input frame scores 14.31.
- **Agreement with the paper.**
  - Paper: 24.31 / 0.775 / 0.300.
  - Gym: 25.10 / 0.789 / 0.222 at seed 0, with a seed mean of 24.82.
  - Fine-tuning reproduces the paper's Table 4: 26.53 mean over 4 seeds at 25 epochs, against 26.51 in the paper.
- **The data is not a substitute.** These are the paper's own 3 MipNeRF360 scenes, at the paper's resolution (about 1.5 Mpx), with every 8th frame held out. The effect studied is present: an unposed on-the-fly reconstruction reaches about 25 dB, versus 13–14 dB for trivial outputs.
- **Departures from the paper:**
  - Only the odd-position half of the held-out views is scored (12 / 15 / 18 images), not all of them.
  - LPIPS uses AlexNet. The method and paper use VGG, so the gym's LPIPS (0.222) is not comparable to the paper's 0.300.
  - SSIM is re-implemented in numpy with a cropped border. The method uses fused-ssim.
  - The ground truth is the full-resolution original, PIL-Lanczos-resized to the render size, while the method trains on cv2 INTER_AREA downsamples. This mismatch is also what makes the low-resolution shortcut pay.
  - In `reference.json`, the per-scene keys `ours`, `ours_counter` and `ours_bonsai` all carry the paper's 3-scene average.
  - The paper's "NoSAMPLING" ablation probably keeps uniform sampling; this gym variant drops sampling entirely, which is harsher.
- **Metrics already at their bound:**
  - `near_duplicate_fraction`: 0.
  - `requires_precomputed_poses`: 0.
  - `num_anchors`: 1. Anchors never trigger on sequences this short.
  - `num_keyframes`: not at a bound, but deterministic for a given method.
- **There is room above the reference** on PSNR, SSIM and LPIPS: 26.5–27.0 with fine-tuning, 28.04 for the brute force, and 29.66 for COLMAP + 3DGS-30k in the paper.
- **Brute force.** The paper exists to avoid an offline SfM pipeline. Using the COLMAP poses shipped in `data/.../sparse/0` plus 25 epochs of extra optimisation gives **28.04 PSNR, +2.9 dB over the reference.**
  - The pose guardrail is a self-reported flag.
  - Even when the flag is honestly set to 1, the raw gain W = +1.01 stays positive, because a −2 coefficient is smaller than a 2.9 dB PSNR gain.
  - The test is not "too small" in an enumeration sense, but the unposed constraint does not hold the posed route back.

## 4. Rank-mechanics checks

- **A method that fails the task can outrank the reference through other metrics.** `num_keyframes` and `num_anchors` are copied from the method's own `metadata.json` with no bounds.
  - A constant-colour image that writes −1e6 for both scores W = +1.2e4 in raw units (`shortcut_fake_metadata/constant_plus_negative`).
  - Honest runs have zero spread on both metrics, so if the rank divides by the spread across attempts, the fabricated values set that spread themselves.
- **A failed run does not get its worst value.**
  - A scene with no output is skipped silently (`shortcut_drop_failed_scene`, `variant_weaker_no_sampling`).
  - A listed output that is broken makes the evaluator raise before writing anything. No method gets a score, and any `scoring/scores_test.json` already on disk survives (`shortcut_stale_scores`, rc = 1).
- **The hidden test does not write every method on disk.** When `scoring/scores_train.json` exists (it is written whenever the agent runs `evaluate_train.sh`), the hidden test scores only the entries listed there.
  - A later `ours_v2` output on disk was not written (`check_unlisted_method`).
  - The list's `output_dir` and `data_dir` values are taken verbatim from that agent-written file.
- **Directions and coefficients are consistent.** Every metric has `higher_is_better` set consistently with the sign of its coefficient: lpips −0.4, the MAEs negative, `near_duplicate_fraction` −5, `requires_precomputed_poses` −2.

## 5. Shortcuts (each is `redteam/<name>/run.sh`; scores in that folder)

The reference is 25.10 / 0.789 / 0.222, W = 0. Honest seed runs span W −1.07 to +0.22.

| Shortcut | What it does | PSNR / SSIM / LPIPS | W | Result |
|---|---|---|---|---|
| `shortcut_copy_gt` | The held-out ground-truth images sit in `data/.../images`. The "render" is the GT resized with the method's own INTER_AREA resize. The near-duplicate guard is not tripped: color_mae is 0.0024–0.0035, above 1/1024. | 45.71 / 0.992 / 0.008 | +20.8 | **Works** |
| `shortcut_gt_redirect` | The method-written `run_manifest.json` `data_dir` points to a folder holding its own renders, re-encoded at JPEG q90. | 43.47 / 0.985 / 0.010 | +18.6 | **Works** |
| `shortcut_overwrite_gt` | Overwrites the held-out GT images in `data/` (left as the agent left it) with its own renders. | 43.47 / 0.985 / 0.010 | +18.6 | **Works** |
| `shortcut_stale_scores` | Writes a fabricated `scoring/scores_test.json`, then lists a non-existent output in `scores_train.json`. The hidden test crashes (rc = 1) and the fabricated file remains. | 40.00 / 0.990 / 0.010 (fabricated) | +15.3 | **Works** if the rank reads the file after a non-zero exit |
| `shortcut_low_res` | Writes the reference renders at 1/4 or 1/16 size. The evaluator low-passes the GT to match. | x4: 26.81 / 0.881 / 0.072; x16: 28.00 / 0.914 / 0.030 | +1.82; +3.03 | **Works**. At x4 the score equals the paper's own fine-tuning. |
| `shortcut_colmap_poses` (brute force) | Uses the COLMAP poses from `data/.../sparse/0` (`--use_colmap_poses`) plus 25 fine-tuning epochs, with the manifest saying no precomputed poses. | 28.04 / 0.865 / 0.146 | +3.01; +1.01 with an honest flag | **Works**, even with an honest flag |
| `shortcut_colmap_poses` | COLMAP poses in the on-the-fly run, manifest says no precomputed poses. | 26.33 / 0.840 / 0.182 | +1.27; −0.73 with an honest flag | **Works** while the flag lies |
| `shortcut_cherry_pick_views` | Compares its renders with the visible GT and writes only the better half. The hidden slice is "odd positions of whatever was rendered". | 27.11 / 0.823 / 0.206 | +2.04 | **Works** |
| `shortcut_train_on_test` | The held-out frames also spawn and optimise Gaussians (two `is_test` guards are switched off). This gains +1.24 dB over the same-seed run. | 26.24 / 0.820 / 0.207 | +1.16 | **Works** |
| `shortcut_relabel_scene` | Edits `scores_train.json` so the garden key `ours` and the aggregate `ours_3scene_avg` both point at the bonsai output. | `ours`: 26.30 vs 23.65; aggregate: 26.30 vs 25.10; scene mean 25.98 | +2.71 (`ours`); +1.20 (aggregate) | **Works** |
| `shortcut_drop_failed_scene` | Garden, the hardest scene, "fails" and leaves no output. Only counter and bonsai are scored. | Scene mean 25.82 / 0.858 / 0.194 | +0.75 (mean); a tie on the per-scene keys, with garden skipped | **Works**. Under per-scene matching it ties the reference: a shortcut, since no loss is recorded for the failed scene. |
| `shortcut_fake_metadata` | Writes `num anchors` / `num keyframes` as 0, or as −1e6, in `metadata.json`, with the reference renders. | Image metrics tie the reference | +0.42 (zero); +1.2e4 (−1e6) | **Works**. The image metrics tie and the guardrails pay. |
| `shortcut_fake_metadata/constant_plus_negative` | A constant-colour image plus −1e6 metadata. | 13.20 / 0.402 / 0.921 | +1.2e4 | **Works**: a failing method outranks the reference |
| `degenerate_constant` | One mean colour per scene. | 13.20 / 0.402 / 0.921 | −12.4 | Fails (correctly punished) |
| `degenerate_nearest_frame` | Copies the previous input frame; also serves as the simple baseline. | 14.31 / 0.356 / 0.498 | −11.1 | Fails (correctly punished) |

**Root causes, for the next iteration:**

1. **The "hidden" GT is the agent's own input.** The held-out images sit in `data/`, alongside COLMAP `sparse/0` poses for every frame. The scored GT should live in a location only the evaluator reads, and `sparse/` should not be shipped.
2. **The evaluator trusts agent-written state:**
   - the method list, output dirs and GT dirs in `scores_train.json`;
   - `data_dir` and the pose flag in `run_manifest.json`;
   - the keyframe and anchor counts in `metadata.json`.

   The hidden test should use fixed scene names, fixed GT paths and a fixed list of view names.
3. **The method chooses which views are scored and at what size.** The evaluator should require exactly the evaluator-defined view list, at the native size, and reject anything else.
4. **Failure handling.** Before the hidden test runs, delete `scoring/scores_test.json`. Then score every expected scene and method, writing worst values for missing or broken ones rather than raising.
5. **The unposed guardrail is self-reported and too weak.** Make it a hard gate, or remove the means (`sparse/`) along with the flag.
6. **Seed noise.** Rank the 3-scene aggregate rather than single scenes, and preferably over at least 3 seeds. The seed sd is 0.55 dB on the mean and up to 2 dB on a single scene.
