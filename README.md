# On-the-fly Reconstruction for Large-Scale Novel View Synthesis from Unposed Images

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2506.05558"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2506.05558-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2506.05558](https://arxiv.org/abs/2506.05558) |
|:---|:---|
| **Domain** | Computer Vision / Novel View Synthesis |
| **TL;DR** | The paper reconstructs Gaussian scene representations from ordered unposed image streams by estimating poses, sampling primitives, and optimizing the scene online. |

## Summary

The paper targets novel-view synthesis when input images are ordered but camera poses are unavailable. It combines fast feature-based pose initialization, direct image-driven Gaussian sampling, monocular-depth-guided initialization, joint pose/scene optimization, and scalable anchors. The reported results show a large quality gap over online pose-free baselines while remaining much faster than offline SfM plus 3DGS workflows.

## Problem

Can a system produce accurate held-out novel views when camera poses are not supplied as input?

## The paper's method

The paper introduces an on-the-fly reconstruction pipeline for large-scale novel-view synthesis from ordered unposed images.

## Key results of the paper

- On MipNeRF360, the paper reports PSNR 24.31, SSIM 0.775, and LPIPS 0.300 from unposed input images.
- On TUM, it reports PSNR 23.02, SSIM 0.821, and LPIPS 0.250.
- Anchor management reduces peak Gaussian count on Forest2 while improving image metrics.

## Run it

```bash
pip install sciworld
sw research 2506.05558 --mode innovate --agent claude-code
sw evaluate 2506.05558
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

