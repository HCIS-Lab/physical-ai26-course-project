# Cup stacking experiments and results

### Quick guide for teammates · outside the report

- **Task** — A simulated robot arm picks up the blue cup and puts it on the pink cup. A program called the teacher shows how to do this. During a test, the trained model controls the arm on its own.
- **Reading the numbers** — A demonstration is one recorded example for training. A frame is one moment in that example. A trial is one test attempt. A score of 16/50 means the robot stacked the cups in 16 of 50 completed attempts.
- **Reading the names** — Script V8 is a dataset. ACT v4 is the model we trained on it. ACT stands for Action Chunking Transformer. It predicts several moves at once. SmolVLA and Diffusion Policy are other models we tried. A checkpoint is a saved model. “10K” means 10,000 training updates.
- **Reading the tests** — A seed is a number used to generate starting conditions. We used seed 42 to choose which V11 and V12 checkpoints to keep, then used seed 43 to compare them. Parallel environments are separate simulations running at the same time.
- **Where to start** — Sections 1–5 follow the training history. Section 6 changes how V11 makes moves. Section 7 returns to V11 and tests what happened after we added data.

## 1. Expanding the dataset from 64 to 221 demonstrations — ACT reached 16/50 (32%)

We started with 64 demonstrations. ACT stacked the cups only 3 times in 50 trials. We wanted to see whether more examples with different starting conditions would help. Our best ACT run on Script V8 succeeded 16 times in 50 trials.

- **Master V1** had 64 demonstrations. Some starting conditions were missing. SmolVLA v1 scored 0/50 (0%). ACT v3 scored 3/50 (6%) after 20,000 training updates (20K).
- **Script V8** had 221 demonstrations, 157 more than Master V1. A script generated examples with different cup positions, angles, lighting and object properties.
- **ACT v4 at 10K** scored 16/50 (32%). That was 13 more successful stacks than ACT v3. Both the model version and training data changed, so we cannot tell how much the extra data helped.
- **ACT v4 at 30K** scored 3/50 (6%) with an action horizon of 100, 1/50 (2%) at 20 and 0/50 at 5. The horizon is the number of actions the arm takes before asking the model for a new plan.
- The 10K run used seed 42, one simulation and a 20-second limit. Its horizon is unclear. We need that setting before we can explain why the later model scored lower.
- **Next question** — At what point did the robot fail? A separate test on V8 let us examine the grasp in detail.
- **Sources** — [Performance tracker](../PERFORMANCE_TRACKING.md) · D01–D02, T01–T03, E01–E06 · [Data checks](data_verification.md)

## 2. Checking grasp errors on V8 — Diffusion Policy V2 missed the cup in 20/20 trials

Our teammate `bin0824` checked the videos and movement records to find out why the robot failed. In every trial, the fingers closed but the arm failed to pick up the blue cup. The typical gap between the gripper and the cup was about 14 cm.

- We tested the 30K checkpoint once per seed from 42 to 61. We counted 20 completed trials and excluded one interrupted attempt.
- The model predicted 64 actions at a time. The arm took 16 actions before planning again.
- At the first close command, the median horizontal distance from the midpoint between the fingers to the cup was **14.21 cm**.
- In **13/20 trials (65%)**, the gap was at least 10 cm. In all 13, the cup moved less than 1 mm horizontally from the two-second mark until the fingers started to close.
- Even the largest rise after closing was only **5.14 mm** above the cup’s height at two seconds. No trial reached steady transport, so we could not judge placement.
- **Next check** — Look at where the arm aimed. When the fingers came close, as in seed 45, check their height and closing time. The cause is still unclear. The test settings differed from ACT’s, so keep this analysis separate.
- **Sources** — [V2 failure analysis and video times](cup_stacking/v2_failure_analysis/README.md) · [20 episode records](cup_stacking/v2_failure_analysis/episodes.csv), especially `close_xy_mm`. Seed 42 has a summary log only.

## 3. Slowing down the teacher in V9 — ACT scored 24–30% across three runs

