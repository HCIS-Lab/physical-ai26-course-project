#!/usr/bin/env bash
# Held-out-seed check and temporal-ensembling (TE) ablation for the two V11 ACT releases.
#
# Run from the repository root on an RTX machine with the simulator installed (make install-sim):
#   bash scripts/eval_te_seeds.sh
# Override defaults with env vars, e.g.  SEEDS="7 123" MODELS="scratch" bash scripts/eval_te_seeds.sh
#
# For every model x seed it runs two rollouts on identical episodes:
#   base: released config, chunk 100, horizon 100, TE off  (the setting behind the reported 87/100)
#   te:   same weights, temporal_ensemble_coeff=0.01, n_action_steps=1 (re-plan every step)
# Then summarize with: python scripts/summarize_rollouts.py outputs/rollout/act-cup-stacking-v11-*.jsonl
set -euo pipefail

SEEDS=${SEEDS:-"42 7 123"}            # 42 = development seed; 7 and 123 = held-out checks
MODELS=${MODELS:-"scratch ft"}
ROUNDS=${ROUNDS:-100}
NUM_ENVS=${NUM_ENVS:-4}               # matches docs/cup_artifacts.md; keep it fixed across all runs
TE_COEFF=${TE_COEFF:-0.01}

declare -A REPO=(
  [scratch]=act-cup-stacking-v11-scratch-40k
  [ft]=act-cup-stacking-v11-ft-v10-20k
)
declare -A REV=(
  [scratch]=f3ae9a4f75fc871867ee403d0ee673593d4ce76e
  [ft]=61c5fbfd974263d49cc1ff1df9768ad8e0dd557f
)

hf_cli() { if command -v hf >/dev/null; then hf "$@"; else uv run hf "$@"; fi; }

# 1. Download each release at its exact revision and make a TE copy (weights shared, config edited).
for m in $MODELS; do
  base="checkpoints/${REPO[$m]}"
  if [ ! -f "$base/model.safetensors" ]; then
    hf_cli download "DanielDo211/${REPO[$m]}" --revision "${REV[$m]}" --local-dir "$base"
  fi
  te="${base}-te"
  if [ ! -f "$te/config.json" ]; then
    mkdir -p "$te"
    for f in "$base"/*; do ln -sf "$(realpath "$f")" "$te/$(basename "$f")"; done
    rm "$te/config.json"
    python3 - "$base/config.json" "$te/config.json" "$TE_COEFF" <<'PY'
import json, sys
src, dst, coeff = sys.argv[1], sys.argv[2], float(sys.argv[3])
cfg = json.load(open(src))
cfg["temporal_ensemble_coeff"] = coeff
cfg["n_action_steps"] = 1
json.dump(cfg, open(dst, "w"), indent=4)
PY
  fi
done

# 2. Enter the simulator environment unless it is already active.
if [[ "${VIRTUAL_ENV:-}" != *".venv-sim"* ]]; then
  # shellcheck disable=SC1091
  source scripts/sim_env.sh
fi

mkdir -p outputs/rollout/console
run() {  # run <checkpoint dir> <seed> <extra flags...>
  local ckpt=$1 seed=$2; shift 2
  local tag; tag="$(basename "$ckpt")_s${seed}"
  echo "=== $tag ==="
  python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-act \
    --policy_checkpoint_path="$ckpt" --device=cuda --enable_cameras --headless \
    --eval_rounds="$ROUNDS" --num_envs="$NUM_ENVS" --seed="$seed" --cup-stages "$@" \
    2>&1 | tee "outputs/rollout/console/${tag}_$(date +%Y%m%d-%H%M%S).log"
}

# 3. Seed-major order: the seed-42 pairs (most informative) finish first.
for seed in $SEEDS; do
  for m in $MODELS; do
    run "checkpoints/${REPO[$m]}" "$seed" --policy_action_horizon=100
    run "checkpoints/${REPO[$m]}-te" "$seed"      # TE forbids overriding the horizon
  done
done

python3 scripts/summarize_rollouts.py outputs/rollout/act-cup-stacking-v11-*.jsonl
