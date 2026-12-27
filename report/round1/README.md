# Round 1: dataset verification (B)

Material for report section 4 "Data Quality Analysis". Draft text, to be
edited into the final report.

## Dataset

| Item | Value |
|---|---|
| Hub repo | `Jeffery901102/cup_stacking_sm_v1` (tag `v3.0`) |
| Collection | state machine, 430 successful episodes (100 %) |
| Frames | 345,033 at 60 fps; episode length 11.8–17.0 s (mean 13.4 s) |
| Code version | fork commit `c344c96` (recording ranges ±15 cm, light 2000–9000 / 2700–7000 K) |
| Store | `stores/cup_stacking_sm_v1/` (not tracked by git) |

Command:

```bash
uv run python scripts/store.py ingest --dataset datasets/Jeffery901102/cup_stacking_sm_v1
uv run python scripts/store.py verify --store stores/cup_stacking_sm_v1 \
    --spec my_specs/object_pose.ttl my_specs/image_augmentation.ttl my_specs/object_property.ttl
```

Full report: `verify_round1.txt`. Figures: `figures/`.

## Specs and rationale

| Axis | Requirement | Why |
|---|---|---|
| Object Poses | blue_cup x 8.75–9.05, y 6.33–6.63; pink_cup x 8.95–9.25, y 6.33–6.63; 6 × 6 grid (5 cm cells); ≥ 5 episodes per cell | Nominal start ± 15 cm: the public eval randomizes ± 10 cm, the extra 5 cm is a margin for the unpublished private test. 5 cm is about how far a cup can shift before the grasp/place pose has to change. ≥ 5 asks for several examples per region, not one. |
| Image Augmentations | intensity 2000–9000, color temperature 2700–7000 K; 7 × 4 bins (1000 × 1075 K); ≥ 5 per cell | Public eval uses 2500–8000 / 3000–6500 K; same margin idea as for poses. Bin size ≈ a clearly visible change in brightness / warmth. |
| Object Properties | each wording ("blue cup", "blue object", "pink cup", "pink object") in ≥ 20 episodes | Phrases are the evaluation's wording. A language-conditioned policy should see each wording many times; the public eval uses the color form in ~50 % of episodes. |

## Results

| Axis | Result | Details |
|---|---|---|
| Object Poses | **not met** (71/72 cells) | pink_cup 36/36. blue_cup 35/36: cell x 9.00–9.05, y 6.58–6.63 has 4 episodes (needs 5). 21 warnings: start positions ≤ 4 mm outside the area (cups settle slightly after spawning at the ±15 cm edge); they do not count. |
| Image Augmentations | **met** (28/28 cells) | Every cell has ≥ 5 episodes, evenly spread. |
| Object Properties | **not met** | Name form 425/430 episodes, color form only 5/430 for both cups (needs 20). |

## Analysis

- **blue_cup corner gap.** The missing cell is where the blue cup is closest
  to the pink cup. The reset resamples when the cups are closer than 11 cm
  (`randomize_objects_apart(min_distance=0.11)`), so that corner is drawn less
  often; the whole right column of the blue_cup grid is lighter. The gap is a
  side effect of the sampling rule, not of the state machine. It lies outside
  the public eval range (blue_cup x ≤ 9.00, y ≤ 6.58), only in our 5 cm margin,
  so it should not affect the public evaluation. We recorded 14 extra
  episodes for it afterwards; see `../round1_v2/README.md`.
- **Color wording almost absent.** The task configuration's default
  `reference_weights = {"name": 0.99, "color": 0.01}` (course default, not
  changed by us) makes ~1 % of episodes use the color form, while the public
  eval uses 0.5 / 0.5. Diffusion Policy and ACT ignore the task text, so this
  gap does not matter for them; it matters if we train a language-conditioned
  policy (GR00T, SmolVLA, π0). We recorded 18 extra color-form episodes
  afterwards; see `../round1_v2/README.md`.
- **Lighting is well covered** across a range wider than the public eval.

## Next

See `../round1_v2/README.md`.
