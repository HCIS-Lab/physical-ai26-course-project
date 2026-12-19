# Learning to Stack Cups from Evaluation Feedback

TAICA Physical AI · Fall 2026 · Entry Level · Group 3  
Members: TBD  
Date: December 19, 2026

## 1. Task Description

In Isaac Sim and Isaac Lab, a Franka Panda arm has 20 seconds to place a blue cup on a pink one. The public evaluator counts a stack when the blue cup is within 2 cm of the pink cup along each horizontal axis and 8–10 cm above it. Starting positions, lighting and instruction wording vary between trials.

We used failures from the first evaluation to guide a second round of data collection, then tested whether the same policy architecture could stack cups more reliably across the workspace.

## 2. Data Collection

### 2.1 Collection methods

We recorded **514 demonstrations** with the provided state machine (100%). Keyboard teleoperation and independent collection methods contributed 0% each. We saved both camera views and joint data at 60 Hz in LeRobot format, using one simulated environment per process.

### 2.2 Changes in Iteration 2

In Iteration 1, the pink cup could start anywhere in a 3 × 3 cm patch. The evaluator used a 20 × 20 cm region. We widened the sampling ranges and added a 2 cm margin around each evaluation region.

| Collection setting | Iteration 1 | Iteration 2 |
|---|---:|---:|
| Saved episodes | 112 | 402 |
| Blue cup region | 10 × 10 cm | 24 × 24 cm |
| Pink cup region | 3 × 3 cm | 24 × 24 cm |
| Light intensity | 4,500–5,500 | 2,000–8,500 |
| Color temperature | 5,300–5,900 K | 2,800–6,800 K |
| Motion duration | 600 steps | 780 steps |
| Release height offset | 9 cm | 17 cm |

The original recorder accepted horizontal errors below 5 cm per axis and ignored height. In Iteration 2 we saved demonstrations only when they met the public success criterion.

With the wider ranges, the gripper sometimes closed before reaching the blue cup or pushed it off the stack during release. We gave the arm more time to reach and align the cups and raised the release point. On the same 96 starting configurations, the **scripted controller** then completed 91 stacks, up from 49 (seed 7). This test measured the quality of the demonstration procedure.

### 2.3 Dataset visualization

![Wrist and front views of a recorded demonstration](figures/iter1_dataset_visualizer.png)

*Figure 1. The LeRobot Dataset Visualizer shows the two camera views at frame 564 of a 595-frame baseline demonstration.*

## 3. Policy Training

### 3.1 Model architecture

We used the same LeRobot Diffusion Policy [1] in both iterations (266.8M parameters). A shared ResNet-18 with GroupNorm and Spatial Softmax (32 keypoints) encoded the front and wrist RGB images (640 × 480). A temporal U-Net with FiLM scale modulation used image features and nine joint positions from two consecutive observations to denoise a sequence of 16 actions. The robot executed eight actions before replanning. Each action specified seven joint targets and a gripper command.

### 3.2 Training procedure

We trained offline from scratch in FP32 with a 100-step DDPM noise schedule on a single NVIDIA GeForce RTX 4090 (24 GB). To keep the two runs comparable, we used LeRobot’s default Adam settings for Diffusion Policy (learning rate 0.0001, β₁ = 0.95, β₂ = 0.999, weight decay 0.000001) and fixed the batch size at 32 and the seed at 42.

To stabilize early training, we increased the learning rate gradually over the first 500 steps, then applied cosine decay. We clipped the gradient norm at 10 to limit the effect of unusually large gradients. We disabled image augmentation so that lighting variation came from the demonstrations.

The larger dataset contained 4.7 times as many frames. We extended training from 40,000 steps (~19.2 epochs, ~4.3 h) to 100,000 steps (10.3 epochs, 11.4 h) and saved checkpoints every 20,000 steps in Iteration 2, compared with every 10,000 in Iteration 1. Both runs included a checkpoint at 40,000 steps for comparison.

## 4. Experimental Results

### 4.1 Data quality analysis

We used `store.py verify` to check two STAR-Gen axes [2], object poses (VB-POSE) and lighting (V-AUG). Each grid spans the public evaluation range. A 3 × 3 grid distinguishes corners, edges and the center, with spatial cells about one cup diameter wide. We required four demonstrations per cell to ensure repeated examples within our collection budget. The policy receives no text, so we excluded instruction wording (S-PROP).