We tried slower demonstrations to see whether the robot could learn the movement more reliably. In three tests of 100 trials each, the V9 model completed between 24 and 30 stacks. These tests show how much the score varied. They do not isolate the effect of speed.

- **Small first test** — The slower teacher recorded 19 demonstrations averaging 825 frames each, or about 13.8 seconds at 60 frames per second. This was a pilot dataset.
- **Training** — We started from the ACT v4 checkpoint trained on Script V8. We trained it for another 20K updates on `DanielDo211/cup-stacking-script-v9`. The local training dataset contains **109 demonstrations (89,925 frames)**. The 19 examples above refer to the earlier pilot.
- **Three runs** — The robot scored 30/100, 28/100 and 24/100. The highest and lowest scores differed by 6 percentage points. All three used seed 42, two simulations and horizon 100.
- **Next question** — A slower demonstration can still show a perfect grasp. If the robot misses the cup or drops it, how can we show it what to do next?
- **Sources** — [V9 pilot](cup_artifacts.md) · [Teacher design](architecture.md) · V9 logs in the notes below.

## 4. Adding recovery examples in V10 — The fine-tuned model scored 51/100

We wanted the robot to learn how to try again after a mistake. We collected examples of successful corrections and tested two ways to train on the 163 V10 episodes. Continuing from V9 gave us the highest score in this test.

- **How we collected examples** — The teacher checked that the arm was ready before moving to the next step. We introduced problems such as a slipping cup. When the teacher recovered, we saved the sequence starting with the first action it took to fix the mistake.
- **Example for the report** — Show the gripper missing the cup, opening again and moving back for another attempt. Mark the first frame saved for training.
- **Fine-tuning** means continuing from a trained model. We started from V9, trained for another 10K updates and scored **51/100**.
- **Training from scratch** gave **28/100 at 20K** and **24/100 at 30K**. All three tests used seed 42, two simulations and horizon 100.
- The fine-tuned model completed 23 more stacks than the 20K model trained from scratch. Both used recovery data. Their previous training and update counts differed, so the 23-stack gap cannot tell us how much recovery data helped.
- **Next question** — What happens if we keep these 163 examples and add more regular stacks and corrections?
- **Sources** — [How the teacher records corrections](architecture.md) · [Training guide](lerobot_training.md) · V10 logs below.

## 5. Adding 254 demonstrations in V11 — Both ACT models scored 87/100

We expanded the dataset to 417 episodes and asked whether a new model could match one that already knew the task. Both scored 87/100 on the first test. On a second seed, the fine-tuned model completed 12 more stacks.

- **Dataset** — 163 earlier episodes + 254 new episodes = **417 episodes**, or 304,726 frames at 60 Hz. The new examples included regular stacks and corrections during approach, grasp, slip and placement.
- **Fine-tuned model** — We started with the V10 checkpoint at 10K and trained for another 20K updates on V11.
- **Model trained from scratch** — We trained a new ACT action predictor for 40K updates. Its image model had learned from ImageNet, but it had no prior cup-stacking training.
- Both runs used a batch size of 4, a learning rate of 0.00001 and training seed 42. The update counts differed, so this test cannot separate the effect of previous training from training time.
- **Seed 42** — Both scored 87/100. We used these trials to choose the checkpoints, which are saved versions of the models.
- **Seed 43** — The fine-tuned model scored **91/100**. This is the model we later trained on V12 in section 7. The model trained from scratch scored 79/100. Both tests used four simulations and horizon 100.
- **Next question** — Could the same model stack more cups if it updated its plan more often?
- **Sources** — [V11 datasets, checkpoints and test command](cup_artifacts.md) · Seed 43 logs below.

### V11 demonstration mix at a fixed 20K updates

[Public reproduction resources](reproduction.md) now links the exact released datasets and the later Recovery matched-frame checkpoint sweep (+15K: 77/100, +20K: 40/100). The fixed +20K table below is unchanged.

**Full V11 completed 91 stacks.** Removing recovery examples reduced that count to 77. Removing routine variations reduced it to 78. Both changes also reduced the amount of training data. To check whether the missing frames explained the gap, we collected fresh trajectories of the retained type until each dataset was within 0.05% of the full frame count. Neither expanded dataset recovered the full score.

