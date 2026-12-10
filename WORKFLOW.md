# Cup Stacking Workflow

Run all commands from the project root.
Use the same task configuration and different random seeds across machines.

## 1. Generate Data

### 1.1 Set dataset information

```bash
export HF_USER=YourHFUserName
export DATASET_ID=$HF_USER/cup-stacking-script-v6
export SEED=100
```

Use your own HF username and assigned seed (100, 200, 300, or 400).

### 1.2 Enter simulator environment

```bash
make launch-sim
```

### 1.3 Generate demonstrations

```bash
python scripts/datagen/generate.py \
    --task HCIS-CupStacking-SingleArm-v0 \
    --num_demos 200 \
    --num_envs 1 \
    --device cuda \
    --enable_cameras \
    --headless \
    --seed $SEED \
    --record \
    --use_lerobot_recorder \
    --lerobot_dataset_repo_id $DATASET_ID
```

200 means attempts, not successful demonstrations.

## 2. Verify Dataset

### 2.1 Exit simulator environment

```bash
exit
```

### 2.2 Enter general environment

```bash
make launch-gen
```

### 2.3 Prepare specifications (One-time)

Use the configured specifications in `specs/team_v1/`.
If missing, copy the templates from `specs/cup_stacking/`
and fill in their TODO values before verification.

### 2.4 Ingest dataset

```bash
python scripts/store.py ingest \
    --dataset datasets/$DATASET_ID
```

Repeat whenever the dataset changes.

### 2.5 Verify dataset

```bash
python scripts/store.py verify \
    --store stores/$(basename "$DATASET_ID") \
    --spec specs/team_v1/object_pose.ttl \
           specs/team_v1/image_augmentation.ttl \
           specs/team_v1/object_property.ttl
```

Repeat after every ingest or specification change.

### 2.6 View results (Optional)

```bash
xdg-open stores/$(basename "$DATASET_ID")/figures/
```

## 3. Upload Dataset (Optional)

### 3.1 Login (if needed)

```bash
hf auth login
```

### 3.2 Upload to Hugging Face

```bash
hf upload $DATASET_ID \
    datasets/$DATASET_ID \
    --repo-type dataset
```

Use a public repository if public sharing is permitted.

## 4. Download Dataset (Optional)

Skip if the dataset already exists locally.

```bash
hf download DanielDo211/cup-stacking-v6 \
    --repo-type dataset \
    --local-dir datasets/DanielDo211/cup-stacking-v6
```

Replace the repository ID with your teammate's dataset ID.

## 5. Merge Local Datasets (Optional)

Skip this section if training on a single dataset.

### 5.1 List local datasets

```bash
find datasets -name info.json
```

### 5.2 Merge datasets

```bash
python scripts/merge_datasets.py \
    --candidate-paths \
        datasets/DanielDo211/cup-stacking-v6 \
        datasets/member2/cup-stacking-v1 \
    --output-repo-id $HF_USER/cup-stacking-master-v1
```

Replace candidate paths with existing local directories.
Do not merge overlapping versions of the same dataset.

### 5.3 Select merged dataset

```bash
export DATASET_ID=$HF_USER/cup-stacking-master-v1
```

Repeat Steps 2.4 and 2.5 to verify the merged dataset.
Use Step 3.2 if you want to upload it.

## 6. Train Model

Choose one model or train both in the general environment.

### 6.1 Diffusion Policy

```bash
lerobot-train \
    --dataset.repo_id=$DATASET_ID \
    --dataset.root=datasets/$DATASET_ID \
    --policy.type=diffusion \
    --policy.device=cuda \
    --policy.push_to_hub=false \
    --batch_size=2 \
    --steps=30000 \
    --save_freq=5000 \
    --output_dir=outputs/train/diffusion_v1 \
    --job_name=diffusion_v1 \
    --wandb.enable=false
```

### 6.2 SmolVLA

```bash
lerobot-train \
    --dataset.repo_id=$DATASET_ID \
    --dataset.root=datasets/$DATASET_ID \
    --policy.type=smolvla \
    --policy.device=cuda \
    --policy.push_to_hub=false \
    --batch_size=1 \
    --steps=30000 \
    --save_freq=5000 \
    --output_dir=outputs/train/smolvla_v1 \
    --job_name=smolvla_v1 \
    --wandb.enable=false
```

Use a new output directory for each training run.

## 7. Evaluate Model

### 7.1 Exit general environment

```bash
exit
```

### 7.2 Enter simulator environment

```bash
make launch-sim
```

### 7.3 Evaluate Diffusion Policy

```bash
python scripts/rollout.py \
    --task=eval/cup_stacking_eval.py \
    --policy_type=lerobot-diffusion \
    --policy_checkpoint_path=outputs/train/diffusion_v1/checkpoints/last/pretrained_model \
    --device=cuda \
    --enable_cameras \
    --headless \
    --eval_rounds=50 \
    --seed=42
```

### 7.4 Evaluate SmolVLA

```bash
python scripts/rollout.py \
    --task=eval/cup_stacking_eval.py \
    --policy_type=lerobot-smolvla \
    --policy_checkpoint_path=outputs/train/smolvla_v1/checkpoints/last/pretrained_model \
    --device=cuda \
    --enable_cameras \
    --headless \
    --eval_rounds=50 \
    --seed=42
```

Use the same evaluation seed for all models.
Results are saved in `outputs/rollout/`.
