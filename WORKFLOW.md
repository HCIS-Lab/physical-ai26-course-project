# Cup Stacking Workflow

Run commands from the repository root. See [Getting started](docs/getting_started.md#3-step-0-set-up-the-machine) for machine requirements and cloud or container setup. Collection and rollout use camera rendering and require an RTX-capable NVIDIA GPU. Coordinate shared GPU time.

| Environment | Install once | Open shell | Use for |
| --- | --- | --- | --- |
| Simulator | `make install-sim` | `make launch-sim` | Collection and rollout |
| General | `make install-gen` | `make launch-gen` | Verification, Hugging Face, merging, and training |

The simulator shell runs Isaac Sim. The general shell handles dataset and training tools. Run `exit` before switching shells and set the example variables again in the new shell where you need them.

## 1. Collect demonstrations · Simulator

This command uses a scripted expert to demonstrate the task. Each recorded episode is one successful attempt. Replace the example username and dataset name with yours, and use your assigned seed (100, 200, 300, or 400). The seed controls random sampling. Different seeds let collectors sample different scenes while using the same task configuration.

```bash
DATASET_ID=your-hf-user/cup-stacking-script-v6
SEED=100

python scripts/datagen/generate.py \
  --task HCIS-CupStacking-SingleArm-v0 --num_demos 200 --num_envs 1 \
  --device cuda --enable_cameras --headless --seed "$SEED" \
  --record --use_lerobot_recorder --lerobot_dataset_repo_id "$DATASET_ID"
```

`--num_demos 200` runs 200 attempts. The recorder saves successful episodes in `datasets/$DATASET_ID`. See [Data collection](docs/data_collection.md) for teleoperation and recording options.

## 2. Inspect and verify · General

Watch a few recordings in the [dataset visualizer](docs/lerobot_dataset_visualizer.md) to check that the cup stacks correctly and that video and robot state look sensible. Then check **coverage**, which tells you which conditions the dataset includes across object poses, lighting, and object properties. A coverage gap tells you where to collect more examples.

`ingest` builds a local store from the dataset. `verify` checks that store against the team specs and generates plots.

```bash
DATASET_ID=your-hf-user/cup-stacking-script-v6
STORE="stores/${DATASET_ID##*/}"
SPECS=(specs/team_v1/object_pose.ttl specs/team_v1/image_augmentation.ttl specs/team_v1/object_property.ttl)

python scripts/store.py ingest --dataset "datasets/$DATASET_ID"
python scripts/store.py verify --store "$STORE" --spec "${SPECS[@]}"
```

Find the plots under `$STORE/figures/`. Ingest again after a dataset change and verify again after any dataset or spec change. If team specs are missing, copy the [cup stacking templates](specs/cup_stacking/) into `specs/team_v1/` and fill in their TODOs. See [Data verification](docs/data_verification.md).

## 3. Share or merge datasets · General, as needed

Authenticate with `hf auth login`. Upload a verified dataset to Hugging Face and record its revision so a teammate can download the exact version you used. For the download example, replace `SOURCE_ID` and `REVISION` with the values your teammate shares. Use a public repo when sharing is permitted.

```bash
hf upload "$DATASET_ID" "datasets/$DATASET_ID" --repo-type dataset

SOURCE_ID=teammate/cup-stacking-script-v6
REVISION=replace-with-dataset-commit-sha
hf download "$SOURCE_ID" --repo-type dataset --revision "$REVISION" \
  --local-dir "datasets/$SOURCE_ID"
```

Merge only if your training run needs multiple compatible datasets with distinct episodes. For example, you can combine recordings from two collectors who used the same task and data format with different seeds. Choose a new output ID for the merged dataset.

```bash
MERGED_ID=your-hf-user/cup-stacking-master-v1
python scripts/merge_datasets.py \
  --candidate-paths "datasets/$DATASET_ID" "datasets/$SOURCE_ID" \
  --output-repo-id "$MERGED_ID"
```

Set `DATASET_ID="$MERGED_ID"` and rerun step 2 from the `STORE=` line to verify the merged dataset. Keep its `merge_manifest.json` with the source revisions.

## 4. Train a policy · General

A policy is the model that takes observations, such as camera images and robot state, and predicts actions. Choose a fresh run name and set `DATASET_ID` to the verified dataset you intend to train on. This ACT example saves a checkpoint every 5,000 training steps, so you can evaluate the same run at different points in training.

```bash
POLICY=act
RUN=act_v8_new

lerobot-train \
  --dataset.repo_id="$DATASET_ID" --dataset.root="datasets/$DATASET_ID" \
  --policy.type="$POLICY" --policy.device=cuda --policy.push_to_hub=false \
  --policy.chunk_size=100 --policy.n_action_steps=100 \
  --batch_size=8 --num_workers=4 --steps=30000 --save_freq=5000 \
  --output_dir="outputs/train/$RUN" --job_name="$RUN" --wandb.enable=false
```

For Diffusion Policy or SmolVLA, use the model-specific flags in [LeRobot training](docs/lerobot_training.md#4-policies). Save the exact command, dataset revision, loss curve, and checkpoint path.

## 5. Evaluate a checkpoint · Simulator

A rollout runs the trained policy in simulation. Each trial starts from a reset scene and counts as a success if the blue cup gets within 2 cm of the pink cup along each horizontal axis and sits 8–10 cm above it. The timeout is 20 seconds. Use the course [evaluation config](eval/cup_stacking_eval.py) unchanged for official comparisons.

Set `CHECKPOINT` to the saved model you want to test. The **action horizon** controls how many predicted actions the robot executes before asking the policy for a new prediction. For example, a horizon of 20 asks the policy to check the scene more often than a horizon of 100.

```bash
CHECKPOINT=outputs/train/act_v8_new/checkpoints/010000/pretrained_model
python scripts/rollout.py \
  --task=eval/cup_stacking_eval.py --policy_type=lerobot-act \
  --policy_checkpoint_path="$CHECKPOINT" \
  --device=cuda --enable_cameras --headless \
  --eval_rounds=50 --num_envs=1 --seed=42 --policy_action_horizon=100
```

- This example uses ACT. For Diffusion Policy and SmolVLA, use `lerobot-diffusion` and `lerobot-smolvla`, respectively, and start with the checkpoint's horizon by omitting `--policy_action_horizon`.
- Use 50 trials and seed 42 for baselines. To isolate one change, match the eval config, seed, environment count, horizon, timeout, and trial count except for the variable under test.
- For visual debugging, use five trials, one environment, and omit `--headless`. For faster batch runs, try five environments on compatible hardware. The scenario sample can change with the environment count, so rerun the baseline under matching conditions.
- Report successful trials divided by completed trials and count aborted trials separately. Save the console output and JSONL from `outputs/rollout/`. Use held-out seeds for the final robustness check. See [Rollout](docs/rollout.md).

## 6. Diagnose and record · General

Use the verification store for the exact training dataset revision. Set `STORE` and `SPECS` as in step 2 and select the actual rollout log.

```bash
LOG=outputs/rollout/replace-with-actual-log.jsonl
python scripts/store.py compare --store "$STORE" --spec "${SPECS[@]}" --rollout-log "$LOG"
```

Use the comparison plots to see whether failures cluster in conditions with few training examples. For instance, if several failures occur with the cup far to the left and training coverage is thin there, collect more examples in that region and test the new policy under the same evaluation settings.

Archive the figures before the next comparison. Add the results, commands, and artifact links to the [performance tracker](PERFORMANCE_TRACKING.md) in your PR.
