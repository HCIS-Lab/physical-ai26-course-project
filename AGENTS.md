# AGENTS.md — working rules for AI agents in this repository

This repository is the Group 6 fork of `HCIS-lab/physical-ai26-course-project`, for the NTHU
Physical AI course project *Robot Learning from Evaluation Feedback*. Humans and their agents work
here together, so the rules below are about **where** you may write, not only about what you may do.

**Read `team_docs/AGENTS.md` before any task.** It holds the file map, the current progress state,
the changelog, and the local conventions. `team_docs/README.md` explains the setup script for humans.

## 1. Write scope

| Path | What it is | You may |
|---|---|---|
| `team_docs/` | Team-owned layer: setup script, notes, report draft, PDF conversions, assets, tools | **Read and write** |
| `my_specs/*.ttl` | The filled-in verification requirement for the axis we check | **Read and write** (create the folder when needed) |
| `AGENTS.md` (repository root) | These rules | Edit only when a rule itself must change; routine work never touches it |

Everything else is course material. Treat it as **read-only**:

- `packages/`, `scripts/`, `eval/`, `specs/`, `queries/`, `tests/`, `docs/`
- `Makefile`, `pyproject.toml`, `uv.lock`, `Dockerfile`, `requirements-sim.txt`, `README.md`, `LICENSE`
- `dependencies/IsaacLab` (git submodule)

Section 5.4.3 of the spec invites collection-side changes to `packages/simulator/src/simulator/tasks/`
and to the state-machine constants. That is a course-code edit: propose it in `team_docs/` and let a
human sign off before touching it, and state in the report that rollout still uses `eval/`. The
cup-stacking edit this branch carries (spawn centres, pose jitter, light ranges, reference weights) is
declared in `team_docs/AGENTS.md` §6 and was requested by the team lead on `exp/entry-cup-stack`.

If course code appears broken, report it in `team_docs/` and let a human raise it upstream. Do not
patch it locally: the graders run the course code, and a local patch makes our numbers unreproducible.

## 2. Git rules

- `origin` is our fork; push only there, and never directly to `main`. `team_docs/workflow_and_commands.md`
  requires a feature branch plus a pull request with one review, so branch, push the branch, open a PR.
- `upstream` is the course repository and is fetch-only. The push URL is disabled on purpose; do not
  re-enable it. Never push to upstream at all; a human-approved collection-side edit goes to a
  branch on our fork and must be declared in the report.
- Never commit secrets, datasets, checkpoints, rollout logs, or verification stores. Datasets and
  checkpoints live on the Hugging Face Hub (`HF_USER=poeyjeong`); run outputs live in `datasets/`,
  `outputs/`, `checkpoints/`, `stores/`, all gitignored.

## 3. `my_specs/*.ttl`

- One spec per axis, copied from `specs/<task>/`: `object_pose.ttl`, `image_augmentation.ttl`,
  `object_property.ttl`. Task folder slugs are `cup_stacking`, `cutlery_arrangement`,
  `toy_blocks_collection`.
- Every `TODO` in the shipped files is a quoted placeholder. Replace each with an **unquoted number**
  (SHACL rejects a number written as a string) or, where the file asks for text, a quoted phrase.
  Parameters differ per axis: `areaXMin`/`areaXMax`, `areaYMin`/`areaYMax`, `numCellW`/`numCellH`,
  `minEpisodesPerCell` for poses; `intensityMin`/`intensityMax`, `colorTemperatureMin`/`colorTemperatureMax`,
  `numBinsIntensity`/`numBinsColorTemperature`, `minEpisodesPerCell` for lighting;
  `minEpisodesPerReference` for the colour wording. `docs/object_pose.md`, `docs/image_augmentation.md`,
  and `docs/object_property.md` explain how to choose each value.
- Keep the name and colour phrases in `object_property.ttl` verbatim. They come from the evaluation
  files; rewording them makes instructions count as unrecognized references.
- The task and the axis are **chosen**: Cup Stacking (`HCIS-CupStacking-SingleArm-v0`), Entry Level,
  with Object Poses (`my_specs/cup_stacking/object_pose.ttl`) as the report's axis and Image
  Augmentations as a secondary check. The numbers and the reasoning are in `team_docs/AGENTS.md` §3.
  Do not add a spec for another task or axis until that decision is recorded there.

## 4. Course facts that constrain the work (NTHU)

- Entry Level only. The Advanced Level and the leaderboard are not evaluated for NTHU students, so do
  not plan custom tasks, custom environments, or leaderboard chasing, and never mark report items
  "(Advanced)".
- Materials and slides due **21 December, 12:00 noon**. The platform is the one named in the NTHU
  announcement (NTU COOL); `team_docs/Physical_AI_Course_Project.pdf` states only the deadline and the upload.
- Deliverable: a single English PDF report of at most 15 pages, packaged as `<group-id>_cp.zip` with
  `report.pdf` and `presentation_slides.pdf` (or `.pptx`) at the zip root and no enclosing folder.
- GPU work happens on the team's GlowsAI instance, not on a laptop. Release the instance after a run;
  credits are the budget.

## 5. Keeping the map accurate

`team_docs/AGENTS.md` is the index of our layer. In the **same commit** that adds, renames, or deletes
a file under `team_docs/`, update its file table and add a changelog line. An agent that changes files
without updating the map leaves the next agent working from a stale description.

## 6. Style

- English only in commits, docs, comments, and report drafts.
- No secrets in any file: no tokens, passwords, or `.env` contents. Read tokens with hidden input and
  pass them to CLIs, never into the repository.
