#!/usr/bin/env bash
# E9: SmolVLA (450M; 100M trainable: action expert + projections, vision-language model frozen),
#     fine-tuned from the pretrained lerobot/smolvla_base. Same data and augmentation as E6/E7/E8
#     (v2 + brightness/contrast). SmolVLA's own training preset (AdamW 1e-4, cosine with warmup),
#     batch 64, 20k steps (LeRobot's SmolVLA fine-tuning recipe; about 3.5 passes over v2).
#     outputs/smolvla_base_franka is smolvla_base with config.json's input/output features set to this
#     repo's contract (front + wrist cameras, 9-value state, 8-value action). With --policy.path=lerobot/smolvla_base
#     and --policy.input_features, LeRobot merges the base's camera1-3 into the features and rollout then
#     looks for cameras that do not exist.
#     Question: is GR00T's 4% specific to GR00T, or do VLAs in general trail ACT on this task?
# Waits for outputs/run_E8.sh to finish, then: training, 100-episode rollout (seed 42), 8 recorded episodes,
# phone videos next to E6 and E8.
# Start:  nohup bash outputs/run_E9.sh > logs/run_E9.log 2>&1 &
# Stop:   pkill -f run_E9.sh; pkill -f job_name=E9_smolvla; pkill -f scripts/rollout.py; pkill -f rollout_record.py
# Re-run the start line after a crash: a finished step is skipped, training resumes from its last checkpoint.
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
mkdir -p logs
say() { echo "$(date '+%F %T') $*"; }
OUT=outputs/train/E9_smolvla
STEPS=20000
finished() { grep -q "\"step\": $STEPS\$" "$OUT/checkpoints/last/training_state/training_step.json" 2>/dev/null; }
avail_gb() { awk '/MemAvailable/ {printf "%d", $2/1048576}' /proc/meminfo; }

# 1. Wait for E8 and anything else heavy to finish, and for enough free RAM.
if pgrep -f "^bash outputs/run_E8.sh" >/dev/null; then say "waiting for outputs/run_E8.sh to finish"; fi
while pgrep -f "^bash outputs/run_E8.sh" >/dev/null; do sleep 60; done
while pgrep -f "lerobot-train|scripts/rollout.py|rollout_record.py" >/dev/null || [ "$(avail_gb)" -lt 16 ]; do
  sleep 60
done
say "machine is free ($(avail_gb) GB RAM available)"

DATA="--dataset.repo_id=Abner0501/cup_stacking_sm_v2 --dataset.root=datasets/Abner0501/cup_stacking_sm_v2 --dataset.video_backend=pyav"
COMMON="--policy.device=cuda --policy.push_to_hub=false --wandb.enable=true --wandb.disable_artifact=true --wandb.project=cup_stacking"
AUG=(--dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=2
     '--dataset.image_transforms.tfs={"brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.6, 1.2]}}, "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.8, 1.2]}}}')

# 2. Training.
if finished; then
  say "E9 training already finished"
elif [ -L "$OUT/checkpoints/last" ]; then
  ckpt=$(readlink -f "$OUT/checkpoints/last")
  say "E9 resumes from $ckpt"
  .venv/bin/lerobot-train --resume=true --config_path="$ckpt/pretrained_model/train_config.json" >> logs/train_E9.log 2>&1
else
  if [ -e "$OUT" ]; then mv "$OUT" "${OUT}_crashed_$(date +%Y%m%d_%H%M)"; say "moved a leftover $OUT aside"; fi
  say "E9 starts from step 0"
  .venv/bin/lerobot-train $DATA $COMMON "${AUG[@]}" --policy.path=outputs/smolvla_base_franka \
    --batch_size=64 --num_workers=6 --steps=$STEPS --save_freq=5000 \
    --output_dir=$OUT --job_name=E9_smolvla > logs/train_E9.log 2>&1
fi
finished || { say "E9 training did not finish; stopping (see logs/train_E9.log)"; exit 1; }
say "E9 training finished"

# 3. Rollout, 100 episodes, seed 42 (same episodes as every other experiment).
if grep -q " E9_n100 \[Evaluation\] Final" logs/rollout_summary_round2.txt 2>/dev/null; then
  say "E9 rollout already done"
else
  bash outputs/run_round2_rollouts.sh E9
fi

# 4. Videos of episodes 0-7, then phone videos next to E6 and E8.
if ls outputs/videos/E9/ep007_*.mp4 >/dev/null 2>&1; then
  say "E9 videos already recorded"
else
  rm -rf outputs/videos/E9
  ONLY=E9 bash outputs/run_record_videos.sh
fi
.venv-sim/bin/python -I outputs/make_phone_video.py --episodes 0 2 4 --variants E6 E8 E9 \
  --labels "E6 ACT" "E8 GR00T, vision unfrozen" "E9 SmolVLA" --name E6_vs_E8_vs_E9
say "all done"
