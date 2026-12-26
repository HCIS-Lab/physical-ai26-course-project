#!/usr/bin/env bash
# Record 8 rollout episodes (seed 42, episodes 0-7) per variant as videos into outputs/videos/<name>/.
#   nohup bash outputs/run_record_videos.sh > logs/record_videos.log 2>&1 &
cd "$(dirname "$0")/.." || exit 1  # repo root (this script lives in outputs/)
source scripts/sim_env.sh >/dev/null 2>&1
ROUNDS=${ROUNDS:-8}
rec() {  # name label policy_type checkpoint_dir [groot_fix]
  local name=$1 label=$2 type=$3 ckpt=$4 fix=${5:-}
  local out=outputs/videos/$name
  mkdir -p "$out"
  local before; before=$(ls outputs/rollout/ 2>/dev/null)
  echo "$(date '+%F %T') start $name"
  python outputs/rollout_record.py --record_dir "$out" --label "$label" ${fix:+--groot_fix "$fix"} -- \
    --task=eval/cup_stacking_eval.py --policy_type="$type" \
    --policy_checkpoint_path="$ckpt/checkpoints/last/pretrained_model" \
    --device=cuda --enable_cameras --headless --eval_rounds="$ROUNDS" --seed=42 > "$out/run.log" 2>&1
  local new; new=$(comm -13 <(echo "$before") <(ls outputs/rollout/) | grep jsonl | tail -1)
  [ -n "$new" ] && mv "outputs/rollout/$new" "$out/rollout.jsonl"
  echo "$(date '+%F %T') done $name: $(grep -a 'Final success' "$out/run.log" | tail -1)"
}
# Pick variants with ONLY=..., e.g. ONLY="E8" bash outputs/run_record_videos.sh
want() { [ -z "${ONLY:-}" ] || [[ " $ONLY " == *" $1 "* ]]; }
want E7_raw && rec E7_raw "E7 GR00T (as in rollout)" lerobot-groot outputs/train/E7_groot_v2
want E7_fix && rec E7_fix "E7 GR00T + fix (avg 8 samples + line fit)" lerobot-groot outputs/train/E7_groot_v2 avg8+line
want E6 && rec E6 "E6 ACT (v2 + aug)" lerobot-act outputs/train/E6_act_v2_aug
want E8 && rec E8 "E8 GR00T, vision unfrozen" lerobot-groot outputs/train/E8_groot_visual
want E9 && rec E9 "E9 SmolVLA (from smolvla_base)" lerobot-smolvla outputs/train/E9_smolvla
want E10 && rec E10 "E10 Diffusion (v2 + aug)" lerobot-diffusion outputs/train/E10_diffusion_v2_aug
echo "$(date '+%F %T') all done"
