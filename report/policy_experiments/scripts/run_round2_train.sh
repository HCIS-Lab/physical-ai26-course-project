#!/usr/bin/env bash
# Round 2 training on dataset v2 (Abner0501/cup_stacking_sm_v2, 462 episodes). Runs E5, E6, E7 at the same time.
# Start:  nohup bash outputs/run_round2_train.sh > logs/round2_train.log 2>&1 &
# Watch:  tr '\r' '\n' < logs/train_E7.log | grep "step:" | tail -1      (E5 / E6 / E7)
# Stop:   pkill -f run_round2_train.sh; pkill -f "job_name=E[567]_"
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
source .venv/bin/activate
mkdir -p logs

DATA="--dataset.repo_id=Abner0501/cup_stacking_sm_v2 --dataset.root=datasets/Abner0501/cup_stacking_sm_v2 --dataset.video_backend=pyav"
COMMON="--policy.device=cuda --policy.push_to_hub=false --wandb.enable=true --wandb.disable_artifact=true --wandb.project=cup_stacking"
# Brightness/contrast augmentation: rollout frames (1 environment) are ~0.69x as bright on the table as the median v1 frame.
# No affine/rotation: the cameras are fixed in the sim and the task needs 2 cm precision.
AUG=(--dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=2
     '--dataset.image_transforms.tfs={"brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.6, 1.2]}}, "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.8, 1.2]}}}')
ACT="--policy.type=act --policy.chunk_size=100 --policy.n_action_steps=100 --batch_size=8 --steps=100000 --save_freq=20000"

echo "$(date '+%F %T') start E5 E6 E7"

# E5: ACT, v2, every other setting as in E1 -> E1 vs E5 = effect of the v2 data alone
lerobot-train $DATA $COMMON $ACT \
  --output_dir=outputs/train/E5_act_v2 --job_name=E5_act_v2 > logs/train_E5.log 2>&1 &

# E6: ACT, v2 + brightness/contrast augmentation -> E5 vs E6 = effect of the augmentation
lerobot-train $DATA $COMMON $ACT "${AUG[@]}" \
  --output_dir=outputs/train/E6_act_v2_aug --job_name=E6_act_v2_aug > logs/train_E6.log 2>&1 &

# E7: GR00T N1.5, v2 + augmentation, batch 16 (2x E3), 30k steps (= 480k samples, 2x E3),
#     cosine LR 1e-4 -> 1e-5 over the whole run (E3's preset reached 1e-5 at step 10k), 5% warmup
lerobot-train $DATA $COMMON "${AUG[@]}" --policy.type=groot --batch_size=16 --steps=30000 --save_freq=5000 \
  --use_policy_training_preset=false \
  --optimizer.type=adamw --optimizer.lr=1e-4 '--optimizer.betas=[0.95,0.999]' --optimizer.eps=1e-8 \
  --optimizer.weight_decay=1e-5 --optimizer.grad_clip_norm=10.0 \
  --scheduler.type=cosine_decay_with_warmup --scheduler.num_warmup_steps=1500 --scheduler.num_decay_steps=30000 \
  --scheduler.peak_lr=1e-4 --scheduler.decay_lr=1e-5 \
  --output_dir=outputs/train/E7_groot_v2 --job_name=E7_groot_v2 > logs/train_E7.log 2>&1 &

wait
echo "$(date '+%F %T') all finished"
for e in E5 E6 E7; do echo "$e: $(tr '\r' '\n' < logs/train_$e.log | grep -a -E 'End of training|Error|Traceback' | tail -1)"; done
