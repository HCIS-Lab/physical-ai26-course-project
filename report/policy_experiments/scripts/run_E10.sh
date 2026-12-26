#!/usr/bin/env bash
# E10: Diffusion Policy with E2's exact settings (100k steps, batch 8, DDIM with 10 inference steps, 2 observation
#      frames, horizon 16, 8 actions executed per chunk, ResNet-18 from scratch, seed 1000), but trained on v2 with
#      the same brightness/contrast augmentation as E6. E2 -> E10 changes only data + augmentation, like ACT's E1 -> E6.
#      Question: was Diffusion's 26% partly old data and the light gap, or is it the policy (gripper flicker)?
# Steps: training, 100-episode rollout (seed 42, same episodes as every other experiment), 8 recorded episodes,
# phone videos next to E6 and E9. The rollout waits until no other rollout (e.g. outputs/run_E9_grip.sh) is running.
# Start:  nohup bash outputs/run_E10.sh > logs/run_E10.log 2>&1 &
# Stop:   pkill -f run_E10.sh; pkill -f job_name=E10_diffusion; then stop its rollout by pid if one is running
# Re-run the start line after a crash: a finished step is skipped, training resumes from its last checkpoint.
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
mkdir -p logs
say() { echo "$(date '+%F %T') $*"; }
OUT=outputs/train/E10_diffusion_v2_aug
STEPS=100000
finished() { grep -q "\"step\": $STEPS\$" "$OUT/checkpoints/last/training_state/training_step.json" 2>/dev/null; }
avail_gb() { awk '/MemAvailable/ {printf "%d", $2/1048576}' /proc/meminfo; }

while [ "$(avail_gb)" -lt 10 ]; do sleep 60; done

DATA="--dataset.repo_id=Abner0501/cup_stacking_sm_v2 --dataset.root=datasets/Abner0501/cup_stacking_sm_v2 --dataset.video_backend=pyav"
COMMON="--policy.device=cuda --policy.push_to_hub=false --wandb.enable=true --wandb.disable_artifact=true --wandb.project=cup_stacking"
AUG=(--dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=2
     '--dataset.image_transforms.tfs={"brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.6, 1.2]}}, "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.8, 1.2]}}}')

# 1. Training.
if finished; then
  say "E10 training already finished"
elif [ -L "$OUT/checkpoints/last" ]; then
  ckpt=$(readlink -f "$OUT/checkpoints/last")
  say "E10 resumes from $ckpt"
  .venv/bin/lerobot-train --resume=true --config_path="$ckpt/pretrained_model/train_config.json" >> logs/train_E10.log 2>&1
else
  if [ -e "$OUT" ]; then mv "$OUT" "${OUT}_crashed_$(date +%Y%m%d_%H%M)"; say "moved a leftover $OUT aside"; fi
  say "E10 starts from step 0 ($(avail_gb) GB RAM available)"
  .venv/bin/lerobot-train $DATA $COMMON "${AUG[@]}" --policy.type=diffusion \
    --policy.noise_scheduler_type=DDIM --policy.num_inference_steps=10 \
    --batch_size=8 --num_workers=4 --steps=$STEPS --save_freq=20000 \
    --output_dir=$OUT --job_name=E10_diffusion_v2_aug > logs/train_E10.log 2>&1
fi
finished || { say "E10 training did not finish; stopping (see logs/train_E10.log)"; exit 1; }
say "E10 training finished"

# 2. Rollout, 100 episodes, seed 42. One rollout at a time.
while pgrep -f "scripts/rollout.py|rollout_record.py" >/dev/null; do sleep 60; done
if grep -q " E10_n100 \[Evaluation\] Final" logs/rollout_summary_round2.txt 2>/dev/null; then
  say "E10 rollout already done"
else
  bash outputs/run_round2_rollouts.sh E10
fi

# 3. Videos of episodes 0-7, then phone videos next to E6 and E9.
if ls outputs/videos/E10/ep007_*.mp4 >/dev/null 2>&1; then
  say "E10 videos already recorded"
else
  rm -rf outputs/videos/E10
  ONLY=E10 bash outputs/run_record_videos.sh
fi
.venv-sim/bin/python -I outputs/make_phone_video.py --episodes 0 2 4 6 --variants E6 E9 E10 \
  --labels "E6 ACT" "E9 SmolVLA" "E10 Diffusion (v2 + aug)" --name E6_vs_E9_vs_E10
say "all done"
