# Paper's Method

## Key Contribution

The paper introduces an on-the-fly reconstruction pipeline for large-scale novel-view synthesis from ordered unposed images.

## Approach

The method estimates initial poses using XFeat features, robust matching, bootstrapping mini bundle adjustment, and incremental mini bundle adjustment from recently registered frames.

It initializes Gaussian primitives directly from images. Pixel sampling probability is driven by Laplacian-of-Gaussian structure and reduced where current rendered structure already explains the image. Primitive scale is initialized from the expected nearest-neighbor distance under a 2D Poisson process and lifted to 3D using aligned monocular depth.

Depth-Anything-V2 predictions are aligned to triangulated sparse matches and refined with guided matching. The system then jointly optimizes camera poses and Gaussian parameters for a small number of iterations per keyframe. For long scenes, it maintains scalable anchors by merging small active primitives and offloading older anchors.

## Main Claims

The primary claim is that this pipeline produces strong novel-view quality directly from unposed ordered images at much lower processing cost than offline SfM plus 3DGS pipelines. Secondary claims include improved scalability through anchors, better primitive initialization through direct sampling, and improved pose quality from joint pose and Gaussian optimization.