Every row keeps the same 109 V9 demonstrations (89,925 frames). “Only” describes what we added to V9. Full V11 adds 157 nominal demonstrations of routine variations and 151 successful recoveries after a disturbance. The two failure columns count trials where grasp or placement was the first unmet stage. Other failures are omitted from those columns.

| Fine-tuning data | Episodes | Frames | Successes | Grasp failures | Placement failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full V11 | 417 | 304,726 | **91/100** | 2 | 5 |
| Diversity only | 266 | 217,510 | 77/100 | 12 | 9 |
| Recovery only | 260 | 177,141 | 78/100 | 8 | 10 |
| Diversity only, matched frames | 371 | 304,816 | 72/100 | 26 | 2 |
| Recovery only, matched frames | 483 | 304,607 | 40/100 | 51 | 7 |
| Mixed-260 | 260 | 194,589 | 64/100 | 4 | 25 |

**Why 483 episodes?** Recovery recordings start at the correction, so many are short. We added 223 whole recoveries (127,466 frames) or 105 whole routine demonstrations (87,306 frames) to the respective single-group datasets. We used no duplicates or trimmed trajectories. Matching frames leaves the number and length of episodes and the distribution of states different.

**What if we keep roughly the same episode count?** Mixed-260 adds 77 routine demonstrations and 74 recoveries sampled from full V11 without replacement, stratified by source and recovery type using seed 42. At +20K it completed 13 fewer stacks than diversity only and 14 fewer than recovery only. Placement accounted for 25 of its 36 failures. Its frame count falls between those two datasets. These comparisons cannot isolate a benefit from mixing demonstrations or establish data saturation.

**Protocol.** Each run started from V10 at 10K with a fresh optimizer, batch size 4, learning rate 1e-5 and one training seed (42). We compared checkpoints after 20,000 additional updates. V10 had already seen both types of demonstrations. The comparisons measure changes during fine-tuning. We verified identical episode IDs, starting factors, instructions and evaluator across 100 completed seed-43 trials per row, with four parallel environments, 20 seconds at 60 Hz, action horizon 100 and temporal ensembling off.

#### Mixed-260 checkpoint sweep

**Mixed-260 scored highest at +15K, with 79 successful stacks in 100 trials.** At +20K, training loss fell further but the robot completed 15 fewer stacks. Placement was the first unmet stage in 25 trials at +20K, up from 5 at +15K.

Each failure appears once under its first unmet stage. No trial failed first at lift or release. “Unknown” means the trace did not identify a stage.

| Additional updates | Training loss | Successes | Approach | Grasp | Transport | Placement | Unknown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| +5K | 0.072 | 50/100 | 4 | 17 | 6 | 19 | 4 |
| +10K | 0.064 | 75/100 | 2 | 14 | 2 | 7 | 0 |
| +15K | 0.060 | 79/100 | 2 | 10 | 2 | 5 | 2 |
| +20K | 0.058 | 64/100 | 0 | 4 | 2 | 25 | 5 |

All four checkpoints faced the same 100 seed-43 scenarios. We reused the +20K rollout from the fixed-step comparison. Choosing +15K on these trials makes 79/100 an exploratory result. An independent test would require fresh scenarios. The six-row ablation keeps **64/100 at +20K** so every model has the same update budget.

## 6. Updating the plan every step — V11 scratch improved from 83% to 90%

Here, “scratch” means the V11 model trained without earlier cup-stacking examples. We tested whether the arm could make better moves by combining several predictions for the same step. With the same trained model, V11 scratch completed 21 more stacks in 300 trials. The fine-tuned model showed no clear benefit.

