---
library_name: lerobot
pipeline_tag: robotics
tags:
- robotics
- lerobot
- act
- isaac-sim
- cup-stacking
datasets:
- Abner0501/cup_stacking_sm_v2
---

# ACT policy for cup stacking (E6)

Picks up the blue cup and places it on the pink cup with a Franka arm in the course's Isaac Sim cup stacking task.
Trained with [LeRobot](https://github.com/huggingface/lerobot) 0.4.4.

**Public eval: 98/100 episodes succeeded** (`eval/cup_stacking_eval.py`, seed 42, 95 % Wilson interval 93–99 %).

## Inputs and outputs

| Key | Shape | Content |
|---|---|---|
| `observation.images.front` | 3 × 480 × 640 | front camera |
| `observation.images.wrist` | 3 × 480 × 640 | wrist camera |
| `observation.state` | 9 | 7 arm joints + 2 finger joints |
| `action` | 8 | 7 arm joint targets + gripper (below 0 closes) |

ACT does not read the language instruction.

## Training

- Data: [`Abner0501/cup_stacking_sm_v2`](https://huggingface.co/datasets/Abner0501/cup_stacking_sm_v2), 462 episodes.
- ACT defaults: chunk of 100 actions, all executed; ResNet-18; VAE with KL weight 10; AdamW, learning rate 1e-5.
- 100,000 steps, batch 8, seed 1000.
- Image augmentation: `ColorJitter` brightness [0.6, 1.2] and contrast [0.8, 1.2], both every frame.
  It closes the gap to the eval scenes, which are about 0.7× as bright as the training frames.
  It raised success from 78–82 % (same policy without augmentation) to 98 %.
- Full settings: `train_config.json` in this repo.

## Run it

From the root of the course repository, in the simulator environment:

```bash
hf download Briannnnnnn/cup_stacking_act_e6 --local-dir checkpoints/cup_stacking_act_e6 --repo-type model
source scripts/sim_env.sh
python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-act \
  --policy_checkpoint_path=checkpoints/cup_stacking_act_e6 \
  --device=cuda --enable_cameras --headless --eval_rounds=100 --seed=42
```

## More

- Code, rollout logs and the full experiment log: https://github.com/abner0501/physical-final-project
  (`report/policy_experiments/README.md`).
- All four policies trained on the same data (this ACT, Diffusion Policy, SmolVLA, GR00T N1.5) in one repo:
  [`Briannnnnnn/cup_stacking_policy_experiments`](https://huggingface.co/Briannnnnnn/cup_stacking_policy_experiments).
