# Cup stacking datasets and ACT checkpoints

**Final report resource index:** [Public reproduction resources](reproduction.md) includes the exact V9, V10, V11, V12 and ablation datasets, pinned models, and the Recovery matched-frame checkpoint sweep evidence.

**To run the robot in simulation**, download either V11 checkpoint below. Each includes weights, configuration and normalization statistics. **To train a policy**, download the V11 full dataset, including its videos. You can skip the dataset for evaluation.

## Which checkpoint should I use?

Both policies learned from the same 417 episodes. The step counts refer to optimizer updates, not simulator frames. Links open the exact Hugging Face snapshots.

| ACT checkpoint | Starting point | When to use it |
| --- | --- | --- |
| [V11 FT-V10 · 20K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-ft-v10-20k/tree/61c5fbfd974263d49cc1ff1df9768ad8e0dd557f) | V10 fine-tuned policy at 10K, then 20K more updates on V11 | Reproduce the continued-training run. The release uses the 20K checkpoint from a 30K run. |
| [V11 scratch · 40K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-scratch-40k/tree/f3ae9a4f75fc871867ee403d0ee673593d4ce76e) | Fresh ACT head and ImageNet-pretrained ResNet18, trained for 40K updates on V11 | Use as a baseline without prior cup-policy training. |
| [V11 scratch · 40K + TE](https://huggingface.co/oniaaa/act-cup-stacking-v11-scratch-40k-te) | Same weights as scratch · 40K; `config.json` enables temporal ensembling (`temporal_ensemble_coeff=0.01`, `n_action_steps=1`) | **Best so far:** 270/300 (90.0%) over seeds 42, 7 and 123. Run it without `--policy_action_horizon`. |

Each model card reports **87 successful stacks in 100 simulated episodes** on the development seed used for checkpoint selection. On seeds 42, 7 and 123 the releases score 83.0% (scratch) and 85.0% (FT-V10), and scratch + TE scores 90.0%; see [the multi-seed evaluation](#multi-seed-evaluation). Both runs used training seed 42, batch size 4 and learning rate 0.00001. The update budgets differ, so this comparison cannot isolate the effect of initialization. Neither upload includes optimizer state for resuming training.

## Which dataset should I use?

All five datasets record at 60 Hz. Episode counts come from each snapshot’s `meta/info.json`.

| Dataset | Episodes | What distinguishes it |
| --- | ---: | --- |
| [V11 full](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-full/tree/dc9b1862b09d2f54183c4f7cb75a82136256ab6f) | 417 | Training set for both releases. Combines 163 earlier demonstrations with 254 additional episodes covering routine stacks and recovery during approach, grasp, slip and placement. |
| [Script V9 pilot](https://huggingface.co/datasets/DanielDo211/cup-stacking-script-v9-pilot/tree/ecce7c1c2a129b557c397ec0c97b65d3d094352f) | 19 | Small slower-expert pilot, with 825 frames per episode on average. |
| [Script V8](https://huggingface.co/datasets/DanielDo211/cup-stacking-script-v8/tree/886e20486a463937b98a3b75bf081cb2cfe4b708) | 221 | Scripted data used for the ACT v4 baseline (D02). |
| [Master V1](https://huggingface.co/datasets/DanielDo211/cup-stacking-master-v1/tree/408e4d158aef99a9813fb383e5b2748d9493313b) | 64 | Early merged dataset used for SmolVLA v1 and ACT v3 (D01). |
| [Script V6](https://huggingface.co/datasets/DanielDo211/cup-stacking-script-v6/tree/3c66e0f512a8b4ae4c0c4e46efcfac5838642597) | 61 | Earlier scripted collection for historical comparisons. |

V11 contains 304,726 frames and only a training split. See the [merge manifest](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-full/blob/dc9b1862b09d2f54183c4f7cb75a82136256ab6f/merge_manifest.json) for source counts and the [architecture guide](architecture.md) for how recovery demonstrations are collected.

## Run the development evaluation

After [setup](getting_started.md), run from the repository root. Choose one model and its matching revision. The example selects FT-V10.

```bash
model=act-cup-stacking-v11-ft-v10-20k
revision=61c5fbfd974263d49cc1ff1df9768ad8e0dd557f
# For the other run, uncomment both lines below.
# model=act-cup-stacking-v11-scratch-40k
# revision=f3ae9a4f75fc871867ee403d0ee673593d4ce76e
hf download "DanielDo211/$model" --revision "$revision" --local-dir "checkpoints/$model"

source scripts/sim_env.sh
python scripts/rollout.py --task=eval/cup_stacking_eval.py \
  --policy_type=lerobot-act --policy_checkpoint_path="checkpoints/$model" \
  --device=cuda --enable_cameras --headless --eval_rounds=100 \
  --num_envs=4 --seed=42 --policy_action_horizon=100 --cup-stages
```

Keep the downloaded ACT configuration intact for chunk size 100 and temporal ensembling disabled. Record successes out of 100 completed episodes. Use a new seed for an independent check and record it separately in the [tracker](../PERFORMANCE_TRACKING.md).

## Multi-seed evaluation

[E11–E22](../PERFORMANCE_TRACKING.md#e11e22--held-out-seeds-and-temporal-ensembling) evaluate both releases with temporal ensembling off and on, on seeds 42, 7 and 123 (100 episodes each, four environments). Rollout logs are in [oniaaa/cup-stacking-eval-chung-hsi](https://huggingface.co/datasets/oniaaa/cup-stacking-eval-chung-hsi). To repeat them, or to add a new checkpoint to the comparison:

```bash
source scripts/sim_env.sh
bash scripts/eval_te_seeds.sh                    # all seeds and both models
SEEDS="42" MODELS="scratch" bash scripts/eval_te_seeds.sh   # a subset
python scripts/summarize_rollouts.py outputs/rollout/*.jsonl  # rates, 95% CIs, paired tests
```

## Download training data

```bash
hf download DanielDo211/cup-stacking-v11-full --repo-type dataset \
  --revision dc9b1862b09d2f54183c4f7cb75a82136256ab6f \
  --local-dir datasets/DanielDo211/cup-stacking-v11-full
```

See [LeRobot training](lerobot_training.md) for environment and dataset configuration.
