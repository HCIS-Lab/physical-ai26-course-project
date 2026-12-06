# Workflow and Commands

## Document Purpose

This file is the technical workflow guide, command reference, team collaboration policy, and experiment checklist for our 6-member team.

## End-to-End Project Workflow and Roadmap

```mermaid
graph TD
    A[Start Project and Setup Environment] --> B[Select 1 of 3 Predefined Tasks]
    B --> C[Data Collection: State Machine or Teleop]
    C --> D[Data Verification: store.py verify with .ttl spec]
    D --> E[Policy Training: lerobot-train]
    E --> F[Rollout Evaluation: rollout.py]
    F --> G[Store Comparison: store.py compare]
    G --> H{Coverage / Performance Check}
    H -->|Failed| C
    H -->|Passed| I[Technical Report Writing: 15-page PDF]
    I --> J[Presentation Prep: 5-minute talk]
    J --> K[Final Submission]
```

### Sequential Tasks

These tasks must be completed in order:

1. Environment Setup and Task Selection
2. Data Collection
3. Data Verification Ingest and Spec Checking
4. Policy Training on GPU (GlowsAI)
5. Rollout Evaluation and Store Comparison
6. Final Material Submission and Presentation

### Parallel and Background Tasks

These tasks can be completed concurrently:

- Writing `.ttl` spec files while data collection is ongoing.
- Drafting report Sections 1-3 (Task Description, Data Collection, and Policy Config) while waiting for policy training or data collection.
- Preparing presentation slides alongside report drafting.

## Team Git Rules and Collaboration

- **Branching Rule:** Direct push to `main` is forbidden. Always create a feature branch for a change, for example `feature/data-gen` or `feature/verification`.
- **Pull Request (PR):** Open a PR to merge an approved branch into `main`. At least 1 team member must review and approve the PR before it is merged.
- **English Only:** Commit messages, branch names, PR descriptions, and code comments must be written in English.
- **Team Sync and Notification:** Notify the team before major work changes. This includes updating checkpoints on Hugging Face, uploading a new dataset or model, changing dataset parameters, changing training parameters, or changing simulator experiment settings. Share the relevant repository, commit hash or checkpoint revision, and a short summary.

## Environment Setup and Switching

Use two separate Python environments:

- **General environment (`.venv`):** Use it for setup, data verification, dataset visualization, training, downloads, uploads, tests, and Hugging Face commands.
  - Install: `make install-gen`
  - Start: `make launch-gen`
- **Simulator environment (`.venv-sim`):** Use it for data collection, Isaac Sim, teleoperation, and policy rollout.
  - Install: `make install-sim`
  - Start: `make launch-sim`

Docker is also available with `make launch-isaaclab`.

**GlowsAI Notice:** Deactivate all active Conda environments before running project software. Otherwise, Conda library paths may conflict with the project environments.

> ⚠️ **CRITICAL GLOWSAI NOTICE: RELEASE INSTANCE AFTER USE!**
>
> Always click **Release Instance** on the GlowsAI console immediately after finishing your GPU tasks. Simply stopping the terminal or SSH connection does NOT stop credit deduction. Unreleased instances will continuously consume our limited 50 team credits!

## Git and Hugging Face Command Cheatsheet

### Keep Main and a Branch Updated

```bash
# Add and fetch the instructor repository once if it is not configured
git remote add upstream <upstream-repository-url>

# Sync local and origin main with the instructor's upstream repository
git fetch upstream
git checkout main
git merge upstream/main

# Update a feature branch from the latest main
git checkout feature/<short-task-name>
git merge main

# Create and work on a feature branch
git checkout -b feature/<short-task-name>

# Push a team branch for review
git push -u origin feature/<short-task-name>

# Open a pull request on GitHub
# Merge only after at least 1 team member reviews and approves
```

Do not push directly to `main`, even after syncing. Update `main` locally, create or update a feature branch, and merge through an approved pull request.

### Hugging Face Dataset and Checkpoint Commands

Our team uses one designated Hugging Face account:

- **Account Owner:** Plum Kaekeengam
- **HF Username (`HF_USER`):** `poeyjeong`
- **Team Repositories Base:** [huggingface.co/poeyjeong](https://huggingface.co/poeyjeong)

#### Hugging Face Access Token Security

- **Security Rule:** NEVER commit or hardcode Hugging Face Access Tokens (`hf_...`) into files in the Git repository.
- **Authentication Method:** Team members should receive the shared **Write-level Access Token** through private team chat. Enter it when prompted by `bash team_docs/setup_team_env.sh`, or authenticate with `hf auth login`. The token is stored locally, not in the repository; any local token file must remain gitignored.

Never commit large datasets, checkpoints, videos, or runtime output files to Git.

```bash
# Authenticate with Hugging Face if not using the setup script
hf auth login

# Upload a local dataset or checkpoint folder to Hugging Face
hf upload poeyjeong/<repo-name> <local-folder>

# Download a Hugging Face file to a local folder
hf download poeyjeong/<repo-name> <filename> --local-dir <local-folder>
```

For training, Hugging Face repositories and local dataset folders are also covered in [LeRobot Training](../docs/lerobot_training.md).

### Weights & Biases (W&B) Shared Dashboard

- **Purpose:** All team members share one W&B account so training metrics, loss curves, and evaluation rollouts are centralized in one web dashboard.
- **Setup:** The setup script can configure W&B during `bash team_docs/setup_team_env.sh`. To log in manually, run `wandb login <team-api-key>`. Get the API key from the private team chat. Never commit or hardcode the API key in Git repository files.
- **Usage in LeRobot Training:** Include `--wandb.enable=true` in `lerobot-train` commands so training logs upload automatically to the shared workspace.

## Experiment Recording Checklist

- [ ] Task selected and environment setup completed
- [ ] Dataset episode count, frame rate, and Hugging Face dataset URL or commit hash recorded
- [ ] Verification spec `.ttl` file recorded
- [ ] Verification coverage output log recorded
- [ ] Training hyperparameters recorded
- [ ] Loss curves recorded
- [ ] Hugging Face model URL or commit hash recorded
- [ ] Simulator success rate (%) recorded
- [ ] Comparison store log output recorded