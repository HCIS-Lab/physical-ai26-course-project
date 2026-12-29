# Cup stacking — public reproduction resources

Public, revision-pinned snapshots for the Physical AI course project. These links and their dataset metadata were checked without authentication. All training datasets are LeRobot v3.0 simulated training data; no new trajectories or evaluation runs were added for this release.

## Datasets

| Dataset | Episodes | Frames | Scope |
|---|---:|---:|---|
| [Full V11](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-full/tree/dc9b1862b09d2f54183c4f7cb75a82136256ab6f) | 417 | 304,726 | 109 V9 + 157 nominal diversity + 151 recovery. |
| [V9 training](https://huggingface.co/datasets/DanielDo211/cup-stacking-script-v9/tree/00633c6687295402925f4150a3c983a3e0c2d441) | 109 | 89,925 | Actual training dataset; distinct from 19-episode pilot. |
| [V10 full](https://huggingface.co/datasets/DanielDo211/cup-stacking-v10-full/tree/05865d60379d9b56210c682f11a5d6b8ecdec039) | 163 | 130,932 | V9 + 27 nominal + 27 missed-grasp recovery. |
| [V12 full](https://huggingface.co/datasets/DanielDo211/cup-stacking-v12-full/tree/0427a01ac5b950a81371d785b90fc8aada2d9c14) | 617 | 403,806 | V11 plus 200 targeted demonstrations. |
| [Recovery matched-frame](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-recovery-matched/tree/ce537a99b4e78b094cf4f3f20d74ba1a8625bc4c) | 483 | 304,607 | V9 plus recovery-only additions; matched frame count. |
| [Diversity matched-frame](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-diversity-matched/tree/277b651acdae428b52bff696d1e58a67116bb34f) | 371 | 304,816 | V9 plus nominal-diversity-only additions; matched frame count. |
| [Mixed-260](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-mixed-260/tree/259d2dbe8e7a8147de68dd0ca643a5bfe626e40d) | 260 | 194,589 | 109 V9 + 77 diversity + 74 recovery; seed 42 stratified selection. |

The added releases preserve exact data/meta/video bytes and include per-file SHA256SUMS, plus the original merge or selection manifest if available. The Mixed-260 video shards include source footage; its data and episode tables delimit the selected 260 training episodes. The original private recovered V9 repository was not changed.

## Policy checkpoints and rollout archive

- [Selected V11 Scratch-40K + TE (90% on 300 matched starts)](https://huggingface.co/oniaaa/act-cup-stacking-v11-scratch-40k-te/tree/731983769a292c1f640eb7aec2d4d7d823ed6b88).
- [V11 FT-V10 +20K (91% on seed 43, TE off)](https://huggingface.co/DanielDo211/act-cup-stacking-v11-ft-v10-20k/tree/61c5fbfd974263d49cc1ff1df9768ad8e0dd557f).
- [V11 Scratch-40K, TE off](https://huggingface.co/DanielDo211/act-cup-stacking-v11-scratch-40k/tree/f3ae9a4f75fc871867ee403d0ee673593d4ce76e).
- [Multi-seed rollout archive (E11–E22)](https://huggingface.co/datasets/oniaaa/cup-stacking-eval-chung-hsi/tree/e2da176e70a497c4840c9da0c44bf4ba28915568).

## Recovery matched-frame checkpoint sweep (29 Dec)

| Additional updates | Success / 100 | Training loss | Grasp failures | Placement failures |
|---:|---:|---:|---:|---:|
| 5,000 | 38 | 0.082 | 32 | 20 |
| 10,000 | 44 | 0.071 | 20 | 25 |
| 15,000 | **77** | 0.068 | 16 | 4 |
| 20,000 | 40 | 0.068 | 51 | 7 |

The +20K comparison remains 40%, while +15K is best observed in this exploratory sweep using the same 100 seed-43 scenarios. It is not an independently validated best checkpoint. All four use TE off, horizon 100, four environments, 20 s at 60 Hz. Training: V10 10K initialization, seed 42, batch 4, learning rate 1e-5.

- [Checkpoint summary and source log hashes](cup_stacking/recovery_matched_sweep/summary.csv)
- [400 per-episode outcomes, scenario factors, instructions and first-unmet stage](cup_stacking/recovery_matched_sweep/episodes.csv)
- [Evaluation protocol, workload/scenario hashes, paired outcomes](cup_stacking/recovery_matched_sweep/protocol.json)
- [15K→20K transition counts](cup_stacking/recovery_matched_sweep/transition_15k_to_20k.csv)

The matched starts yielded 32 both successful, 45 only +15K, 8 only +20K, 15 neither. Of 45 losses, 38 first missed grasp at +20K. Exact two-sided McNemar p=2.37e-7 is descriptive/exploratory because checkpoint selection used these same scenarios. Logs were joined by episode ID, matched initial factors and instruction, and verified workload fingerprints. The CSV is an evidence extract, not a new rollout.

## Re-run workflow

- [Dataset construction and architecture](architecture.md)
- [LeRobot training configuration](lerobot_training.md)
- [Setup and evaluation instructions](getting_started.md)
- [Existing model/evaluation commands](cup_artifacts.md)
- [Prior fixed-step ablations and Mixed-260 checkpoint sweep](report_outline.md)

Example dataset download (choose exact revision from the links above):

```bash
hf download DanielDo211/cup-stacking-v11-recovery-matched --repo-type dataset \
  --revision ce537a99b4e78b094cf4f3f20d74ba1a8625bc4c \
  --local-dir datasets/DanielDo211/cup-stacking-v11-recovery-matched
```

For models, use pinned Hugging Face snapshots including config, normalization and weights, and the evaluation commands in cup_artifacts.md. For retraining, preserve the original data composition and train/eval seeds. This index does not release all historical optimizer states or all ablation weight checkpoints.
