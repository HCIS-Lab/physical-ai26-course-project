# Entry-Level Cup Stacking Runbook (Group 6)

Concise operator guide for running the Entry-Level Cup Stacking pipeline on the team's GlowsAI Linux GPU instance with `team_docs/run_entry_cup_stack.sh`. The script targets Linux x86_64 with GNU coreutils (`find -printf`, `awk`); it is not a Windows script.

## 1. What This Runs

- **Task:** Cup Stacking, Entry Level (`HCIS-CupStacking-SingleArm-v0`), 20 s episodes, one grasp, tracked objects `blue_cup` and `pink_cup`.
- **Verification axes:** Object Poses (`my_specs/cup_stacking/object_pose.ttl`, primary report axis: 2x2 grid per cup, >= 2 episodes/cell) plus Image Augmentations (`my_specs/cup_stacking/image_augmentation.ttl`, secondary lighting check: 2x2 intensity x color-temperature bins, >= 2 episodes/cell).
- **Collection:** Runs the scripted state machine (`scripts/datagen/generate.py`) headless in `.venv-sim` and records successful demonstrations as a LeRobot v3 dataset under `datasets/${HF_USER}/cup-stacking-entry`.
- **Verification:** Ingests the dataset into `stores/cup-stacking-entry` and checks it against both `.ttl` specs with `scripts/store.py verify`, halting before training if required coverage cells are short.
- **Training:** Trains a Diffusion Policy (default) on the verified dataset in `.venv` via `lerobot-train` and writes checkpoints to `outputs/train/<run-name>/`.
- **Rollout & Comparison:** Evaluates the `last/pretrained_model` checkpoint on the unmodified `eval/cup_stacking_eval.py` in `.venv-sim` and compares the resulting rollout log against dataset coverage with `scripts/store.py compare`.

## 2. Before You Start

1. **GlowsAI instance running:** Linux x86_64 GPU host (RTX 4090 or L40S; RT cores required for Isaac Sim camera rendering) with NVIDIA driver **570+**. Deactivate any active Conda environment first (`conda deactivate`): preflight stops the pipeline when `CONDA_DEFAULT_ENV` is set.
2. **Host tools on `PATH`:** `git`, `uv`, `ffmpeg`, and `make`.
3. **Disk space:** At least **~25 GB free** for `.venv-sim` (plus room for recorded videos and checkpoints; 40 GB total recommended).
4. **Credentials (never committed):** Supply the team's shared `HF_TOKEN` and `WANDB_API_KEY` either as environment variables or in a repository-root `.env` file (`HF_USER=poeyjeong`, `HF_TOKEN=...`, `WANDB_API_KEY=...`). The pipeline loads `.env` itself, so no manual login is needed for a run with `--push` or W&B. If you want the CLIs logged in outside the pipeline, run `bash team_docs/setup_team_env.sh --yes --load-env --skip-gen --skip-sim` **after** `make install-gen` has created `.venv` (the logins need `hf` and `wandb` from that environment; before it exists the script can only skip them). `setup_team_env.sh` keeps `.env` local-only and adds `.env` to `.git/info/exclude`; never edit `.gitignore` or commit tokens.
5. **Release the GlowsAI instance when done:** Stopping SSH does **not** stop credit billing. Click **Release Instance** in the GlowsAI console immediately after uploading or copying your artifacts.

## 3. Commands

Dry-run (prints every expanded command without a GPU or side effects):

```bash
bash team_docs/run_entry_cup_stack.sh --dry-run
```

Quick wiring check (`episodes=4`, `steps=200`, `eval-rounds=3` — **not reportable**, writes to its own
`cup-stacking-entry-smoke` dataset and store, and continues past the verify failure those 4 episodes
must produce):

```bash
bash team_docs/run_entry_cup_stack.sh --smoke --no-wandb
```

Full Entry-Level pipeline (one command):

```bash
bash team_docs/run_entry_cup_stack.sh --push
```

