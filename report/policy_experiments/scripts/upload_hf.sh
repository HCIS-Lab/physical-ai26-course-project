#!/usr/bin/env bash
# Upload the four policies trained on dataset v2 to Hugging Face, as public model repos:
#   $HF_USER/cup_stacking_act_e6                E6 ACT (the submission policy), at the repo root
#   $HF_USER/cup_stacking_policy_experiments    all four: E6 ACT, E10 Diffusion, E9 SmolVLA, E7 GR00T, one folder each
# Only each run's final pretrained_model is uploaded (not training_state), plus a model card per repo
# (outputs/hf_cards/). Re-running is safe: files already on the Hub are skipped.
#
# Needs a Hugging Face token with Write access in HF_TOKEN, for this shell only (nothing is saved):
#   read -s HF_TOKEN && export HF_TOKEN
#   bash outputs/upload_hf.sh
set -e
cd "$(dirname "$0")/.."  # repo root (this script lives in outputs/)
HF_USER=${HF_USER:-Briannnnnnn}
HF=.venv/bin/hf
[ -n "$HF_TOKEN" ] || { echo "HF_TOKEN is not set: run  read -s HF_TOKEN && export HF_TOKEN  first"; exit 1; }
E6=$HF_USER/cup_stacking_act_e6
EX=$HF_USER/cup_stacking_policy_experiments
ckpt() { echo "outputs/train/$1/checkpoints/last/pretrained_model"; }

echo "== $E6"
$HF upload "$E6" "$(ckpt E6_act_v2_aug)" . --repo-type model --commit-message "E6 ACT checkpoint (v2 + augmentation, 98/100)"
$HF upload "$E6" outputs/hf_cards/E6_README.md README.md --repo-type model --commit-message "Model card"

for e in E6_act_v2_aug E10_diffusion_v2_aug E9_smolvla E7_groot_v2; do
  echo "== $EX/$e ($(du -sh "$(ckpt $e)" | cut -f1))"
  $HF upload "$EX" "$(ckpt $e)" "$e" --repo-type model --commit-message "$e checkpoint"
done
$HF upload "$EX" outputs/hf_cards/experiments_README.md README.md --repo-type model --commit-message "Model card"

echo "done:"
echo "  https://huggingface.co/$E6"
echo "  https://huggingface.co/$EX"
