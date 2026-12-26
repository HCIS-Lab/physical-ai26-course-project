#!/usr/bin/env bash
# E9 + gripper filter (analysis only): the trained E9 SmolVLA checkpoint, unchanged, with its gripper command
# debounced at inference by outputs/gripper_filter.py: close after 3 "close" steps in a row, open only after 30
# "open" steps in a row (0.05 s / 0.5 s). Arm joints untouched. 100 episodes, seed 42 (same episodes as E9),
# videos for episodes 0-7 and action logs for all 100 in outputs/videos/E9_grip.
# Question: is the gripper flicker at the grasp what keeps E9 at 37%?
# Start:  nohup bash outputs/run_E9_grip.sh > logs/run_E9_grip.log 2>&1 &
# Stop:   pkill -f run_E9_grip.sh; then stop its rollout_record.py by pid
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
source scripts/sim_env.sh >/dev/null 2>&1
mkdir -p logs
say() { echo "$(date '+%F %T') $*"; }
name=E9grip_n100
out=outputs/videos/E9_grip
if grep -q " $name \[Evaluation\] Final" logs/rollout_summary_round2.txt 2>/dev/null; then
  say "$name already done"
else
  rm -rf "$out"
  mkdir -p "$out"
  say "$name start"
  python outputs/rollout_record.py --record_dir "$out" --label "E9 SmolVLA + gripper filter (close 3 / open 30 steps)" \
    --gripper_filter 3,30 --video_eps 8 -- \
    --task=eval/cup_stacking_eval.py --policy_type=lerobot-smolvla \
    --policy_checkpoint_path=outputs/train/E9_smolvla/checkpoints/last/pretrained_model \
    --device=cuda --enable_cameras --headless --eval_rounds=100 --seed=42 > "logs/rollout_$name.log" 2>&1
  f=$(grep -a -o "per-episode log written to [^;]*" "logs/rollout_$name.log" | awk '{print $NF}')
  [ -n "$f" ] && cp "$f" "logs/rollout_$name.jsonl"
  echo "$(date '+%F %T') $name $(grep -a 'Final success rate' "logs/rollout_$name.log" || echo "no final success rate: see logs/rollout_$name.log")" | tee -a logs/rollout_summary_round2.txt
fi
.venv-sim/bin/python -I outputs/make_phone_video.py --episodes 0 2 4 6 --variants E6 E9 E9_grip \
  --labels "E6 ACT" "E9 SmolVLA" "E9 SmolVLA + gripper filter" --name E6_vs_E9_vs_E9grip
say "all done"
