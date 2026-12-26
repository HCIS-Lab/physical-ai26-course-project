#!/usr/bin/env bash
# E8: GR00T N1.5 like E7 (v2 + brightness/contrast aug, batch 16, 30k steps, cosine 1e-4 -> 1e-5),
#     but with the vision encoder unfrozen (--policy.tune_visual=true): 1.50B trainable params instead of 1.07B.
#     Question: is GR00T's 5-8 cm grasp error a vision (localization) problem?
# Then: 100-episode rollout (seed 42), 8 recorded episodes, phone videos next to E6 and E7.
# Start:  nohup bash outputs/run_E8.sh > logs/run_E8.log 2>&1 &
# Stop:   pkill -f run_E8.sh; pkill -f job_name=E8_groot_visual; pkill -f scripts/rollout.py; pkill -f rollout_record.py
# Re-run the start line after a crash: a finished step is skipped, training resumes from its last checkpoint.
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
mkdir -p logs
say() { echo "$(date '+%F %T') $*"; }
OUT=outputs/train/E8_groot_visual
STEPS=30000
finished() { grep -q "\"step\": $STEPS\$" "$OUT/checkpoints/last/training_state/training_step.json" 2>/dev/null; }

DATA="--dataset.repo_id=Abner0501/cup_stacking_sm_v2 --dataset.root=datasets/Abner0501/cup_stacking_sm_v2 --dataset.video_backend=pyav"
COMMON="--policy.device=cuda --policy.push_to_hub=false --wandb.enable=true --wandb.disable_artifact=true --wandb.project=cup_stacking"
AUG=(--dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=2
     '--dataset.image_transforms.tfs={"brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.6, 1.2]}}, "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.8, 1.2]}}}')

if finished; then
  say "E8 training already finished"
elif [ -L "$OUT/checkpoints/last" ]; then
  ckpt=$(readlink -f "$OUT/checkpoints/last")
  say "E8 resumes from $ckpt"
  .venv/bin/lerobot-train --resume=true --config_path="$ckpt/pretrained_model/train_config.json" >> logs/train_E8.log 2>&1
else
  if [ -e "$OUT" ]; then mv "$OUT" "${OUT}_crashed_$(date +%Y%m%d_%H%M)"; say "moved a leftover $OUT aside"; fi
  say "E8 starts from step 0"
  .venv/bin/lerobot-train $DATA $COMMON "${AUG[@]}" --policy.type=groot --policy.tune_visual=true \
    --batch_size=16 --steps=$STEPS --save_freq=5000 \
    --use_policy_training_preset=false \
    --optimizer.type=adamw --optimizer.lr=1e-4 '--optimizer.betas=[0.95,0.999]' --optimizer.eps=1e-8 \
    --optimizer.weight_decay=1e-5 --optimizer.grad_clip_norm=10.0 \
    --scheduler.type=cosine_decay_with_warmup --scheduler.num_warmup_steps=1500 --scheduler.num_decay_steps=30000 \
    --scheduler.peak_lr=1e-4 --scheduler.decay_lr=1e-5 \
    --output_dir=$OUT --job_name=E8_groot_visual > logs/train_E8.log 2>&1
fi
finished || { say "E8 training did not finish; stopping (see logs/train_E8.log)"; exit 1; }
say "E8 training finished"

if grep -q " E8_n100 \[Evaluation\] Final" logs/rollout_summary_round2.txt 2>/dev/null; then
  say "E8 rollout already done"
else
  bash outputs/run_round2_rollouts.sh E8
fi

if ls outputs/videos/E8/ep007_*.mp4 >/dev/null 2>&1; then
  say "E8 videos already recorded"
else
  rm -rf outputs/videos/E8
  ONLY=E8 bash outputs/run_record_videos.sh
fi
.venv-sim/bin/python -I outputs/make_phone_video.py --episodes 0 2 4 --variants E6 E7_raw E8 \
  --labels "E6 ACT" "E7 GR00T" "E8 GR00T, vision unfrozen" --name E6_vs_E7_vs_E8
say "all done"
