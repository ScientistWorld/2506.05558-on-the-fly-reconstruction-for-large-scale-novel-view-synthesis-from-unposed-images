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