Useful single-stage overrides: `--stage preflight|setup|collect|verify|train|rollout|compare|all`, `--skip-setup`, `--episodes N`, `--steps N`, `--eval-rounds N`, `--policy diffusion|act`, `--seed N`, `--batch N`, `--steps-eval`, `--dataset-name NAME`, `--resume`, `--run-name <name>`, `--no-wandb`, `--continue-on-verify-fail`. A standalone `--stage rollout` or `--stage compare` needs `--run-name` of an existing training run (and, for compare, `ROLLOUT_LOG=<path>` or a prior rollout in the same run directory).

## 4. Stage Table

| Stage | Command run | Expected wall clock (RTX 4090) | Artifact produced |
|---|---|---|---|
| `preflight` | Checks `nvidia-smi`, an inactive Conda env, `git`/`ffmpeg` (plus `make` or `uv` where that stage uses them), `.venv`, `.venv-sim`; prints settings | < 5 s | Console settings block |
| `setup` | `bash team_docs/setup_team_env.sh --yes --skip-login` | 15–30 min first run (~30 s cached) | `.venv/`, `.venv-sim/`, `outputs/entry_cup_stack/<run>/setup.log` |
| `collect` | `(source scripts/sim_env.sh && python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-v0 --num_demos 40 --num_envs 1 --seed 42 --device cuda --headless --enable_cameras --record --use_lerobot_recorder --lerobot_dataset_repo_id poeyjeong/cup-stacking-entry)` | 8–15 min (40 attempts) | `datasets/poeyjeong/cup-stacking-entry/` (`meta/info.json`, parquet + MP4s), `collect.log` |
| `verify` | `uv run python scripts/store.py ingest ...` then `store.py verify --store stores/cup-stacking-entry --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl --format text` (+ `hf upload` if `--push`) | 10–30 s | `stores/cup-stacking-entry/findings/`, `stores/cup-stacking-entry/figures/`, `ingest.log`, `verify.log` |
| `train` | `.venv/bin/lerobot-train --dataset.repo_id=poeyjeong/cup-stacking-entry --dataset.root=datasets/poeyjeong/cup-stacking-entry --policy.type=diffusion --policy.device=cuda --output_dir=outputs/train/<run> --job_name=<run> --policy.repo_id=poeyjeong/cup-stacking-entry-diffusion --policy.push_to_hub=<bool> --batch_size=8 --steps=20000 --wandb.enable=true` | 45–90 min (20k steps, batch 8) | `outputs/train/<run>/checkpoints/last/pretrained_model/`, `train.log` |
| `rollout` | `(source scripts/sim_env.sh && python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-diffusion --policy_checkpoint_path=outputs/train/<run>/checkpoints/last/pretrained_model --device=cuda --enable_cameras --headless --eval_rounds=50 --seed=42)` | 10–20 min (50 rounds) | `outputs/rollout/<timestamp>.jsonl`, `rollout.log` |
| `compare` | `uv run python scripts/store.py compare --store stores/cup-stacking-entry --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl --rollout-log outputs/rollout/<timestamp>.jsonl --format text` | 10–20 s | `stores/cup-stacking-entry/figures/compare/`, `compare.log`, `outputs/entry_cup_stack/<run>/summary.md` |

## 5. What to Paste into the Report

At the end of every run, open `outputs/entry_cup_stack/<run>/summary.md` for the consolidated paths and
the verdicts parsed from `verify.log` and `compare.log`, then pull exact evidence from:

- **Report Section 2 (Dataset):**
  - Episode count, total frames, `fps`, and observation/action dimensions (`observation.state` `(9,)`, `observation.images.front` `(480, 640, 3)`, `observation.images.wrist` `(480, 640, 3)`, `action` `(8,)`) from `datasets/${HF_USER}/cup-stacking-entry/meta/info.json` and `collect.log`.
  - Hugging Face dataset URL and commit hash (`https://huggingface.co/datasets/${HF_USER}/cup-stacking-entry`).
