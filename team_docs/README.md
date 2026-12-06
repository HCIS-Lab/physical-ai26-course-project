# Team Documentation

## Quick Start for Team Members

1. **Clone the team fork and open it in VS Code:**

   ```bash
   git clone <team-repo-url>
   cd <team-repo-directory>
   code .
   ```

2. **Choose the right terminal:** On Windows, switch the VS Code terminal profile to **Git Bash** before running the setup script.

   *Note for Windows users:* If setup reports missing `make` or `ffmpeg`, open PowerShell and run `winget install ezwinports.make` or `winget install Gyan.FFmpeg`, as applicable. Restart VS Code after installation.

   *Note for Windows Users:* If the setup script automatically installs missing tools (`make`, `uv`, or `ffmpeg`) via `winget`, you must restart VS Code or Git Bash once so Windows updates your terminal PATH environment.

3. **Run automated setup:**

   ```bash
   bash team_docs/setup_team_env.sh
   ```

   The script configures the Git upstream remote, deactivates active Conda environments, installs the General Environment (`.venv`), checks for an NVIDIA GPU and offers to install the Simulator Environment (`.venv-sim`), and guides you through Hugging Face login.

## Title and Purpose

`team_docs/` is an internal documentation folder for our 6-member team and AI agents working on the NTHU Physical AI Course Project (Entry Level Only).

## Language Requirement

**All documentation, commit messages, code comments, and report drafts MUST be written in English.** English writing helps the team collaborate effectively and keeps project context compatible with AI tools and agents.

## Document Index

- [`submission_and_requirements.md`](submission_and_requirements.md): Project management, deadlines, GlowsAI credits, grading rules, and submission ZIP structure.
- [`technical_report_format.md`](technical_report_format.md): The 7 mandatory sections for the Technical Report, based on the course PDF specifications.
- [`workflow_and_commands.md`](workflow_and_commands.md): Git rules, Hugging Face commands, environment setup, and the experiment checklist.
- [`report_draft.md`](report_draft.md): Workspace for drafting report sections before PDF export.

## Repository Clean-up

`team_docs/` is only for team coordination. The official submission requires only `<group-id>_cp.zip`. Team members may optionally delete this `team_docs/` folder before final submission if they want to clean up the GitHub repository.