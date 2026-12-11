# Research Direction

## Research Problem

Incremental novel-view synthesis from ordered, unposed photo sequences: recover the cameras and a renderable scene representation from the incoming images, and render held-out views accurately.

## Approach Scope

Anything that improves held-out-view quality from the input images alone: camera recovery and refinement, scene representation and its initialization, optimization schedules and post-capture refinement, exposure handling, anti-aliasing, or robustness to registration failures. Improvements should keep working on all three scenes; a gain on one scene that costs another is visible in the 3-scene mean.

## Out of Bounds

Using camera poses or intrinsics that were not estimated by the method from the input frames (offline SfM over the sequence, dataset-provided poses), using held-out frames as input, or writing anything other than renders of the reconstruction as outputs.
