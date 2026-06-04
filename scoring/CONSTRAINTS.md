# Constraints

## Input Setting

Submissions for `mipnerf360_unposed_nvs` must consume ordered image sequences without supplied camera poses. They must not require COLMAP, GLOMAP, ground-truth poses, or any other precomputed camera trajectory as input for the active score.

## Data

Use the provided MipNeRF360 scene subset and the same held-out-view convention. Do not add extra training images, scene-specific manual labels, or external pose annotations for the scored scenes.

## Evaluation Artifacts

Each method must write reconstruction outputs that `scripts/evaluate.sh`, `scripts/evaluate_train.sh`, and `scripts/evaluate_test.sh` can score without importing from the method implementation. If a method performs extra refinement beyond the initial unposed reconstruction, report that variant under a separate method key.

## Compliance Checklist

- [ ] No precomputed camera poses are used as method input.
- [ ] Scored outputs use the provided scenes and held-out-view convention.
- [ ] Evaluation scripts can score the method from written artifacts only.
- [ ] Any extra refinement or additional-resource variant is reported separately.
