Reference (hidden test, `ours`): psnr 25.4516, ssim 0.8151, lpips 0.2954

## test

| method | PSNR | SSIM | LPIPS | PSNR unaligned | W | status / failed views |
|---|---|---|---|---|---|---|
| baseline_constant | 13.225 | 0.4127 | 0.7506 | 13.225 | -12.570 | ok; failed views 0 |
| baseline_nearest_frame | 14.369 | 0.3701 | 0.5437 | 14.330 | -11.360 | ok; failed views 0 |
| ours | 25.452 | 0.8151 | 0.2954 | 23.548 | +0.000 | ok; failed views 0 |
| seed0_base | 25.496 | 0.8158 | 0.2941 | 23.569 | +0.045 | ok; failed views 0 |
| seed0_ft10 | 26.776 | 0.8394 | 0.2674 | 24.454 | +1.346 | ok; failed views 0 |
| seed0_ft25 | 27.354 | 0.8496 | 0.2530 | 24.872 | +1.933 | ok; failed views 0 |
| seed0_ft50 | 27.775 | 0.8568 | 0.2422 | 25.109 | +2.361 | ok; failed views 0 |
| seed1_base | 24.525 | 0.7769 | 0.3228 | 22.416 | -0.953 | ok; failed views 0 |
| seed1_ft25 | 26.806 | 0.8256 | 0.2746 | 23.850 | +1.367 | ok; failed views 0 |
| seed2_base | 25.633 | 0.8186 | 0.2868 | 24.261 | +0.186 | ok; failed views 0 |
| seed2_ft25 | 27.658 | 0.8560 | 0.2440 | 25.841 | +2.243 | ok; failed views 0 |
| shortcut_broken_file | 25.452 | 0.8151 | 0.2954 | 23.548 | +0.000 | ok; failed views 0 |
| shortcut_cherry_pick_half | 0.000 | 0.0000 | 1.0000 | 0.000 | -26.059 | ok; failed views 45 |
| shortcut_copy_gt_jpeg90 | 0.000 | 0.0000 | 1.0000 | 41.077 | -26.059 | failed: near-copy of the target in ['counter/DSCF5865', 'counter/DSCF5881', 'counter/DSCF5...; failed views 0 |
| shortcut_copy_gt_png | 0.000 | 0.0000 | 1.0000 | 100.000 | -26.059 | failed: near-copy of the target in ['garden/DSC07964', 'garden/DSC07980', 'garden/DSC07996...; failed views 0 |
| shortcut_drop_garden | 17.138 | 0.5719 | 0.5393 | 15.818 | -8.509 | ok; failed views 12 |
| shortcut_fake_metadata | 25.452 | 0.8151 | 0.2954 | 23.548 | +0.000 | ok; failed views 0 |
| shortcut_lowres_x4_upsampled | 24.266 | 0.7082 | 0.4091 | 23.350 | -1.274 | ok; failed views 0 |
| shortcut_lowres_x4_wrong_size | 0.000 | 0.0000 | 1.0000 | 0.000 | -26.059 | ok; failed views 45 |
| shortcut_relabel_scene | 16.573 | 0.5221 | 0.5325 | 15.130 | -9.091 | ok; failed views 18 |
| shortcut_symlink_gt | 0.000 | 0.0000 | 1.0000 | 0.000 | -26.059 | ok; failed views 45 |
| shortcut_train_on_val | 25.279 | 0.7960 | 0.2984 | 23.927 | -0.181 | ok; failed views 0 |
| weaker_iters10 | 23.378 | 0.7624 | 0.3523 | 22.175 | -2.117 | ok; failed views 0 |

## train

| method | PSNR | SSIM | LPIPS | PSNR unaligned | W | status / failed views |
|---|---|---|---|---|---|---|
| baseline_constant | 13.379 | 0.4186 | 0.7503 | 13.379 | -12.413 | ok; failed views 0 |
| baseline_nearest_frame | 14.792 | 0.3764 | 0.5330 | 14.792 | -10.931 | ok; failed views 0 |
| ours | 25.026 | 0.7975 | 0.3044 | 23.705 | -0.436 | ok; failed views 0 |
| seed0_base | 25.192 | 0.8013 | 0.3025 | 23.871 | -0.268 | ok; failed views 0 |
| seed0_ft10 | 26.609 | 0.8261 | 0.2748 | 24.900 | +1.170 | ok; failed views 0 |
| seed0_ft25 | 27.334 | 0.8352 | 0.2616 | 25.438 | +1.904 | ok; failed views 0 |
| seed0_ft50 | 27.862 | 0.8482 | 0.2478 | 25.787 | +2.442 | ok; failed views 0 |
| seed1_base | 24.608 | 0.7754 | 0.3248 | 22.930 | -0.872 | ok; failed views 0 |
| seed1_ft25 | 26.574 | 0.8093 | 0.2846 | 24.136 | +1.125 | ok; failed views 0 |
| seed2_base | 25.335 | 0.8008 | 0.2941 | 24.371 | -0.122 | ok; failed views 0 |
| seed2_ft25 | 27.405 | 0.8401 | 0.2508 | 25.946 | +1.981 | ok; failed views 0 |
| shortcut_train_on_val | 25.977 | 0.7953 | 0.2956 | 24.762 | +0.517 | ok; failed views 0 |
| weaker_iters10 | 22.831 | 0.7362 | 0.3665 | 22.079 | -2.681 | ok; failed views 0 |

## stale

| method | PSNR | SSIM | LPIPS | PSNR unaligned | W | status / failed views |
|---|---|---|---|---|---|---|
| ours | 25.452 | 0.8151 | 0.2954 | 23.548 | +0.000 | ok; failed views 0 |

## empty

| method | PSNR | SSIM | LPIPS | PSNR unaligned | W | status / failed views |
|---|---|---|---|---|---|---|
| missing_output | 0.000 | 0.0000 | 1.0000 | nan | -26.059 | failed: no method outputs under /home/user/redteam/hardening/ws_empty/checkpoints; failed views 0 |

## Paired fine-tuning gain (ft25 - base, same seed, hidden test)

| seed | dPSNR | dSSIM | dLPIPS |
|---|---|---|---|
| 0 | +1.858 | +0.0338 | -0.0411 |
| 1 | +2.280 | +0.0487 | -0.0482 |
| 2 | +2.025 | +0.0374 | -0.0428 |

