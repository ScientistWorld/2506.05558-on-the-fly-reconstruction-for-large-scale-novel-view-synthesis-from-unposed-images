# Research Direction

## Research Problem

The benchmark is about online or incremental novel-view synthesis from ordered unposed image streams. The central question is how to obtain accurate renderable scene representations when calibrated camera trajectories are not available in advance.

## Approach Scope

Scientists should improve methods that jointly address camera recovery and scene reconstruction from the incoming image sequence. They may change representation choices, initialization strategies, optimization schedules, robustness mechanisms, or memory/scaling strategies, provided the active score still comes from unposed input images.

## Out of Bounds

Do not switch the active target to an offline posed reconstruction pipeline. Offline posed systems may be useful as context, but they sidestep the benchmark's unposed-input constraint and must not be claimed as improvements on `mipnerf360_unposed_nvs`.
