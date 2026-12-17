# Cup Stacking Performance Tracker

**[V11 releases](docs/cup_artifacts.md)** — Both ACT checkpoints scored 87/100 on development seed 42 with four environments. The earlier baseline used a different evaluation setup.

**Earlier baseline: 32% (16/50)** for ACT v4 at 10K steps, trained on script-v8. The run used seed 42, one environment, and a 20-second timeout. Confirm its action horizon before comparing it with other runs.

## How to read the tracker

Use the three IDs to trace a result back to its training data and settings. For example, **D02** is the script-v8 dataset, **T03** trained ACT v4 on that dataset, and **E06** evaluated a saved copy of ACT v4 at 10,000 training steps. Look up each ID in the corresponding table. [Datasets](#datasets) · [Training runs](#training-runs) · [Evaluation results](#evaluation-results)

## Evaluation results

Success rate is successful trials divided by completed trials. Track aborted trials separately. `TBD` marks missing information.

| Eval | Training run / dataset | Checkpoint | Horizon | Successes / completed | Rate |
| --- | --- | ---: | ---: | ---: | ---: |
| [E06](#e06--act-v4-at-10k) | T03 ACT v4 / D02 script-v8 | 10K | TBD | 16/50 | **32%** |
| E02 | T02 ACT v3 / D01 master-v1 | 20K | TBD | 3/50 | 6% |
| E03 | T03 ACT v4 / D02 script-v8 | 30K | 100 | 3/50 | 6% |
| E04 | T03 ACT v4 / D02 script-v8 | 30K | 20 | 1/50 | 2% |
| E01 | T01 SmolVLA v1 / D01 master-v1 | TBD | TBD | 0/50 | 0% |
| E05 | T03 ACT v4 / D02 script-v8 | 30K | 5 | 0/50 | 0% |

Ngoc Dung reported E01–E06. The original record says the E06 count was checked against its JSONL. The archive link is pending. E01–E05 are reported results with seed, environment count, timeout, and evidence links still to add.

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

Verify object poses, lighting, and object properties against [the team specs](specs/team_v1/). Record the dataset revision and the exact collection settings.

## Training runs

| ID | Run | Trainer | Dataset | Steps | Batch | Chunk / action steps | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| T01 | `smolvla_v1` | TBD | D01 | TBD | TBD | TBD | Confirm initialization. |
| T02 | `act_v3` | TBD | D01 | 20K | 8 | TBD | Interrupted during W&B staging. The checkpoint was usable. |
| T03 | `act_v4` | TBD | D02 | 30K | TBD | TBD | 10K and 30K checkpoints evaluated. Exact command, learning rate, seed, config, code SHA, and loss log TBD. |
| T04 | `smolvla_v2` (proposed) | TBD | D02 | 20K planned | 2 planned | 50 / 50 planned | Proposed setup uses a pretrained VLM backbone and trains only the expert with the vision encoder frozen. |

## Contributions

| Member | Datasets | Training | Evaluation |
| --- | --- | --- | --- |
| [Ngoc Dung (@ngocdung211)](https://github.com/ngocdung211) | Discussed D01 and D02 | Reported T01–T03 and proposed T04 | Reported E01–E06 |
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
