# Dataset v2: gap recordings and re-verification (B)

Material for report section 4 "Data Quality Analysis". Continues
`../round1/README.md`. No policy has been trained or evaluated yet.

## What changed

v2 = v1 + two small recordings aimed at the two gaps found in round 1.

| Part | Attempts | Saved episodes | Setting changed for the recording |
|---|---|---|---|
| v1 `Jeffery901102/cup_stacking_sm_v1` | – | 430 | – |
| `cup_stacking_gap_pose` | 20 | 14 | blue_cup drawn only near the missing corner cell |
| `cup_stacking_gap_color` | 30 | 18 | color wording only (`reference_weights` name 0, color 1) |
| **v2** `cup_stacking_sm_v2` | | **462** (366,605 frames) | |

The task configuration was restored after recording. The gap recordings used
`--num_envs 1`; v1 appears to have used 8 (see below). Merged with LeRobot's
`merge_datasets`. Check: 5 episodes per part, 3 frames each, are identical in
v2 and in the source (values and both camera images).

## Verification, same specs as round 1

| Axis | v1 | v2 |
|---|---|---|
| Object Poses, blue_cup | 35/36 cells | **36/36** |
| Object Poses, pink_cup | 36/36 | 36/36 |
| Image Augmentations | 28/28 | 28/28 |
| Object Properties, color wording (needs 20) | 5 episodes | **23** |
| Result | 2 of 3 axes not met | **all 3 met** |

24 start positions lie outside the required area and do not count (warnings;
21 in v1). Full output: `verify_v2.txt`. The color wording is still only 5 %
of v2, against 50 % in the public eval.

## Finding the specs cannot see: brightness depends on the environment slot

`figures/env_slot_appearance.png`: three frames with similar recorded light
values. Left: v1, slot 0. Middle: v1, slot 4. Right: gap recording, one
environment.

- v1 episodes come in runs of at most 8 with identical length, which matches
  recording with 8 parallel environments (inferred; to be confirmed by A).
- Mean brightness (0–255) of a fixed table patch in the front camera, over the
  26 rounds in which all 8 attempts were saved: slot 0 = 105, slots 1–7 =
  139–151. Single-environment recordings: 95–96.
- In those rounds, slot and own light values together explain 81 % of the
  variance (R²). Over all of v1, the recorded light values alone explain 15 %;
  in the single-environment recordings they explain 88–90 %.
- About 63 of 430 v1 episodes (patch brightness < 120) have the darker,
  slot-0-like look.
- Cause not established. Adding the mean light of the other environments in
  the round did not improve the fit (R² 0.15 in both cases).

Why it matters: rollout uses one environment by default. If it looks like our
single-environment recordings, most of the training images are brighter than
what the policy sees at evaluation. The lighting axis reports "met" because it
checks the recorded light parameters, not the pixels.

## Next

1. Train the first policy on v2 and evaluate with `--num_envs 1`.
2. Optional check: the same checkpoint with `--num_envs 8`; compare the
   success rate of slot 0 with slots 1–7.
3. If the policy is weaker with one environment, record round 2 with
   `--num_envs 1`.
4. `store.py compare` with the rollout log and the same three specs.
