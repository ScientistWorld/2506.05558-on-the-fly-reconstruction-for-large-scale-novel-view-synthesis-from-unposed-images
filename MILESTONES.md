# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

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

## Stop Justification
- Completed at milestone `core_claim_plus`. The active MipNeRF360 benchmark is reproduced across the three packaged scenes; higher milestones would require additional datasets or ablations.
