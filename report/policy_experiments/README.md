# Policy training and evaluation log (C)

Every policy trained and evaluated for the cup stacking task (blue cup onto pink cup, Franka, Isaac Sim), 2026-12-22
to 12-26. Material for report sections 3 "Policy Training" and 4 "Policy Results". Data side: `../round1/README.md`
and `../round1_v2/README.md` (B).

**Submission policy: E6 (ACT, v2 + brightness/contrast augmentation), 98/100.**
Model: https://huggingface.co/Briannnnnnn/cup_stacking_act_e6

## Checkpoints on Hugging Face (public)

| Repo | Contents |
|---|---|
| [`Briannnnnnn/cup_stacking_policy_experiments`](https://huggingface.co/Briannnnnnn/cup_stacking_policy_experiments) | all four v2 policies, one folder each: `E6_act_v2_aug/`, `E10_diffusion_v2_aug/`, `E9_smolvla/`, `E7_groot_v2/` |
| [`Briannnnnnn/cup_stacking_act_e6`](https://huggingface.co/Briannnnnnn/cup_stacking_act_e6) | E6 alone, at the repo root: the submission link (downloads the way `docs/rollout.md` describes) |

Each folder holds the final `pretrained_model` and its `train_config.json`; each repo has a model card with a run
command. Check on 12-26: every file in both repos, downloaded anonymously, is byte-identical to the local checkpoint,
and 5 rollout episodes (seed 42) with the downloaded E6 reproduce the original run (5/5). The other runs (E1–E3, E5, E8) are only on the workstation.

Download and run, from the repo root:

```bash
hf download Briannnnnnn/cup_stacking_act_e6 --local-dir checkpoints/cup_stacking_act_e6 --repo-type model
hf download Briannnnnnn/cup_stacking_policy_experiments --include "E10_diffusion_v2_aug/*" \
  --local-dir checkpoints/experiments --repo-type model    # one experiment folder
source scripts/sim_env.sh
python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-act \
  --policy_checkpoint_path=checkpoints/cup_stacking_act_e6 --device=cuda --enable_cameras --headless \
  --eval_rounds=100 --seed=42
```

Videos and the other checkpoints are only on the training workstation, in this repo's `outputs/` folder (in
`.gitignore`).
The small files are copied into this folder (see "Files in this folder" below): rollout logs, analysis notes,
figures and scripts. Paths such as `outputs/...` and `logs/...` refer to the workstation copy of the repo.

## Summary

| ID | Policy | Data | Augmentation | Rollout success | 95 % CI |
|---|---|---|---|---|---|
| E1 | ACT | v1 | – | 82/100 | 73–88 % |
| E2 | Diffusion Policy | v1 | – | 13/50 | 16–40 % |
| E3 | GR00T N1.5 | v1 | – | 3/50 | 2–16 % |
| E5 | ACT | v2 | – | 78/100 | 69–85 % |
| **E6** | **ACT** | **v2** | **brightness + contrast** | **98/100** | **93–99 %** |
| E7 | GR00T N1.5 | v2 | brightness + contrast | 4/100 | 2–10 % |
| E8 | GR00T N1.5, vision encoder unfrozen | v2 | brightness + contrast | 1/100 | 0–5 % |
| E9 | SmolVLA (from `lerobot/smolvla_base`) | v2 | brightness + contrast | 37/100 | 28–47 % |
| E10 | Diffusion Policy | v2 | brightness + contrast | 52/100 | 42–62 % |

There is no E4. The first plan reserved E4 for a v1 → v2 data comparison; E5 answers that question.

Same data, 100 episodes each: ACT 98 %, Diffusion 52 %, SmolVLA 37 %, GR00T 4 %.

## Evaluation protocol

- `scripts/rollout.py --task=eval/cup_stacking_eval.py --seed=42 --eval_rounds=100`, one environment, headless,
  cameras on. Each episode has a 20 s limit, counted in sim steps (1200 at 60 Hz). So a slow machine changes wall
  time but not results.
- Seed 42 gives every run the same cup positions, light and instruction wording episode by episode. Episodes 0–49
  of the 100-episode runs match the 50-episode runs of E1–E3.
- Success rate with a Wilson 95 % interval. Two runs are compared with an exact McNemar test on paired episodes
  (only episodes where one run succeeds and the other fails count).
- Per-episode logs (`rollouts/rollout_<ID>_n100.jsonl`, round 1: `rollouts/rollout_E1.jsonl`, `E2`, `E3`) hold the
  status, factors and instruction of each episode. Summaries: `rollouts/rollout_summary.txt` (round 1) and
  `rollouts/rollout_summary_round2.txt`. For B's tool use `.venv/bin/python scripts/store.py compare ...`.

Paired tests:

| Comparison | Only first succeeds / only second | p |
|---|---|---|
| E6 vs E1 | 18 / 2 | 4e-4 |
| E6 vs E5 | 21 / 1 | 1.1e-5 |
| E5 vs E1 | 17 / 21 | 0.63 (no difference) |
| E10 vs E2 (first 50 episodes) | 21 / 9 | 0.043 |
| E10 vs E9 | 32 / 17 | 0.044 |
| E9 vs E7 | 34 / 1 | 2.1e-9 |
| E7 vs E8 | 4 / 1 | 0.375 (no difference) |
| E6 vs E10 | 47 / 1 | 3.5e-13 |

## Training settings

Common to all runs: LeRobot 0.4.4, `--dataset.video_backend=pyav`, seed 1000, W&B project `cup_stacking`.
Augmentation, where used: `ColorJitter` brightness [0.6, 1.2] and contrast [0.8, 1.2], `max_num_transforms=2`
(both applied every frame, each camera drawn separately). The scripts are in `outputs/` and listed further down.

| ID | Key settings | Steps × batch | Wall time* | Checkpoint |
|---|---|---|---|---|
| E1, E5, E6 | ACT defaults: chunk 100, all 100 actions executed, ResNet-18, VAE (KL weight 10), AdamW 1e-5 | 100k × 8 | E1 3 h 25 m; E5 4 h 00 m, E6 4 h 40 m (both resumed after a crash) | `outputs/train/E{1,5,6}_*` |
| E2, E10 | 2 observation frames, horizon 16, 8 actions executed, DDIM with 10 inference steps, Adam 1e-4, cosine | 100k × 8 | E2 4 h 18 m, E10 3 h 11 m | `outputs/train/E2_diffusion`, `E10_diffusion_v2_aug` |
| E3 | base `nvidia/GR00T-N1.5-3B`, LLM and vision frozen, projector + action head trained, bf16; cosine 1e-4 → 1e-5 over the first 10k steps | 30k × 8 | 3 h 05 m | `outputs/train/E3_groot` |
| E7 | as E3, but cosine 1e-4 → 1e-5 over all 30k steps with 1.5k warmup | 30k × 16 | 12 h 29 m (about 6 h alone) | `outputs/train/E7_groot_v2` |
| E8 | as E7, plus `--policy.tune_visual=true` (1.50B trainable) | 30k × 16 | 6 h 57 m | `outputs/train/E8_groot_visual` |
| E9 | `--policy.path=outputs/smolvla_base_franka`, vision frozen, action expert trained, 512 × 512 padded images, chunk 50, SmolVLA preset (AdamW 1e-4, cosine to 2.5e-6) | 20k × 64 | 2 h 41 m | `outputs/train/E9_smolvla` |

\* RTX PRO 6000 Blackwell 96 GB, 20 cores, 31 GB RAM. Wall times include sharing the machine with other runs.

Only the final checkpoint of each run is kept (`checkpoints/last`): its `pretrained_model` for rollouts and
uploads, plus `training_state` (optimizer, 32 GB in total) for resuming. The intermediate checkpoints were deleted
on 12-26.

## What each round asked and found

### Round 1 (E1–E3): which policy family, on v1

- ACT 82 %, Diffusion 26 %, GR00T 6 %.
- Offline replay (`outputs/analysis/offline_replay/`): demo frames fed through each policy exactly as rollout.py
  feeds sim frames. It showed no wiring bug for any policy.
  - E2's gripper command was wrong in 18 runs (78 frames) on 10 demo episodes, against 3 runs for ACT. These
    were full flips to "open" while aligning above the pink cup, or right after the grasp.
  - GR00T's chunks were jittery: within-chunk path 5.2× the net motion, against 1.2 for ACT.

### Round 2 (E5–E7): fix what round 1 showed

- **Brightness gap.** Rollout frames are darker than the training frames: table brightness 91 vs a training
  median of 125, a factor of about 0.69 (front camera) and 0.75 (wrist), same hue. Figure:
  `figures/brightness_train_vs_rollout.png`. B found the same in v2: the brightness depends on the
  recording environment slot.
- **E5 (v2 only)**: no change against E1 (p = 0.63). v2's extra episodes are outside ACT's failure region, and
  ACT does not read the instruction.
- **E6 (v2 + augmentation)**: 98 %, better than both E1 and E5. **Augmentation is the gain.**
- **E7 (GR00T, 2× samples, longer cosine, augmentation)**: 4 %, no gain. The loss fell (0.009 → 0.006) while the
  success rate did not move.

### GR00T diagnosis (E7, E8)

- **Not jitter.** Inference-time smoothing removed the jitter (average of 8 samples per chunk plus a straight-line
  fit, `outputs/groot_smoothing.py`: 0.84° → 0.13° per step, ACT 0.08°). Success stayed at 0–1 of 8.
- **Grasp position.** At the moment the gripper closes, the fingertip is on average 5.1 cm off the cup (forward
  kinematics on the measured joints, compared with E6's grasp point in the same episode;
  `outputs/analysis/grasp_offset.py`).
  - The gripper opens to 8 cm and the cup is 4.8 cm wide, so the margin is about ±1.6 cm.
  - GR00T follows the cup (correlation 0.87–0.96) with a constant bias, closes on air, then still does the place
    motion.
- **E8 (unfrozen vision)** halved the offset to 2.7 cm and removed the height bias, but still 1/100. A constant
  +x/+y bias of 2–3 cm remains, and it often closes 0.4–0.7 s early. Jitter is unchanged (0.81°).
- Likely contributors, none tested alone:
  - the default 224 × 224 input (1 cm is about 1 pixel in the front camera);
  - a "new embodiment" state encoder that the base model never trained;
  - a 16-step action head at 60 Hz (0.27 s per chunk);
  - only 1.3 passes over the data, because training is CPU-bound.

### Other policy families on the final data (E9, E10)

- **E9 SmolVLA, 37 %**: better localized than GR00T (median offset 1.9 cm) and smoother (0.24°).
  - Its gripper flips between open and closed 3–11 times around the grasp (ACT: 1).
  - In episode 6 it lifted the cup and then opened and dropped it.
- **E10 Diffusion, 52 %**: v2 + augmentation about doubles E2 (26 % → 50 % on the same 50 episodes). v2 and
  augmentation were not separated for Diffusion.
  - In the 8 recorded episodes its gripper is clean (1–3 flips, like ACT).
  - All 3 failures close on air 2–3 cm off, or 2.3 cm too high.
  - So E2's gripper flips, seen only in offline replay on v1, were never confirmed in closed loop and are absent
    in E10.
- **E9 + gripper filter** (`outputs/gripper_filter.py`: close after 3 "close" steps in a row, open only after 30
  "open" steps in a row; analysis only):
  - stopped at 12 of 100 episodes: 3/12 against E9's 4/12 on the same episodes. Inconclusive.
  - SmolVLA samples its actions, so the same episode can end differently from run to run.

### Instruction wording

The public eval mixes "blue cup" and "blue object". No policy showed a difference between the two phrasings:
E7 2/46 vs 2/54, E9 18/46 vs 19/54, E10 22/46 vs 30/54 (Diffusion does not read the text). The text axis could not
be tested, because ACT ignores it and the language models barely succeed.

## Environment notes (things that cost time)

- **Torch.** Blackwell needs the cu128 torch build in `.venv`. `uv sync` and `uv run` reinstall the locked build:
  call `.venv/bin/lerobot-train` and `.venv/bin/python` directly.
- **Video decoding.** There is no ffmpeg: pass `--dataset.video_backend=pyav`.
- **Simulator.** Rollouts run in `.venv-sim`: `source scripts/sim_env.sh`, then `python scripts/rollout.py ...`.
- **Memory.**
  - 31 GB of RAM fits one rollout at a time.
  - A rollout and a training run side by side slow the simulator about 3× (results are unaffected).
  - The machine crashed on 12-23 at 18:03 while three trainings ran in parallel (swap full; cause not confirmed).
  - `lerobot-train --resume=true --config_path=<checkpoint>/pretrained_model/train_config.json` resumes from a
    checkpoint.
- **GR00T speed.** GR00T training is CPU-bound: the Eagle preprocessing runs in the main process, so about 20
  samples/s whatever the batch size or worker count. The GPU waits about half the time.
- **GR00T instruction bug.** LeRobot 0.4.4 uses only the first sample's instruction for a whole training batch
  (`processor_groot.py`, `lang = lang[0]`, lerobot issue #2505). It is harmless here, because both phrasings mean
  the same.
- **GR00T versions.** N1.5 is what LeRobot 0.4.4 (the course's pinned version) supports. Newer LeRobot replaced it
  with N1.7, which needs a different environment.
- **SmolVLA command in `docs/lerobot_training.md` is broken.** `--policy.type=smolvla` builds a random, frozen
  vision-language model (`load_vlm_weights` defaults to false).
  - Start from `lerobot/smolvla_base` instead.
  - Its `--policy.input_features` override merges the base's camera1–3 into the config, and rollout then fails.
  - `outputs/smolvla_base_franka` is a copy of the base with `config.json` set to front + wrist cameras, 9-value
    state and 8-value action.
- **`tune_visual`.** Isaac-GR00T issues #260 and #611 report that unfreezing the vision encoder can overfit or make
  results worse.

## Files in this folder

| Path | What |
|---|---|
| `rollouts/` | per-episode rollout logs of every run, and the two summary files (copied from `logs/`) |
| `analysis/results.txt` | working notes with every number in this README, by date |
| `analysis/grasp_offset.py`, `analysis/offline_replay/` | analysis scripts (copied from `outputs/analysis/`) |
| `figures/` | brightness gap, augmentation check, round 1 loss, success and offline replay plots (copied from `outputs/figures/`) |
| `scripts/` | the run and helper scripts from `outputs/`; `smolvla_base_franka_config.json` is the edited `config.json` of `outputs/smolvla_base_franka` |
| `hf_cards/` | the two Hugging Face model cards (uploaded by `scripts/upload_hf.sh`) |
| `train_configs/` | the full `train_config.json` LeRobot saved with each final checkpoint (E1–E3 were started by hand and have no script, so this is their only exact record) |

These are copies. To run one, put it back where its header says (`outputs/...`) and run it from the repo root;
the scripts find the repo root from their own location. The `.npz` replay outputs, checkpoints and videos are not
copied.

To repeat a run, download the dataset to the `dataset.root` in its config, then on a copy of the config set
`resume` to false, `checkpoint_path` and `wandb.run_id` to null (E5/E6 were saved after the crash resume), and
pick a new `output_dir`:
`.venv/bin/lerobot-train --config_path=<that copy>`. E9 also needs `outputs/smolvla_base_franka` (the model files of
`lerobot/smolvla_base` with `scripts/smolvla_base_franka_config.json` as `config.json`).

## Files on the workstation

| Path | What |
|---|---|
| `outputs/run_round2_train.sh`, `run_round2_resume.sh` | E5/E6/E7 training, and the restart after the crash |
| `outputs/run_E8.sh`, `run_E9.sh`, `run_E10.sh` | one experiment each: train, 100-episode rollout, videos, phone videos |
| `outputs/run_rollouts.sh`, `run_round2_rollouts.sh` | rollouts (50 episodes in round 1, 100 in round 2) |
| `outputs/rollout_record.py`, `run_record_videos.sh` | rollout.py unchanged, plus a video and an action log per episode; options `--groot_fix`, `--gripper_filter`, `--video_eps` |
| `outputs/groot_smoothing.py`, `gripper_filter.py` | inference-time fixes (analysis only) |
| `outputs/run_E9_grip.sh` | the unfinished E9 + gripper filter run |
| `outputs/analysis/offline_replay/` | offline replay scripts; `results.txt` has every number above, by date |
| `outputs/analysis/grasp_offset.py` | grasp position and jitter from recorded episodes |
| `outputs/videos/<run>/epXXX_<status>.mp4/.npz` | episodes 0–7 per run (E6, E7_raw, E7_fix, E8, E9, E10, E9_grip_partial); `.npz` = actions, joints |
| `outputs/videos/phone/` | the same episodes side by side, portrait, for phones |
| `outputs/make_phone_video.py` | builds those |
| `outputs/cleanup_checkpoints.sh` | deletes intermediate checkpoints; `--drop-state` also deletes the optimizer state |

## Open items

- The E9 gripper filter run (`outputs/run_E9_grip.sh`, about 1.6 h alone) would show whether the gripper flips are
  what holds SmolVLA back.
- Brightening the rollout images about 1.4× for E5 would directly test the light-gap explanation (about 2.5 h of
  rollouts).
- Diffusion: v2 and augmentation are not separated (no "Diffusion, v2 without augmentation" run).
- E2 was never recorded in closed loop.