- **Without temporal ensembling (TE)**, the arm takes 100 actions before making a new plan.
- **With TE**, the model makes a new plan every step. It takes a weighted average of the moves that earlier and current plans suggest for that step. We changed both how often the robot planned and how it combined predictions.
- **Test design** — Yang Chung-Hsi tested four settings on the same 100 starts per seed. Each setting had 300 trials across seeds 42, 7 and 123. Each trial had a 20-second limit. Four simulations ran at once.
- **How to find all 12 tests in the tracker** — Each pair below lists TE off first and TE on second. Each test used 100 trials, for 1,200 trials in total.
  - Scratch, 40K — seed 42 (E15/E16), seed 7 (E17/E18), seed 123 (E19/E20).
  - Fine-tuned, 20K — seed 42 (E11/E12), seed 7 (E13/E14), seed 123 (E21/E22).
- **Scratch, 40K** — On seeds 42, 7 and 123, scores rose from 78 to 87, 84 to 90 and 87 to 93 out of 100. Total success rose from **249/300 (83%) to 270/300 (90%)**.
- **Which trials changed?** The robot passed 42 trials only with TE and 21 only without TE. That gives 21 extra stacks, or 7 percentage points. The paired test compares the same starting conditions (exact McNemar p = 0.011).
- **Fine-tuned, 20K** — Scores changed from 82 to 81, 86 to 85 and 87 to 82. The total fell from **255/300 (85%) to 248/300 (82.7%)**. The evidence for a difference was weak (p = 0.45).
- **Why are there two scores for seed 42?** The original scratch test scored 87/100. The later test without TE scored 78/100. We still need to check the code and hardware. Use 78/100 as the starting point for this TE comparison.
- **Next test** — We chose the best setting using these three seeds. Check the 90% result on a new seed. Also try planning every step without averaging to see how much each change helped.
- **Sources** — [E11–E22, confidence intervals and logs](../PERFORMANCE_TRACKING.md#e11e22--held-out-seeds-and-temporal-ensembling) · [Run the tests](../scripts/eval_te_seeds.sh) · [Summarize the results](../scripts/summarize_rollouts.py)

## 7. Adding 200 demonstrations in V12 — Success fell from 91% to 65%

Would the robot keep improving if we added more examples? We took the fine-tuned V11 model from section 5 and trained it for another 10K updates on V12. Under almost identical test conditions, it completed **26 fewer stacks in 100 trials**, a drop of **26 percentage points**.

- **Which V11 score should we use?** Compare 91/100 with 65/100 because both tests used seed 43 and the same model before and after further training. The 87/100 score came from seed 42. The 90% result in section 6 came from a different V11 model tested with TE across three seeds.
- **What stayed the same?** Both tests used 100 trials, a 20-second limit, 60 steps per second, an action horizon of 100 and the same rule for a successful stack. We matched all 100 trials by episode ID. The instructions and lighting were identical. The starting cup positions differed by less than 0.001 mm on each axis.
- **What changed during testing?** V11 ran four simulations at once and V12 ran two. Both still completed 100 trials.
- **Which trials changed?** Both models passed 60 trials. V11 alone passed 31, V12 alone passed 5 and both failed 4. That explains the drop from 91 to 65.
- **What can we conclude?** The model performed worse after further training on V12. We changed both the training data and the number of updates. We cannot tell whether the extra examples caused the drop or whether adding data has stopped helping.

### How we built V12 and chose the model

- **Dataset** — V12 contained **617 episodes and 403,806 frames**. The new examples made up 32.4% of episodes and 24.5% of frames.
- **What we added** — 50 placement examples, 50 opposite-side approaches, 50 changes in geometry, 15 grasps, 15 corrections before lifting and 20 regular stacks.
- **Comparing models at 20K** — On seed 42, starting from ACT v4 gave 8/30, starting from V11 gave 19/30 and training from scratch gave 2/30.
- **Choosing a checkpoint** — On seed 42, starting from the fine-tuned V11 model gave 19/30 at 10K, 17/30 at 15K and 19/30 at 20K. We agreed in advance to choose the earlier checkpoint in a tie, so we selected 10K.
- **Where did the robot first fail?** Of 35 failed trials, 19 failed at placement (54%), 9 at grasp, 3 while carrying the cup and 1 during approach. We could not classify the other 3. These counts show where the problem appeared. They do not explain its cause.
- **Next test** — Start two runs from the same V11 checkpoint. Train one on V11 and one on V12 for the same number of updates. Test both on the same starts, seeds, number of simulations, horizon and time limit. Compare total successes and placement failures.
- **Sources** — December 26 experiments C and D below. *Add two examples with similar starts, one successful placement and one failure. Mark the first visible difference.*

## Writing notes for the team · outside the report

- For a 7–8 page report, allow about 6 pages for these stages. Give the most space to V11, TE and V12. Use the remaining space for the team’s opening sections, discussion and references.
- **Task and method** — [Project overview](../README.md) · [Workflow](../WORKFLOW.md) · [Architecture](architecture.md). The teacher uses exact cup positions to collect examples. During tests, ACT predicts actions from front and wrist camera images and nine joint positions.
- **Scoring** — [Rollout guide](rollout.md) · [Evaluation rule](../eval/cup_stacking_eval.py#L67-L90). Divide successful stacks by completed trials. Count interrupted trials separately. The blue cup must be within 2 cm of the pink cup on each horizontal axis and 8–10 cm higher. When saving demonstrations, we also check that the stack stays stable after release.
- **Figures** — Use one grasp example from section 2, a table of the four TE settings from section 6 and a chart of the 35 failures from section 7. Include the run and episode IDs for each example.
- **Credits** — Check names and contributions in the [performance tracker](../PERFORMANCE_TRACKING.md).

## Experiment notes for the author · outside the page budget

- The following sources are local outputs outside Git. Share the relevant logs or add archive links before teammates try to reproduce these numbers. Paths start at the repository root.
- V9 — Check the training dataset size in `datasets/DanielDo211/cup-stacking-script-v9/meta/info.json`. Count episode rows with status `succeeded` in `outputs/rollout/act_v9_finetune_v4_20k_h100_*.jsonl`. The 100-trial runs end in `20261213-231207`, `20261215-131905` and `20261216-133017`. Exclude the separate 20-trial run.
- V10 — See `outputs/analysis/act-v10-s42/` for `run.sh`, `resume-30k.sh` and the final success lines in `act-v10-*.eval.log`.
- V11 — Count successful episode rows in `outputs/analysis/v11-4090/returned/rollout/*s43-off*jsonl`. Use the two released checkpoint IDs in [cup_artifacts.md](cup_artifacts.md).
- V11 ablations — Under `outputs/analysis/`, see `cup-v11-full-ablation/OUTCOME-2026-12-27.md`, `cup-v11-equal-frame-ablation/OUTCOME.md` and `cup-v11-mixed-260/OUTCOME.md`. Each directory contains its training and evaluation commands in `run.sh` and per-run JSON reports pointing to raw rollouts. Check the two added groups in `diversity.json` and `recovery.json` in the equal-frame directory and the mixed subset in `cup-v11-mixed-260/selection.json`.
- Mixed-260 sweep — See `outputs/analysis/cup-v11-mixed-260-sweep-s43/OUTCOME.md` and `status.log`. Check each rollout with [the stage summarizer](../scripts/summarize_cup_stages.py) and compare the [report generator](../scripts/v11/report.py) workload SHA-256 against `52ed8d354e9082db590c3ff068554dc91ce88e2e728dd4816e421991e63f2245`. Loss is the training interval ending at the exact update count.
- V11 vs. V12 — Match `episode` in `outputs/analysis/v11-4090/returned/rollout/act-v11-ft-v10-s43-off_20k_h100_20261217-025242.jsonl` and `outputs/rollout/d-v11-final-s43-010000_10k_h100_20261226-081446.jsonl`. Compare `status`, `factors` and `instruction`. Check the starting checkpoint in `outputs/analysis/cup-v12-s42/local/v11-source.json`.
- December 26 — Start with `outputs/analysis/cup-v12-s42/OUTCOME-2026-12-26.md` and `night/RUN.md` in that directory. Under `outputs/eval-a50-d3-v4/`, use `D-equal-20k.json`, `D-selection.json` and `d-v11-final-s43-010000.json`. The V12 dataset and checkpoint remain local.
- For each new result, add the dataset revision, run ID, checkpoint, command, evaluation settings, raw log link, what went wrong and what to test next.
