# Cup Stacking Performance Tracker

**Best so far: 270/300 (90.0%)** for V11 scratch-40K with temporal ensembling ([E16, E18, E20](#e11e22--held-out-seeds-and-temporal-ensembling)), over seeds 42, 7 and 123 with four environments. Same weights as the release; only the inference config changes.

**[V11 releases](docs/cup_artifacts.md)** — Both ACT checkpoints scored 87/100 on development seed 42 with four environments. Re-evaluated on three seeds they score 83.0% (scratch-40K) and 85.0% (FT-V10-20K). The earlier baseline used a different evaluation setup.

**Earlier baseline: 32% (16/50)** for ACT v4 at 10K steps, trained on script-v8. The run used seed 42, one environment, and a 20-second timeout. Confirm its action horizon before comparing it with other runs.

## How to read the tracker

Use the three IDs to trace a result back to its training data and settings. For example, **D02** is the script-v8 dataset, **T03** trained ACT v4 on that dataset, and **E06** evaluated a saved copy of ACT v4 at 10,000 training steps. Look up each ID in the corresponding table. [Datasets](#datasets) · [Training runs](#training-runs) · [Evaluation results](#evaluation-results)

## Evaluation results

Success rate is successful trials divided by completed trials. Track aborted trials separately. `TBD` marks missing information.

| Eval | Training run / dataset | Checkpoint | Horizon | Successes / completed | Rate |
| --- | --- | ---: | ---: | ---: | ---: |
| [E20](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch + TE / D05 V11 | 40K | 1 (TE) | 93/100 | **93%** |
| [E18](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch + TE / D05 V11 | 40K | 1 (TE) | 90/100 | **90%** |
| [E16](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch + TE / D05 V11 | 40K | 1 (TE) | 87/100 | **87%** |
| [E19](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch / D05 V11 | 40K | 100 | 87/100 | 87% |
| [E21](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 / D05 V11 | 20K | 100 | 87/100 | 87% |
| [E13](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 / D05 V11 | 20K | 100 | 86/100 | 86% |
| [E14](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 + TE / D05 V11 | 20K | 1 (TE) | 85/100 | 85% |
| [E17](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch / D05 V11 | 40K | 100 | 84/100 | 84% |
| [E11](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 / D05 V11 | 20K | 100 | 82/100 | 82% |
| [E22](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 + TE / D05 V11 | 20K | 1 (TE) | 82/100 | 82% |
| [E12](#e11e22--held-out-seeds-and-temporal-ensembling) | T06 V11 FT-V10 + TE / D05 V11 | 20K | 1 (TE) | 81/100 | 81% |
| [E15](#e11e22--held-out-seeds-and-temporal-ensembling) | T05 V11 scratch / D05 V11 | 40K | 100 | 78/100 | 78% |
| [E06](#e06--act-v4-at-10k) | T03 ACT v4 / D02 script-v8 | 10K | TBD | 16/50 | **32%** |
| E02 | T02 ACT v3 / D01 master-v1 | 20K | TBD | 3/50 | 6% |
| E03 | T03 ACT v4 / D02 script-v8 | 30K | 100 | 3/50 | 6% |
| E04 | T03 ACT v4 / D02 script-v8 | 30K | 20 | 1/50 | 2% |
| E01 | T01 SmolVLA v1 / D01 master-v1 | TBD | TBD | 0/50 | 0% |
| E05 | T03 ACT v4 / D02 script-v8 | 30K | 5 | 0/50 | 0% |

E11–E22 use seeds 42, 7 and 123 (see the [E11–E22 record](#e11e22--held-out-seeds-and-temporal-ensembling)); compare them per seed, not across seeds. Ngoc Dung reported E01–E06. The original record says the E06 count was checked against its JSONL. The archive link is pending. E01–E05 are reported results with seed, environment count, timeout, and evidence links still to add.

### E06 — ACT v4 at 10K

| Field | Value |
| --- | --- |
| Evaluator | TBD |
| Checkpoint | `outputs/train/act_v4/checkpoints/010000/pretrained_model` |
| Eval config | [`eval/cup_stacking_eval.py`](eval/cup_stacking_eval.py) |
| Eval SHA-256 | `5e9afa822474f600885af7c8a79fa6d0b5988bf34450e8aca6e582d06f6b83cf` |
| Seed / environments / timeout | 42 / 1 / 20 s |
| Action horizon | Reported as 1,000, possibly 100. Check the original console output or command. |
| Outcome | 16 successes and 34 failures across 50 completed trials |
| Exact command / JSONL link / wall time / GPU | TBD |

### E11–E22 — Held-out seeds and temporal ensembling

Both V11 releases, each with temporal ensembling (TE) off and on, on seeds 42, 7 and 123. Runs on the same seed see identical episodes, so TE on/off is a paired comparison.

| Field | Value |
| --- | --- |
| Evaluator / date | Yang Chung-Hsi ([@oniaaa](https://github.com/oniaaa)) / 2026-12-21 |
| Checkpoints | T05 [scratch-40K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-scratch-40k/tree/f3ae9a4f75fc871867ee403d0ee673593d4ce76e), T06 [FT-V10-20K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-ft-v10-20k/tree/61c5fbfd974263d49cc1ff1df9768ad8e0dd557f) |
| TE off | Released config: chunk 100, `--policy_action_horizon=100` |
| TE on | Same weights, `temporal_ensemble_coeff=0.01`, `n_action_steps=1`, no horizon flag. Published as [oniaaa/act-cup-stacking-v11-scratch-40k-te](https://huggingface.co/oniaaa/act-cup-stacking-v11-scratch-40k-te) |
| Eval config / SHA-256 | [`eval/cup_stacking_eval.py`](eval/cup_stacking_eval.py) / `5e9afa822474f600885af7c8a79fa6d0b5988bf34450e8aca6e582d06f6b83cf` |
| Episodes / environments / timeout | 100 per run / 4 / 20 s, `--cup-stages` |
| GPU | RTX 4090 (GlowsAI), Isaac Sim 5.1.0, LeRobot 0.4.4 |
| Command | `bash scripts/eval_te_seeds.sh`, summarized by `scripts/summarize_rollouts.py` |
| JSONL and console logs | [oniaaa/cup-stacking-eval-chung-hsi](https://huggingface.co/datasets/oniaaa/cup-stacking-eval-chung-hsi) (`rollout_results.tar.gz`, rev `63c129c`) |

| Model | TE | Seed 42 | Seed 7 | Seed 123 | Total | 95% CI |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| T05 scratch-40K | off | E15: 78 | E17: 84 | E19: 87 | 249/300 (83.0%) | 78.3–86.8% |
| T05 scratch-40K | **on** | E16: 87 | E18: 90 | E20: 93 | **270/300 (90.0%)** | 86.1–92.9% |
| T06 FT-V10-20K | off | E11: 82 | E13: 86 | E21: 87 | 255/300 (85.0%) | 80.5–88.6% |
| T06 FT-V10-20K | on | E12: 81 | E14: 85 | E22: 82 | 248/300 (82.7%) | 78.0–86.5% |

- **TE helps scratch-40K on every seed.** On identical episodes, 42 were solved only with TE and 21 only without (exact McNemar p = 0.011, pooled over seeds).
- **TE does not help FT-V10-20K** (28 vs 35 episodes, p = 0.45).
- Scratch-40K + TE vs FT-V10-20K with TE off: 42 vs 27 episodes, p = 0.091.
- The same model varies by up to 9 points between seeds, so compare runs on the same seed.
- E15 (78/100) does not reproduce the 87/100 on the scratch-40K model card for the same seed and environment count. GPU or code differences are not yet ruled out.
- The TE variant was chosen on these seeds; confirm it on a new seed before quoting 90% as a held-out score.

### V11 data ablations on seed 43

The [six-dataset comparison](docs/report_outline.md#v11-demonstration-mix-at-a-fixed-20k-updates) uses +20K throughout, including **64/100 for Mixed-260**. These seed-43 results are separate from the three-seed TE comparison above.

| Mixed-260 checkpoint | +5K | +10K | +15K | +20K |
| --- | ---: | ---: | ---: | ---: |
| Successful stacks | 50/100 | 75/100 | **79/100** | 64/100 |
| Training loss | 0.072 | 0.064 | 0.060 | 0.058 |

The [checkpoint sweep](docs/report_outline.md#mixed-260-checkpoint-sweep) reused the same 100 scenarios for all four checkpoints. The best observed score at +15K is exploratory because those trials also determined which checkpoint scored highest.

## Upcoming runs

Claim a run before starting. Match baseline settings using the [evaluation workflow](WORKFLOW.md#5-evaluate-a-checkpoint--simulator).

| Eval | Evaluator | Training run | Checkpoint | Horizon | Seed / environments | Status |
| --- | --- | --- | ---: | ---: | --- | --- |
| E07 | Unassigned | T03 | 10K | 20 | 42 / TBD | Pending |
| E08 | Unassigned | T03 | 20K | 20 | 42 / TBD | Pending |
| E09 | Unassigned | T03 | 20K | 100 | 42 / TBD | Pending |
| E10 | Unassigned | T04 | 20K planned | 50 planned | TBD | Training and evaluation unconfirmed |

E07 versus E08 tests whether training for 20K steps improves on 10K at horizon 20. E08 versus E09 tests horizons 20 and 100 using the same 20K checkpoint. Agree on the environment count and match the other evaluation settings so each comparison changes one variable.

## Datasets

| ID | Dataset | Collectors / preparers | Episodes | Method and coverage | HF revision |
| --- | --- | --- | ---: | --- | --- |
| D01 | [master-v1](https://huggingface.co/datasets/DanielDo211/cup-stacking-master-v1) | TBD | 64 | Merged demonstrations with coverage gaps. Source list TBD. | TBD |
| D02 | [script-v8](https://huggingface.co/datasets/DanielDo211/cup-stacking-script-v8) | TBD | 221 | Scripted. Reported to pass all three coverage axes. | TBD |
| D03 | script-v9 (proposed) | Unassigned | — | Slower expert | — |
| D04 | script-v10 (proposed) | Unassigned | — | Recovery expert | — |
| D05 | [V11 full](https://huggingface.co/datasets/DanielDo211/cup-stacking-v11-full/tree/dc9b1862b09d2f54183c4f7cb75a82136256ab6f) | Ngoc Dung | 417 | 163 earlier demonstrations plus 254 routine and recovery episodes. See [cup artifacts](docs/cup_artifacts.md). | `dc9b186` |

Verify object poses, lighting, and object properties against [the team specs](specs/team_v1/). Record the dataset revision and the exact collection settings.

## Training runs

| ID | Run | Trainer | Dataset | Steps | Batch | Chunk / action steps | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| T01 | `smolvla_v1` | TBD | D01 | TBD | TBD | TBD | Confirm initialization. |
| T02 | `act_v3` | TBD | D01 | 20K | 8 | TBD | Interrupted during W&B staging. The checkpoint was usable. |
| T03 | `act_v4` | TBD | D02 | 30K | TBD | TBD | 10K and 30K checkpoints evaluated. Exact command, learning rate, seed, config, code SHA, and loss log TBD. |
| T05 | [V11 scratch-40K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-scratch-40k/tree/f3ae9a4f75fc871867ee403d0ee673593d4ce76e) | Ngoc Dung | D05 | 40K | 4 | 100 / 100 | Fresh ACT head, ImageNet ResNet18, seed 42, lr 1e-5. |
| T06 | [V11 FT-V10-20K](https://huggingface.co/DanielDo211/act-cup-stacking-v11-ft-v10-20k/tree/61c5fbfd974263d49cc1ff1df9768ad8e0dd557f) | Ngoc Dung | D05 | 20K (from V10 at 10K) | 4 | 100 / 100 | 20K checkpoint of a 30K continued-training run, seed 42, lr 1e-5. |
| T04 | `smolvla_v2` (proposed) | TBD | D02 | 20K planned | 2 planned | 50 / 50 planned | Proposed setup uses a pretrained VLM backbone and trains only the expert with the vision encoder frozen. |

## Contributions

| Member | Datasets | Training | Evaluation |
| --- | --- | --- | --- |
| [Ngoc Dung (@ngocdung211)](https://github.com/ngocdung211) | Discussed D01 and D02 | Reported T01–T03 and proposed T04 | Reported E01–E06 |
| [Yang Chung-Hsi (@oniaaa)](https://github.com/oniaaa) | — | Temporal-ensembling variant of T05 | Ran E11–E22; added `scripts/eval_te_seeds.sh`, `scripts/summarize_rollouts.py`, `scripts/analyze_failures.sh` and the 4×4 pose spec |
| Add your name and GitHub handle | D-ID(s) | T-ID(s) | E-ID(s) |

Credit the people who collected or prepared each dataset, trained each policy, and ran each evaluation. Add PR or artifact links and list joint work explicitly. Confirm the actual contributors for the existing records.

## Add a record

Update the tables and your contribution row in your PR. Use a new D-ID for a new dataset, a new T-ID for a new training run, and a new E-ID for each evaluation. For example, if you evaluate the 20K checkpoint from T03, keep T03 and D02 and add your evaluation under its E-ID. Add details here or link to a record under `experiments/`.

| Record | Include |
| --- | --- |
| Dataset | Collectors, HF repo and revision, source datasets and proportions, episodes/frames/FPS, collection settings, code commit, success checks, and coverage figures |
| Training | Trainer and date, dataset ID and revision, model and pretrained source, steps, batch, learning rate, optimizer, seed, chunk and action steps, GPU, LeRobot version, code commit, loss curves, and checkpoints |
| Evaluation | Evaluator and date, T-ID and checkpoint, eval file and hash, seed, horizon, environments, timeout, successes/completed/failed/aborted, wall time, GPU, JSONL, figures, and next test |

Keep the exact commands with the record, even for failed runs. Use the [workflow](WORKFLOW.md) for command examples and link large artifacts from Hugging Face or shared storage.