| Factor | Public evaluation range | Cells passing in Iteration 1 | Cells passing in Iteration 2 |
|---|---|---:|---:|
| Blue cup | x 8.80–9.00 m, y 6.38–6.58 m | 4/9 | 9/9 |
| Pink cup | x 9.00–9.20 m, y 6.38–6.58 m | 1/9 | 9/9 |
| Lighting | Intensity 2,500–8,000, temperature 3,000–6,500 K | 2/9 | 9/9 |
| **Total** | | **7/27** | **27/27** |

All three factors fell short in Iteration 1. In Iteration 2, every cell passed even after excluding samples outside the evaluation bounds for each factor.

| Iteration 1 · 40k steps | Iteration 2 · 80k steps |
|:---:|:---:|
| ![Baseline blue cup](figures/iter1_compare40k_blue_cup.png) | ![Refined blue cup](figures/iter2_compare80k_blue_cup.png) |
| ![Baseline pink cup](figures/iter1_compare40k_pink_cup.png) | ![Refined pink cup](figures/iter2_compare80k_pink_cup.png) |
| ![Baseline lighting](figures/iter1_compare40k_rect_light.png) | ![Refined lighting](figures/iter2_compare80k_rect_light.png) |

*Figure 2. Each pair shows demonstration counts on the left and rollout success on the right. In the top right pair, every blue cup cell passes verification, yet the row closest to the arm still has the lowest success rate.*

We used `store.py compare` to group trials by whether the starting conditions fell in cells with at least four demonstrations. The table shows successes per trial for the baseline at 40k steps.

| Factor checked | Within coverage | Outside coverage |
|---|---:|---:|
| Blue cup | 3/18 (17%) | 1/32 (3%) |
| Pink cup | 2/4 (50%) | 2/46 (4%) |
| Both cups | 2/2 (100%) | 2/48 (4%) |
| Lighting | 0/10 (0%) | 4/40 (10%) |
| Both cups and lighting | No trials | 4/50 (8%) |

The baseline demonstrations covered both cup positions in only two trials. That sample was too small to estimate performance reliably, but the gap showed where we needed more data. We expanded the pose and lighting ranges, tightened the recording criterion and collected 402 demonstrations in Iteration 2. **All 50 trials then fell within coverage** for every factor. The 80k policy succeeded in 35 of them. No trials remained to estimate performance outside the expanded coverage.

### 4.2 Policy performance

#### Training loss and convergence

![Diffusion training loss on linear and logarithmic scales](figures/training_loss_curves.svg)

*Figure 3. Both runs reached a training loss of 0.035 within 1,000 steps. The logarithmic scale shows the slower decline that followed.*

At 40k steps the baseline had a lower training loss than the revised policy (0.002 vs. 0.004). In Iteration 2, loss continued to decline until it rounded to 0.001 at both 80k and 100k. We used closed-loop rollouts to distinguish between these two checkpoints.

#### Rollout success

We evaluated each checkpoint on 50 trials in `Public-CupStacking-Eval-v0` using seed 42, one environment per process and the stacking criterion in Section 1. We reran the baseline with the same control and camera reset settings and verified that all 50 starting configurations matched across iterations.

**At 40k steps, success rose from 4/50 (8%) to 24/50 (48%).** The revised policy completed 20 more stacks despite its higher training loss. It peaked at **35/50 (70%) at 80k steps**, then fell to 29/50 (58%) at 100k. We selected the 80k checkpoint.

![Rollout success by checkpoint](figures/checkpoint_success_rates.svg)

*Figure 4. Rollout success across all nine checkpoints on the same 50 scenarios.*

**Paired outcomes.** Comparing the best checkpoint from each iteration, 32 previously failed trials succeeded and one previously successful trial failed. Both policies succeeded in three scenarios and failed in 14.

**Evaluation check.** In an initial run with four parallel environments, the 80k policy succeeded in 8/13 trials in the first environment and just 3/37 across the other three. We excluded those runs and evaluated all checkpoints with one environment per process.

#### Rollout sequence

| Approach · step 120 | Grasp · step 540 |
|:---:|:---:|
| ![Approach](figures/step_0120.png) | ![Grasp](figures/step_0540.png) |
| **Transport · step 840** | **Stack · step 1,066** |
| ![Transport](figures/step_0840.png) | ![Stack](figures/step_1066_final.png) |

*Figure 5. The 80k policy completes a stack in 17.8 seconds. Each frame shows the front view on the left and the wrist view on the right.*

## 5. Discussion

### Why did 15 trials still fail?

**Eleven of the 15 failures occurred in the row closest to the robot base.** When the blue cup started in that row, the policy succeeded in 10/21 trials (48%), compared with 9/11 (82%) in the middle row and 16/18 (89%) in the far row.

