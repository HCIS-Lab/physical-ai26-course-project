#!/usr/bin/env bash
# Round 2 restart after the machine crash on 12-23 18:03 (E5 stopped at step 82.6k, E6 at 73.3k, E7 at 4.1k).
#  1. E5 and E6 resume from their last checkpoint (80k, 60k). E7 (GR00T) had no checkpoint yet, so it starts again
#     from step 0 with the same settings, except a checkpoint every 2,500 steps instead of 5,000 (14.5 GB each).
#  2. When E5 and E6 have finished: ACT rollouts E6, E5, E1 (100 episodes each, seed 42) while E7 keeps training.
#  3. When E7 has finished: E7 rollout.
# Safe to start again after another crash: finished runs are skipped, runs with a checkpoint resume from it.
# Start:  nohup bash outputs/run_round2_resume.sh > logs/round2_resume.log 2>&1 &
# Watch:  cat logs/round2_resume.log logs/rollout_summary_round2.txt
#         tr '\r' '\n' < logs/train_E7.log | grep "step:" | tail -1     (logs/train_E5_resume.log, logs/train_E6_resume.log)
# Stop:   pkill -f run_round2_; pkill -f lerobot-train; pkill -f scripts/rollout.py
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
mkdir -p logs
TRAIN=.venv/bin/lerobot-train
STAMP=$(date +%Y%m%d_%H%M)
say() { echo "$(date '+%F %T') $*"; }
mem_gb() { awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo; }
# finished DIR STEPS: the last checkpoint is the final step
finished() { grep -q "\"step\": $2\$" "$1/checkpoints/last/training_state/training_step.json" 2>/dev/null; }

DATA="--dataset.repo_id=Abner0501/cup_stacking_sm_v2 --dataset.root=datasets/Abner0501/cup_stacking_sm_v2 --dataset.video_backend=pyav"
COMMON="--policy.device=cuda --policy.push_to_hub=false --wandb.enable=true --wandb.disable_artifact=true --wandb.project=cup_stacking"
AUG=(--dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=2
     '--dataset.image_transforms.tfs={"brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.6, 1.2]}}, "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.8, 1.2]}}}')
E7_FRESH=($DATA $COMMON "${AUG[@]}" --policy.type=groot --batch_size=16 --steps=30000 --save_freq=2500
          --use_policy_training_preset=false
          --optimizer.type=adamw --optimizer.lr=1e-4 '--optimizer.betas=[0.95,0.999]' --optimizer.eps=1e-8
          --optimizer.weight_decay=1e-5 --optimizer.grad_clip_norm=10.0
          --scheduler.type=cosine_decay_with_warmup --scheduler.num_warmup_steps=1500 --scheduler.num_decay_steps=30000
          --scheduler.peak_lr=1e-4 --scheduler.decay_lr=1e-5
          --output_dir=outputs/train/E7_groot_v2 --job_name=E7_groot_v2)

declare -A PID
# launch ID DIR STEPS [fresh args...]: skip if finished, resume if there is a checkpoint, otherwise start from step 0
launch() {
  local e=$1 dir=$2 steps=$3; shift 3
  if finished "$dir" "$steps"; then
    say "$e already finished ($steps steps)"
  elif [ -L "$dir/checkpoints/last" ]; then
    local ck="$dir/checkpoints/$(readlink "$dir/checkpoints/last")"
    say "$e resumes from $ck (log logs/train_${e}_resume.log)"
    echo "===== $(date '+%F %T') resume from $ck" >> "logs/train_${e}_resume.log"
    $TRAIN --resume=true --config_path="$ck/pretrained_model/train_config.json" >> "logs/train_${e}_resume.log" 2>&1 &
    PID[$e]=$!
  elif [ $# -gt 0 ]; then
    if [ -e "$dir" ]; then   # leftover of a run that crashed before its first checkpoint
      mv "$dir" "${dir}_crashed_$STAMP"
      [ -f "logs/train_$e.log" ] && mv "logs/train_$e.log" "logs/train_${e}_crashed_$STAMP.log"
      say "$e moved its leftover folder to ${dir}_crashed_$STAMP"
    fi
    say "$e starts from step 0 (log logs/train_$e.log)"
    $TRAIN "$@" > "logs/train_$e.log" 2>&1 &
    PID[$e]=$!
  else
    say "$e has no checkpoint and no start command: skipped"
  fi
}

say "phase 1: training (RAM available $(mem_gb) GB)"
launch E5 outputs/train/E5_act_v2 100000
launch E6 outputs/train/E6_act_v2_aug 100000
launch E7 outputs/train/E7_groot_v2 30000 "${E7_FRESH[@]}"

for e in E5 E6; do [ -n "${PID[$e]:-}" ] && wait "${PID[$e]}"; done
ROLL=()
for x in E6:E6_act_v2_aug E5:E5_act_v2; do
  e=${x%%:*}
  if finished "outputs/train/${x#*:}" 100000; then ROLL+=("$e"); say "$e training finished"
  else say "WARNING: $e did not reach step 100000, no rollout for it (see logs/train_${e}_resume.log)"; fi
done
ROLL+=(E1)

# One rollout needs about 11-13 GB of RAM on top of E7; wait for it rather than risk the OOM killer.
e7_alive() { [ -n "${PID[E7]:-}" ] && kill -0 "${PID[E7]}" 2>/dev/null; }
waited=0
while [ "$(mem_gb)" -lt 12 ] && e7_alive; do
  [ $waited -eq 0 ] && say "waiting for 12 GB of free RAM before the rollouts (now $(mem_gb) GB)"
  waited=1; sleep 60
done
say "phase 2: rollouts ${ROLL[*]} (RAM available $(mem_gb) GB)"
bash outputs/run_round2_rollouts.sh "${ROLL[@]}"

if [ -n "${PID[E7]:-}" ]; then
  say "phase 3: waiting for E7 training"
  wait "${PID[E7]}"
fi
if finished outputs/train/E7_groot_v2 30000; then
  say "E7 training finished; phase 3: rollout E7"
  bash outputs/run_round2_rollouts.sh E7
else
  say "WARNING: E7 did not reach step 30000, no rollout for it (see logs/train_E7.log)"
fi
say "all done"
