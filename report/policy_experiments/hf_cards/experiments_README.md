---
library_name: lerobot
pipeline_tag: robotics
tags:
- robotics
- lerobot
- act
- diffusion-policy
- smolvla
- gr00t
- isaac-sim
- cup-stacking
datasets:
- Abner0501/cup_stacking_sm_v2
---

# Cup stacking: the four policies trained on dataset v2

The four policy families compared for the course's Isaac Sim cup stacking task (Franka; blue cup onto pink cup).
All four were trained on [`Abner0501/cup_stacking_sm_v2`](https://huggingface.co/datasets/Abner0501/cup_stacking_sm_v2)
with the same brightness/contrast augmentation, using LeRobot 0.4.4. The best one, ACT (98/100), is the submission
policy; the same checkpoint is also at the root of
[`Briannnnnnn/cup_stacking_act_e6`](https://huggingface.co/Briannnnnnn/cup_stacking_act_e6), so it can be
downloaded on its own.

| Folder | Policy | `--policy_type` | Public eval (100 episodes, seed 42) |
|---|---|---|---|
| `E6_act_v2_aug/` | ACT | `lerobot-act` | **98/100** |
| `E10_diffusion_v2_aug/` | Diffusion Policy (DDIM, 10 inference steps) | `lerobot-diffusion` | 52/100 |
| `E9_smolvla/` | SmolVLA, fine-tuned from `lerobot/smolvla_base` | `lerobot-smolvla` | 37/100 |
| `E7_groot_v2/` | GR00T N1.5 (vision and language frozen) | `lerobot-groot` | 4/100 |

Each folder holds the checkpoint as LeRobot saved it, including `train_config.json` with the full settings.

- GR00T loads `nvidia/GR00T-N1.5-3B` and SmolVLA loads its SmolVLM2 backbone from the Hub on first use.
- In this task, Diffusion, SmolVLA and GR00T mostly fail by closing the gripper 2–3 cm off the cup (the margin is
  about ±1.6 cm).
- SmolVLA also flips its gripper open and closed around the grasp.

## Run one

From the root of the course repository, in the simulator environment:

```bash
hf download Briannnnnnn/cup_stacking_policy_experiments --include "E10_diffusion_v2_aug/*" \
  --local-dir checkpoints/experiments --repo-type model
source scripts/sim_env.sh
python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-diffusion \
  --policy_checkpoint_path=checkpoints/experiments/E10_diffusion_v2_aug \
  --device=cuda --enable_cameras --headless --eval_rounds=100 --seed=42
```

Full experiment log, rollout logs and code: https://github.com/abner0501/physical-final-project
(`report/policy_experiments/README.md`).
