# Problem Definition

Reconstruct a static scene for novel-view synthesis from a time-ordered sequence of photographs, without being given any camera poses or intrinsics.

## Research Question

How accurately can views that were never captured as input be rendered, when the cameras of the input sequence must themselves be recovered from the images?

## Why It Matters

Captures are usually ordered photo or video streams without calibrated trajectories. Offline structure-from-motion followed by radiance-field optimization takes minutes to hours after capture ends; a method that recovers cameras and a renderable scene directly from the incoming ordered images makes reconstruction usable immediately.

## Setting

- Input: three MipNeRF360 scenes (garden, counter, bonsai), each an ordered sequence of photographs at about 1-1.5 Mpx. Every 8th frame of each sequence has been removed from the input; those removed frames are the held-out views.
- No camera poses, intrinsics or structure-from-motion outputs are provided, and none may be used.
- For each held-out view the method is told where its camera is, relative to an adjacent input frame (see `briefing/evaluation.md`), and must render that view.

## Success Criteria

High PSNR and SSIM and low LPIPS on the held-out views, obtained from the unposed input images alone.
