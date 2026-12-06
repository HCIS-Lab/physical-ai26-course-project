# AGENTS.md — team_docs file map, progress, changelog

This folder is the team-owned layer of the Group 6 fork of `HCIS-lab/physical-ai26-course-project`.
The root [`../AGENTS.md`](../AGENTS.md) holds the binding write scope: agents may modify **this folder,
`my_specs/*.ttl`, and the root `AGENTS.md` itself**, and must treat the course code as read-only. Read the root file first if
you have not, then this one.

Audience: our own agents and our teammates' agents. Everything here is English.

## 1. Current state (as of 2026-12-07)

**The project has not started.** No GlowsAI instance has been used, no environment has been built, no
data has been recorded, no policy has been trained, and no report text has been written.

The team has **not yet chosen which Entry Level task to run**. That is the first blocking decision;
the second is the verification axis and its thresholds, which must be fixed before recording because
the spec decides how many episodes go in each cell. Nothing downstream of either should be built until
both are recorded in section 3.

| Task | Task ID | Objects | Success condition | Episode length |
|---|---|---|---|---|
| Cup Stacking | `HCIS-CupStacking-SingleArm-v0` | `blue_cup`, `pink_cup` | blue cup within 2 cm of the pink cup in x and y, and 8-10 cm higher | 20 s |
| Cutlery Arrangement | `HCIS-CutleryArrangement-SingleArm-v0` | `plate`, `fork`, `knife` | fork and knife each inside a 10x10 cm square centred 12 cm from the plate centre, fork at smaller x | 40 s |
| Toy Blocks Collection | `HCIS-ToyBlocksCollection-SingleArm-v0` | `green_block`, `blue_block`, `red_block`, `storage_box` | every block inside the storage-box footprint shrunk by 1 cm per side, 0-11 cm above the box bottom | 60 s |

An analysis on 2026-12-06 ranked Cup Stacking easiest (shortest episodes, one grasp, two tracked
objects), then Cutlery Arrangement, then Toy Blocks Collection, and proposed Image Augmentations
(V-AUG) as the cheapest honest verification axis because ACT and Diffusion Policy ignore the task text.
That is analysis, not a decision. Do not treat it as settled, and do not start task-specific work on
its basis.

Also unchanged: GlowsAI account credentials are not in the team's hands yet, so no GPU work is
possible. The submission is the NTHU Entry Level only, due 21 December, 12:00 noon, via NTU COOL.

## 2. Files

| File | What it is | Notes |
|---|---|---|
| `AGENTS.md` | This file: map, progress, changelog, conventions | Update it in the same commit as any file change here |
| `README.md` | Human quick start: clone, run the setup script, document index | Written by poeyjeong |
| `setup_team_env.sh` | Setup automation (469 lines): conda check, upstream remote, `make install-gen`, optional `make install-sim`, silent HF and W&B login prompts | See known gaps in section 4 |
| `submission_and_requirements.md` | Deadlines, GlowsAI credits, grading weights, zip structure | |
| `technical_report_format.md` | The seven mandatory report sections | |
| `workflow_and_commands.md` | Git rules, HF commands, environment setup, experiment checklist | |
| `report_draft.md` | Workspace for report prose before PDF export | Empty (0 bytes) |
| `Course_Project_Robot_Learning_from_Evaluation_Feedback.pdf` | The 23-page course spec shared across partner universities | Source of truth for tasks, recorder columns, rollout contract, report items |
| `Physical_AI_Course_Project.pdf` | The 2-page NTHU note: Entry Level only, 50 credits, deadlines, grading split | Overrides the spec where they differ |
| `GlowsAI Walkthrough.pdf` | 18 screenshot slides: login, instance creation, SSH, VNC, conda warnings | |
| `markdown/course-project-spec.md` | The spec as Markdown, page-anchored, with its four figures (six images) inlined | Regenerate with the tool below |
| `markdown/physical-ai-course-project.md` | The NTHU note as Markdown | |
| `markdown/glowsai-walkthrough.md` | The 18 slides as Markdown with OCR text and a link to each page image | OCR of screenshots; the image is authoritative |
| `Assets/course-project-spec/` | 6 figures extracted from the spec at native resolution: Figure 1 (p1), Figure 2 (p4), Figure 3 (p6), Figure 4a-c (p12) | PNG |
| `Assets/glowsai-walkthrough/` | 18 page renders of the walkthrough, 200 dpi | PNG |
| `tools/pdf_to_markdown.py` | Regenerates everything under `markdown/` and `Assets/` from the three PDFs | Needs `poppler-utils`, `tesseract`, and `file`; writes its temporary renders to `~/.hermes/cache/scratch` |

