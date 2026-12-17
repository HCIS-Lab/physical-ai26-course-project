# Cup stacking demonstration generation

[generate.py](../scripts/datagen/generate.py) defaults to the unchanged [v9 teacher](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking.py). The opt-in v10a teacher uses the same task, cameras, action shape, 60 Hz control, shared damping and environment seed path. Neither teacher runs ACT. Privileged simulator poses guide collection only. [Official evaluation](../eval/cup_stacking_eval.py) remains separate.

## Adaptive execution

1. The generator selects one environment and passes the effective environment seed to [AdaptiveCupTeacher](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/state_machine.py). Each reset clears execution state and samples a hover waypoint, Cartesian correction cap, yaw and dwell from a local RNG keyed by seed and one-based attempt number.
2. The teacher reuses v9's seven phases, calibration, cup-root close command, orientation control, DLS IK and joint limits. The hover path ends at the sampled waypoint. Lift targets the cup position measured at the end of close plus 25 cm, avoiding a moving height reference.
3. After each physics step, [Execution.advance](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/execution.py) checks pose and gripper readiness, cup rise and relative motion, placement, then open-gripper retreat and stability. A minimum phase duration and consecutive ready observations replace v9's fixed timers. Phase timeouts, a 1,200-step budget, a fall below world Z zero or nonfinite observations end the attempt. Timeouts never advance a phase.
4. The [LeRobot recorder](../packages/simulator/src/simulator/utils/lerobot_recorder.py) buffers frames after the initial five steps. The generator sets success before reset, including the final attempt. Export requires a stable released stack within 2 cm on each horizontal axis and a blue-minus-pink height of 8–10 cm. Failed buffers are discarded. Resume is disabled because saved episodes omit failed attempts.

## Manual pilot

From the repository root, choose a fresh local dataset ID for each recorded run.

```bash
source scripts/sim_env.sh
python scripts/datagen/generate.py \
  --task HCIS-CupStacking-SingleArm-v0 --teacher v10a \
  --num_envs 1 --num_demos 20 --seed 100 --device cuda --enable_cameras \
  --record --use_lerobot_recorder --lerobot_dataset_repo_id local/cup-v10a-review-s100
```

Add `--headless` for unattended rendering. Omit the last line and the preceding continuation for a preview without recording. The generator prints the run directory under `outputs/datagen/`. It contains the settings and revision in `run.json`, source snapshots and one `attempts.jsonl` row per completed attempt. Saved indices are zero-based. Dataset files live under `datasets/<repo_id>` in the project simulator shell.

Count strict successes and confirmed saves separately over completed attempts. Compare recorded lengths and zero-based gripper switch frames among saved episodes. For each save, verify the frame count equals the sum of phase steps minus skipped steps. Verify the camera streams and Parquet rows agree, including the final export. Inspect hover timeouts and missed lifts before tuning thresholds. Perturbations, retries and corrective recording remain outside v10a.

## v10b Code Teacher

See the [published datasets and checkpoints](cup_artifacts.md) for training data and evaluation instructions. The entry point remains [generate.py](../scripts/datagen/generate.py). The four responsibilities are as follows.

1. [CodeTeacher](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/teacher.py) extends the adaptive adapter. It chooses a fresh intervention per reset, modifies the Cartesian target before the inherited IK or releases the fingers during lift. The displacement and pre-lift slip tests move the blue cup directly. This is a simulator intervention, never a training action.
2. [Recovery](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/recovery.py) observes the post-step state. An intervention does not imply failure. Detection latches the first corrective command index, retains the original seed and global budget, and restarts hover with an open gripper from the current hand position. A held placement error restarts transport without releasing. The loop terminates on a stable stack, invalid state, below-table object, exhausted retries or timeout.
3. [Recorder](../packages/simulator/src/simulator/utils/lerobot_recorder.py) drops the prefix before asynchronous image writes. Correction data start on the next pre-step observation and command. Only a strict success with an actual correction exports at reset. [Audit](../scripts/datagen/audit.py) verifies the suffix, video timestamps and pre-step state/action digest. [Merge](../scripts/merge_datasets.py) preserves episode boundaries. [Matrix](../scripts/datagen/matrix.py) selects frame-matched episode subsets for LeRobot ACT.
4. [Scenario schedules](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/scenarios.py) drive separate diagnostics. [PolicyRecovery](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/diagnostic.py) can replace the correction with a local ACT checkpoint. Only front/wrist RGB and nine joint positions enter ACT. Simulator state determines handoff and scoring only. The professor's rollout path has no teacher or handoff.

[Parallel v10b collection](../packages/simulator/src/simulator/datagen/state_machine/cup_stacking_v10/batch.py) uses one controller per environment, a shared batched IK solve and a synchronous reset. The attempt index is global across rounds. Each lane stops recording on its own terminal step. Its last command is held until the round ends. The recorder exports only successful active lanes in index order. A partial final round never contributes padding. v10a, ACT handoff, suites and the standalone displacement intervention use one environment.

The early miss shortens the horizontal path from the initial hand to the cup before descending. Three samples with jaw width under 15 mm and lateral error at least 35 mm confirm an empty close. For pre-lift slip the teacher stays in CLOSE, requiring five samples of 40–60 mm jaw width, at most 20 mm lateral error and 50–90 mm hand height relative to the cup. It shifts the simulated cup horizontally along the gripper while keeping the close command. Three samples with width under 20 mm and separation at least 35 mm confirm loss. A hand or cup rise over 10 mm after the disturbance invalidates the attempt. These are geometry proxies for contact. The intervention is excluded from training.

Physics-only mode removes camera terms for unrecorded teacher diagnostics while preserving the 60 Hz physics step. Use cameras for recording and learned-policy tests.

## Opt-in cup rollout diagnostics

For the public cup task, [rollout](../scripts/rollout.py) accepts `--cup-stages` with a finite episode count. ACT still sees only policy observations. [observe_cups](../packages/simulator/src/simulator/utils/stage_diagnostics.py) returns false for every slot during termination checks. This captures physics before automatic reset without changing the [official success predicate](../eval/cup_stacking_eval.py). Each slot stops counting at its first terminal step, even when its partner runs longer.

Alongside each rollout JSONL, the matching `.stages/` folder holds one NumPy array per episode and `stages.jsonl`. Rows are post-action control steps. Columns are world XYZ for the Panda hand, total finger opening, blue XYZ, pink XYZ (metres), then the gripper command. Event steps start at one. The median blue height over steps 20–30 provides the settled reference. Three consecutive samples establish each milestone. Grasp is inferred from a close command, aperture, proximity and 15 mm of rise. Lift requires 60 mm of rise. Repeated closes and drops are signals, not proof of recovery or contact.

[Summarize](../scripts/summarize_cup_stages.py) takes two complete rollout paths, checks the matched workload and counts the first unmet milestone once per failed episode. Unknown means insufficient evidence or all milestones observed despite failure. Successful trials can terminate before release. Do not count missing release on a success as a failure. These estimates describe progress, not causal labels. Recompute them from raw arrays when calibrating thresholds.