Although we sampled starting positions uniformly, only 18 of the 402 saved demonstrations placed the blue cup in the near margin (`blue_y < 6.38 m`), compared with 45 in the far margin (`blue_y > 6.58 m`) (exact binomial test, p = 0.0009). This imbalance suggests that saving only successful demonstrations may have left near-base positions underrepresented. We would need the starting positions of rejected attempts to test that explanation.

Across these 50 trials, we found no statistically significant association between failure and light intensity (p = 0.77), color temperature (p = 0.88) or inter-cup distance (p = 0.92) using two-sided Mann–Whitney U tests. Success was 70% both below 25 cm and at distances of 25 cm or more.

![The gripper misses the blue cup near the robot base](figures/step_0420_failure_missed_grasp.png)

*Figure 6. In a representative near-base failure, the gripper closes above the blue cup at step 420. The cup stays on the table and the episode times out.*

The coverage check counted blue and pink cup positions separately. Pairing their nine cells gives 81 possible combinations. **Of these, 46 had fewer than four demonstrations and seven had none.** Trial 39 illustrates the gap. Each cup started in a well-covered cell, yet the training set contained no examples of that pair. All four checkpoints from 40k through 100k failed this trial.

### What we would test next

Five scenarios failed at all four checkpoints. The other ten failures at 80k succeeded at least once elsewhere. To distinguish missed grasps from placement errors, we would log the grasp outcome and final cup offsets alongside the binary result.

We would compare two equal-sized collections, one sampled uniformly and one targeting near-base starts and rare cup pairs. We would hold motion timing, filtering and training steps fixed, then test on new seeds. Our current comparison changed these settings together, and we selected and scored checkpoints on the same 50 trials. The results show how the full procedure performed on those trials, while the contribution of each change remains uncertain.

**Our main lesson** is that even when every cell passes the coverage check for each cup, some pairs of cells can still have no demonstrations. We would count examples for each pair alongside the individual cell counts to guide the next round of collection.

## 6. Work Distribution

| Member and student ID | Responsibilities | Contribution |
|---|---|---:|
| TBD | Task configuration, controller timing, release height and verification specifications | TBD |
| TBD | Environment setup, baseline collection, visualization and initial verification | TBD |
| TBD | Baseline training and rollout evaluation before and after the simulator updates | TBD |
| TBD | Coverage verification, paired rollout analysis and data provenance checks | TBD |
| TBD | Iteration 2 demonstration collection and dataset consolidation | TBD |
| TBD | Simulator updates, Iteration 2 training, evaluation, failure analysis and report | TBD |
| **Total** | | **100%** |

## 7. Resources

| Resource | Iteration 1 | Iteration 2 |
|---|---|---|
| Hugging Face datasets | [112 demonstrations](https://huggingface.co/datasets/Olaf12321/cup_stacking_iter1/tree/5a45622ac80d8185df197bc1499776ea9dde9eca) | [402 demonstrations](https://huggingface.co/datasets/Raymond0330/cup_stacking_iter2/tree/807daaba2547110d732870ba279e9cc955392179) |
| Hugging Face models | [40k baseline](https://huggingface.co/Liang0126/cup-stacking-dp-iter1/tree/c79cbdfe7fbce5f207a3b7a30017bd910d6f8707/checkpoints/040000/pretrained_model) | [**80k selected policy**](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/tree/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/checkpoints/080000/pretrained_model) |
| Evaluation archives | [Baseline](https://huggingface.co/datasets/stevenchen0405/cup-stacking-c6-iter1/tree/4ab1363ef0c6c7431f21254b437eae36ff7d2385) | [Paired analysis](https://huggingface.co/datasets/stevenchen0405/cup-stacking-c6-iter2/tree/62e9d53803911b7b0b84553c1e380a65504032cb) |
| Training logs | [Baseline run](https://wandb.ai/pai-group3/physical-ai26-course-project-group3/runs/hafx4drq) | [Iteration 2 run](https://wandb.ai/pai-group3/physical-ai26-course-project-group3/runs/6y87r9bc) |

[Group 3 GitHub repository](https://github.com/Ksara9889/physical-ai26-course-project-group3/tree/a0fdb9cd101bfc8207ec11581a5ea61bf49de590) · [LeRobot](https://github.com/huggingface/lerobot) · [Dataset Visualizer](https://huggingface.co/spaces/lerobot/visualize_dataset)

## References

[1] C. Chi et al. [Diffusion Policy: Visuomotor Policy Learning via Action Diffusion](https://arxiv.org/abs/2303.04137). Robotics: Science and Systems, 2023.

[2] J. Gao et al. [A Taxonomy for Evaluating Generalist Robot Manipulation Policies](https://arxiv.org/abs/2503.01238).
