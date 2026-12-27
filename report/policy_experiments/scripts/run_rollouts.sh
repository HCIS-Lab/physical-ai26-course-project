#!/usr/bin/env bash
# Run the E1, E2 and E3 rollouts one after another: 50 episodes each, seed 42, one environment.
# Start:  nohup bash outputs/run_rollouts.sh > logs/rollout_all.log 2>&1 &
# Output: logs/rollout_E*.log (full output), logs/rollout_E*.jsonl (per-episode log for B), logs/rollout_summary.txt
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
source scripts/sim_env.sh
mkdir -p logs

run() {  # $1 = experiment id, $2 = --policy_type, $3 = training output folder
  echo "$(date '+%F %T') $1 start"
  python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type="$2" \
    --policy_checkpoint_path="$3/checkpoints/last/pretrained_model" \
    --device=cuda --enable_cameras --headless --eval_rounds=50 --seed=42 > "logs/rollout_$1.log" 2>&1
  f=$(grep -a -o "per-episode log written to [^;]*" "logs/rollout_$1.log" | awk '{print $NF}')
  [ -n "$f" ] && cp "$f" "logs/rollout_$1.jsonl"
  echo "$(date '+%F %T') $1 $(grep -a 'Final success rate' "logs/rollout_$1.log" || echo 'no final success rate: see logs/rollout_'"$1"'.log')" | tee -a logs/rollout_summary.txt
}

run E1 lerobot-act       outputs/train/E1_act
run E2 lerobot-diffusion outputs/train/E2_diffusion
run E3 lerobot-groot     outputs/train/E3_groot
