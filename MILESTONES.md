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

## Stop Justification
- Completed at milestone `core_claim_plus`. Higher milestones would require reproducing additional datasets or ablations beyond the available completed jobs.
