#!/usr/bin/env bash
# Round 2 rollouts, one experiment after another (only one rollout fits in RAM at a time).
# Start:  nohup bash outputs/run_round2_rollouts.sh E6 E5 E1 E7 > logs/round2_rollouts.log 2>&1 &
# Watch:  cat logs/rollout_summary_round2.txt; grep -a "round done" logs/rollout_E6_n100.log | tail -1
# Stop:   pkill -f run_round2_rollouts.sh; pkill -f scripts/rollout.py
# Same seed 42 as round 1, so episodes 0-49 have the same cup positions, light and wording as the round 1 logs.
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
source scripts/sim_env.sh
mkdir -p logs

declare -A TYPE=([E1]=lerobot-act [E2]=lerobot-diffusion [E3]=lerobot-groot
                 [E5]=lerobot-act [E6]=lerobot-act [E7]=lerobot-groot [E8]=lerobot-groot [E9]=lerobot-smolvla [E10]=lerobot-diffusion)
declare -A DIR=([E1]=outputs/train/E1_act [E2]=outputs/train/E2_diffusion [E3]=outputs/train/E3_groot
                [E5]=outputs/train/E5_act_v2 [E6]=outputs/train/E6_act_v2_aug [E7]=outputs/train/E7_groot_v2 [E8]=outputs/train/E8_groot_visual [E9]=outputs/train/E9_smolvla [E10]=outputs/train/E10_diffusion_v2_aug)
ROUNDS=${ROUNDS:-100}   # episodes per experiment; override with ROUNDS=50 bash outputs/run_round2_rollouts.sh ...

for e in "$@"; do
  [ -z "${TYPE[$e]}" ] && { echo "unknown experiment $e"; continue; }
  name="${e}_n${ROUNDS}"
  echo "$(date '+%F %T') $name start"
  python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type="${TYPE[$e]}" \
    --policy_checkpoint_path="${DIR[$e]}/checkpoints/last/pretrained_model" \
    --device=cuda --enable_cameras --headless --eval_rounds="$ROUNDS" --seed=42 > "logs/rollout_$name.log" 2>&1
  f=$(grep -a -o "per-episode log written to [^;]*" "logs/rollout_$name.log" | awk '{print $NF}')
  [ -n "$f" ] && cp "$f" "logs/rollout_$name.jsonl"
  echo "$(date '+%F %T') $name $(grep -a 'Final success rate' "logs/rollout_$name.log" || echo "no final success rate: see logs/rollout_$name.log")" | tee -a logs/rollout_summary_round2.txt
done