- **Report Section 3 (Data Verification):**
  - The filled specification `my_specs/cup_stacking/object_pose.ttl` (plus secondary lighting spec `my_specs/cup_stacking/image_augmentation.ttl`).
  - Verification text output from `outputs/entry_cup_stack/<run>/verify.log` (per-requirement coverage lines plus the `RESULT:` verdict for each spec).
  - Coverage heatmap figures from `stores/cup-stacking-entry/figures/`.
- **Report Section 4 (Policy Training & Rollout Evaluation):**
  - Policy type, hyperparameters (`batch_size`, `steps`, `seed`, action horizon), and W&B loss curve from `outputs/train/<run>/checkpoints/last/pretrained_model/train_config.json` and `train.log` (plus HF checkpoint URL/hash if pushed).
  - Overall rollout success rate from `outputs/entry_cup_stack/<run>/rollout.log`.
  - In-distribution vs. out-of-distribution breakdown table and comparison figures from `outputs/entry_cup_stack/<run>/compare.log` and `stores/cup-stacking-entry/figures/compare/`.

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| No GPU / `nvidia-smi` empty or missing | Running on a CPU host or driver not loaded | Switch to the GlowsAI GPU instance (driver 570+); use `--dry-run` locally to inspect commands without a GPU. |
| `ffmpeg` missing | System package not installed | Run `sudo apt-get update && sudo apt-get install -y ffmpeg` on Ubuntu, then rerun. |
| `.venv-sim` missing | Simulator environment not built yet (or `--skip-setup` used too early) | Run `make install-sim` (or rerun without `--skip-setup`); requires ~25 GB free disk space. |
| Dataset directory empty or `meta/info.json` missing after `collect` | State machine recorded zero successful episodes (`--num_demos` counts attempts, and only succeeded episodes are exported) | Inspect `[Data Usage]` lines in `outputs/entry_cup_stack/<run>/collect.log`, verify GPU/camera rendering, and raise `--episodes` (e.g., `--episodes 60`). |
| `verify` reports short cells and stops before training | One or more pose or lighting grid cells have fewer than `minEpisodesPerCell` episodes | Run `uv run python scripts/store.py explore --store stores/cup-stacking-entry`, then re-run `--stage collect --resume --episodes <higher-total>` (`--resume` continues the existing dataset and counts its episodes toward `--episodes`) with a different `--seed` to fill short cells, then re-run `--stage verify` (only use `--continue-on-verify-fail` for debugging). |
| `train` refuses `outputs/train/<run>` | `lerobot-train` never overwrites an existing `--output_dir` | Pass a fresh `--run-name <new-name>`. |
| `rollout` never terminates and prints no success rate | `--eval_rounds=0` runs indefinitely | Always pass a positive `--eval-rounds N` (the pipeline enforces `N >= 1`). |
| W&B disabled or auth error | `--no-wandb` passed, or `wandb login` has not been run | Run `wandb login` (or `bash team_docs/setup_team_env.sh --yes --load-env --skip-gen --skip-sim`), or intentionally run with `--no-wandb`. |

## 7. Known Limits

- **No `--json` from `store.py` in this pipeline:** `verify --json` and `compare --json` crash on any `image_augmentation` spec (`TypeError: Object of type Decimal is not JSON serializable`, an upstream defect in the read-only `scripts/store.py`). The pipeline reads the plain-text reports instead; do not add `--json` back without fixing the course script first.
- **Declared collection-side randomization edit:** The cup-stacking task configuration (`packages/simulator/src/simulator/tasks/cup_stacking/cup_stacking_env_cfg.py`) was edited to align collection-side object-position and lighting randomization with the evaluation box. This edit is declared in `team_docs/AGENTS.md` and **must be disclosed in the report**, noting that rollout evaluation still runs against the unmodified `eval/cup_stacking_eval.py`.
- **Coverage is a diagnostic, not a performance claim:** Passing `store.py verify` (or high in-distribution coverage in `store.py compare`) only establishes that recorded demonstrations covered the specified pose and lighting bins. It does not guarantee high policy success rate or generalization outside the covered ranges.
