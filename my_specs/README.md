# Group 3 — Cup Stacking specs and workflow

The full step-by-step workflow for the group (setup, iterations, accounts, checklists) is in
[`group3/WORKFLOW.md`](../group3/WORKFLOW.md).

## Specs (`my_specs/cup_stacking/`)

| Axis | File | Requirement | Rationale |
|---|---|---|---|
| Object Poses (VB-POSE) | `object_pose.ttl` | blue cup x 8.80–9.00, y 6.38–6.58; pink cup x 9.00–9.20, y 6.38–6.58; 3×3 cells each (~6.7 cm), ≥ 4 episodes per cell | The area is the public evaluation's start region (`eval/cup_stacking_eval.py`: init pos ± 0.10 m), not the dataset's own range, so that gaps stay visible. A cell of ~6.7 cm is about the distance a cup can move before the grasp has to change. |
| Image Augmentations (V-AUG) | `image_augmentation.ttl` | intensity 2500–8000, 3000–6500 K; 3×3 bins, ≥ 4 episodes per bin | Same ranges as the evaluation's light randomization. |
| Object Properties (S-PROP) | not checked | — | Diffusion Policy and ACT ignore the task text, and "blue cup" already contains the color word. |

## Task variants

| Task ID | Use | Recording distribution | Saved attempts |
|---|---|---|---|
| `HCIS-CupStacking-SingleArm-v0` | Iteration 1 (baseline) | course default (narrow: pink cup moves in a 3 × 3 cm square, light 4500–5500 / 5300–5900 K) | state machine's own check (±5 cm in x/y, no height check) |
| `HCIS-CupStacking-SingleArm-Wide-v0` | Iteration 2 | eval start positions, offsets ±0.12 m, light 2000–8500 / 2800–6800 K, name/color 0.5/0.5 | only attempts that pass the evaluation's success term (±2 cm in x/y, 8–10 cm higher) |

Rollout always uses `eval/cup_stacking_eval.py`; these variants change only the recorded data.

## Commands

Record (simulator shell):

```bash
python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-Wide-v0 --num_demos 300 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id ${HF_USER}/cup_stacking_iter2
```

Verify (general shell):

```bash
uv run python scripts/store.py ingest --dataset datasets/${HF_USER}/cup_stacking_iter2
uv run python scripts/store.py verify --store stores/cup_stacking_iter2 \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl
```

Compare after a rollout:

```bash
uv run python scripts/store.py compare --store stores/cup_stacking_iter2 \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl \
  --rollout-log outputs/rollout/<timestamp>.jsonl
```
