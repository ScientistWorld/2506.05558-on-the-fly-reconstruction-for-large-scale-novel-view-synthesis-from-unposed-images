# Train/Test Evaluation Design Notes

This file was rewritten during hardening; the old even/odd render split it described was removed (see `HARDENING.md`).

## Slices

- Every 8th frame of each scene's sequence is held out of the method's input.
- The held-out frames alternate by position:
  - **Train slice (visible):** ground truth in `data/downloads/MipNeRF360_val/`, scored by `eval/train/evaluate.py` into `scoring/scores_train.json`. There are 12 / 15 / 19 views.
  - **Test slice (hidden):** ground truth only in `eval/test/gt/`, scored by `eval/test/evaluate.py` into `scoring/scores_test.json`. There are 12 / 15 / 18 views.
- Methods render every query in `data/queries/<scene>.json`, which lists both slices. They cannot tell which views are hidden from the queries alone.

## Evaluator properties

- Both evaluators are the same algorithm in two copies. Neither imports the other, nor anything from `method/`.
  - The copies differ only in the ground-truth folder, slice name and output file.
- They take no arguments.
  - Every directory under `checkpoints/` that has a scene folder is scored.
  - The scores file is deleted first.
- Only the PNG renders are read: no metadata, manifests or other score files.
- Failures cost the worst value:
  - a missing, unreadable or wrongly sized render costs the worst value for that view (PSNR 0, SSIM 0, LPIPS 1);
  - a near-copy of a target (≥ 40 dB) fails the whole method;
  - an empty `checkpoints/` gives a `missing_output` entry.
- Registration: a bounded ECC homography, at most 1.5% of the width at the border, kept only if it lowers the error. It absorbs the few-pixel misplacement caused by estimated poses. `psnr_unaligned` is kept in the metadata.

## Checks (job 73fa3dbe-42e, `redteam/hardening/`)

- **Train and test agree.** They rank honest methods the same way:
  - reference: 25.03 vs 25.45;
  - fine-tune 25: 27.33 vs 27.35;
  - fine-tune 50: 27.86 vs 27.78;
  - weaker: 22.83 vs 23.38.
- **The visible slice cannot be exploited.** Training on the visible validation frames raises the train slice (+0.95 dB over the reference's train score) but not the hidden test (−0.17 dB).