Run the converter from the repository root:

```bash
python3 team_docs/tools/pdf_to_markdown.py
```

It reads the PDFs in this folder, rewrites `markdown/` and `Assets/`, and prints the figure list and
file sizes. It is idempotent: the PDFs are the source, nothing downstream is edited by hand.

## 3. Open decisions

1. **Which task** (Cup Stacking / Cutlery Arrangement / Toy Blocks Collection). Blocks collection,
   training, and the report.
2. **Which verification axis** (`object_pose`, `image_augmentation`, `object_property`) and the numbers
   in its spec: area, cell counts, minimum episodes per cell. Must be fixed before recording, because
   the spec drives how many episodes go where.
3. **Policy** to train first (spec recommends Diffusion Policy, ACT, or GR00T), once the task is set.
4. **GlowsAI credentials**: assigned per team by the TA, delivery channel not yet known.

## 4. Known gaps in the setup script

Recorded here so nobody re-discovers them, and so the fix is visible before anyone runs it on GlowsAI:

- Lines 28-35 delete a repository-root `.env` unconditionally. The intent (keep credentials out of the
  repo) is right, but the repair is destructive, and `.gitignore` has no `.env` entry, so the rule is
  only enforced by that deletion.
- Line 157 adds `upstream` but leaves its push URL enabled. It should be `no_push`.
- Line 379 exports the shared HF account `HF_USER=poeyjeong` (lines 397 and 468 only print it).
- Lines 337, 404, and 431 block on `read` with no non-interactive path, so the script hangs over SSH or
  in any scripted run. A `--yes` flag plus `HF_TOKEN` / `WANDB_API_KEY` fallbacks would fix it.
- Line 298 initialises the IsaacLab submodule only on Windows; on Linux it relies on the Makefile.

Token handling itself is sound: silent input, immediate CLI login, variable unset. Nothing is written
into the repository; the CLIs keep their own credentials under `$HOME` (`~/.cache/huggingface/token`,
`~/.netrc`), so those files, not the repo, are the secret surface on each machine.

## 5. Changelog

- **2026-12-07** — Added this file, the root `AGENTS.md`, `markdown/` (three conversions),
  `Assets/` (six spec figures, eighteen slide renders), and `tools/pdf_to_markdown.py`. No course file
  touched. Progress remains "not started"; task still undecided.
- **2026-12-06** — Repository cloned at `main` = `1d662fc`; `upstream` added with push disabled.
  `team_docs/` received from poeyjeong (setup script, policy notes, report format, workflow).

## 6. Conventions

- English in every file, commit message, and code comment.
- No secrets: nothing pasted into a file, nothing committed. The shared HF token and W&B key travel
  through private chat only.
- `origin` is ours; `upstream` is fetch-only and gets no pushes at all. Branch, push the branch, open a
  pull request; direct pushes to `main` are forbidden by `workflow_and_commands.md`.
- Datasets and policies live on the Hub as `poeyjeong/<repo_name>` and `poeyjeong/<policy_name>`; the
  local copies sit in `datasets/poeyjeong/<repo_name>` and `checkpoints/<policy_name>` on the GlowsAI
  instance, both gitignored. Record the Hub commit hash of every dataset and checkpoint used in the report.
- Commit messages say what changed in `team_docs/`. Outside `team_docs/`, `my_specs/`, and the root
  `AGENTS.md`, the repository should stay identical to upstream.
