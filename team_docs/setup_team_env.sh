#!/usr/bin/env bash

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
    COLOR_RESET=$'\033[0m'
    COLOR_BLUE=$'\033[1;34m'
    COLOR_GREEN=$'\033[1;32m'
    COLOR_YELLOW=$'\033[1;33m'
    COLOR_RED=$'\033[1;31m'
else
    COLOR_RESET=''
    COLOR_BLUE=''
    COLOR_GREEN=''
    COLOR_YELLOW=''
    COLOR_RED=''
fi

info() { printf '%s[INFO]%s %s\n' "$COLOR_BLUE" "$COLOR_RESET" "$*"; }
success() { printf '%s[OK]%s %s\n' "$COLOR_GREEN" "$COLOR_RESET" "$*"; }
warn() { printf '%s[NOTICE]%s %s\n' "$COLOR_YELLOW" "$COLOR_RESET" "$*"; }
error() { printf '%s[ERROR]%s %s\n' "$COLOR_RED" "$COLOR_RESET" "$*" >&2; }

usage() {
    cat <<'EOF'
Usage: bash team_docs/setup_team_env.sh [OPTIONS]

Options:
  -y, --yes         Non-interactive mode (no prompts; install .venv-sim on GPU hosts unless --skip-sim)
  --skip-gen        Skip General Environment (.venv) installation
  --skip-sim        Skip Simulator Environment (.venv-sim) installation
  --skip-login      Skip Hugging Face and Weights & Biases login
  --load-env        Load repository-root .env before reading environment variables
  -h, --help        Show this help message and exit
EOF
}

opt_yes=0
opt_skip_gen=0
opt_skip_sim=0
opt_skip_login=0
opt_load_env=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        -y|--yes)
            opt_yes=1
            shift
            ;;
        --skip-gen)
            opt_skip_gen=1
            shift
            ;;
        --skip-sim)
            opt_skip_sim=1
            shift
            ;;
        --skip-login)
            opt_skip_login=1
            shift
            ;;
        --load-env)
            opt_load_env=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            error "Unknown option: $1"
            usage >&2
            exit 2
            ;;
    esac
done

# Non-interactive runs (explicit --yes or non-TTY stdin) must never block on read.
non_interactive=0
if [[ "$opt_yes" -eq 1 || ! -t 0 ]]; then
    non_interactive=1
fi

if [[ -f "$REPO_ROOT/.env" ]]; then
    exclude_file="$REPO_ROOT/.git/info/exclude"
    if command -v git >/dev/null 2>&1 && git rev-parse --git-dir >/dev/null 2>&1; then
        exclude_file="$(git rev-parse --git-path info/exclude)"
    fi
    # Keep root .gitignore untouched (course file) and exclude .env locally instead.
    mkdir -p "$(dirname "$exclude_file")"
    touch "$exclude_file"
    if ! grep -Fxq '.env' "$exclude_file"; then
        if [[ -s "$exclude_file" ]] && [[ "$(tail -c 1 "$exclude_file" | wc -l)" -eq 0 ]]; then
            printf '\n.env\n' >> "$exclude_file"
        else
            printf '.env\n' >> "$exclude_file"
        fi
    fi
    warn "Repository-root .env is kept as a local-only file and ignored via .git/info/exclude."
fi

if [[ "$opt_load_env" -eq 1 ]]; then
    if [[ -f "$REPO_ROOT/.env" ]]; then
        info "Loading environment variables from repository-root .env (values are not printed)."
        set -a
        # shellcheck disable=SC1091
        . ./.env
        set +a
    else
        warn "--load-env was set, but no repository-root .env file exists."
    fi
fi

windows_path_restart_notice() {
    printf '\n'
    printf '%s\n' '******************************************************************'
    printf '%s\n' '[ACTION REQUIRED] Windows PATH updated for newly installed tools!'
    printf '%s\n' '👉 Please CLOSE and RESTART VS Code,'
    printf '%s\n' '   then rerun: bash team_docs/setup_team_env.sh'
    printf '%s\n' '******************************************************************'
    printf '\n'
}

run_winget_install() {
    local package_id="$1"
    local output=''
    local install_status=1

    if command -v winget >/dev/null 2>&1; then
        if output="$(winget install "$package_id" --accept-source-agreements --accept-package-agreements 2>&1)"; then
            install_status=0
        else
            install_status=$?
        fi
    elif command -v powershell.exe >/dev/null 2>&1; then
        if output="$(powershell.exe -NoProfile -Command "winget install $package_id --accept-source-agreements --accept-package-agreements" 2>&1)"; then
            install_status=0
        else
            install_status=$?
        fi
    elif command -v powershell >/dev/null 2>&1; then
        if output="$(powershell -NoProfile -Command "winget install $package_id --accept-source-agreements --accept-package-agreements" 2>&1)"; then
            install_status=0
        else
            install_status=$?
        fi
    else
        return 127
    fi

    if [[ -n "$output" ]]; then
        printf '%s\n' "$output"
    fi
    if printf '%s\n' "$output" | grep -Eiq 'already installed|no available upgrade found'; then
        return 10
    fi
    return "$install_status"
}

already_installed_notice() {
    local tool_name="$1"
    warn "${tool_name} is already installed on Windows, but not detected in this terminal session."
    printf '%s\n' "👉 Please CLOSE and RESTART VS Code (or open a new Git Bash terminal), then rerun this script."
}

on_error() {
    local exit_code=$?
    error "Setup stopped at line ${BASH_LINENO[0]} (exit code ${exit_code})."
    exit "$exit_code"
}
trap on_error ERR

run_make_target() {
    local target="$1"
    info "Running: make ${target}"
    if make "$target"; then
        success "make ${target} completed."
    else
        error "make ${target} failed. Review the output above and resolve the issue before continuing."
        exit 1
    fi
}

printf '%s\n' "${COLOR_BLUE}========================================${COLOR_RESET}"
printf '%s\n' "${COLOR_BLUE} Physical AI Course Project Setup${COLOR_RESET}"
printf '%s\n' "${COLOR_BLUE}========================================${COLOR_RESET}"

os_name="$(uname -s 2>/dev/null || printf 'unknown')"
case "$os_name" in
    MINGW*|MSYS*|CYGWIN*)
        warn "Windows users: Please ensure you are running this script inside Git Bash in VS Code."
        ;;
    Darwin*)
        info "macOS detected."
        ;;
    Linux*)
        info "Linux detected."
        ;;
    *)
        warn "Could not identify the operating system (${os_name})."
        ;;
esac

info "Checking for active Conda environments..."
if [[ -n "${CONDA_DEFAULT_ENV:-}" ]]; then
    warn "Conda environment '${CONDA_DEFAULT_ENV}' is active. Deactivating Conda to avoid library path conflicts."
    if ! command -v conda >/dev/null 2>&1; then
        error "Conda is active but the conda command is unavailable. Deactivate Conda in your terminal, then rerun this script."
        exit 1
    fi
    if ! eval "$(conda shell.bash hook)"; then
        error "Could not initialize Conda for this Bash session. Run 'conda deactivate' in your terminal, then rerun this script."
        exit 1
    fi
    while [[ -n "${CONDA_DEFAULT_ENV:-}" ]]; do
        if ! conda deactivate; then
            error "Could not deactivate Conda. Run 'conda deactivate' in your terminal, then rerun this script."
            exit 1
        fi
    done
    success "Active Conda environments have been deactivated for this setup process."
else
    success "No active Conda environment found."
fi

info "Checking the Git repository and upstream remote..."
if ! command -v git >/dev/null 2>&1 || ! git rev-parse --show-toplevel >/dev/null 2>&1; then
    error "Run this script from a checked-out project repository."
    exit 1
fi
if git remote get-url upstream >/dev/null 2>&1; then
    info "The upstream remote is already configured; leaving its fetch URL unchanged."
else
    git remote add upstream https://github.com/HCIS-lab/physical-ai26-course-project
    success "Added the instructor repository as the upstream remote."
fi
# Upstream is fetch-only; block accidental pushes to the instructor repository.
git remote set-url --push upstream no_push
info "Disabled upstream pushes (push URL set to no_push)."

if ! command -v make >/dev/null 2>&1; then
    error "'make' command was not found."
    case "$os_name" in
        MINGW*|MSYS*|CYGWIN*)
            info "'make' is missing. Attempting to install GNU Make automatically via winget..."
            install_result=1
            if run_winget_install ezwinports.make; then
                install_result=0
            else
                winget_result=$?
                if [[ "$winget_result" -eq 10 ]]; then
                    already_installed_notice "Make"
                    exit 0
                fi
            fi

            if [[ "$install_result" -eq 0 ]]; then
                windows_path_restart_notice
                exit 0
            fi

            error "Automatic installation failed or winget is unavailable."
            printf '%s\n' "👉 Windows Users Fix: Open PowerShell or Command Prompt and run:"
            printf '%s\n' "  winget install ezwinports.make"
            printf '%s\n' "Then restart VS Code and rerun this script."
            ;;
        *)
            error "Install GNU Make, then rerun this script."
            ;;
    esac
    exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    error "'ffmpeg' command was not found."
    case "$os_name" in
        MINGW*|MSYS*|CYGWIN*)
            info "'ffmpeg' is missing. Attempting to install FFmpeg via winget..."
            ffmpeg_install_result=1
            if run_winget_install Gyan.FFmpeg; then
                ffmpeg_install_result=0
            else
                winget_result=$?
                if [[ "$winget_result" -eq 10 ]]; then
                    already_installed_notice "FFmpeg"
                    exit 0
                fi
            fi

            if [[ "$ffmpeg_install_result" -eq 0 ]]; then
                windows_path_restart_notice
                exit 0
            fi

            error "Automatic FFmpeg installation failed or winget is unavailable."
            printf '%s\n' "Windows Users Fix: Open PowerShell or Command Prompt and run:"
            printf '%s\n' "  winget install Gyan.FFmpeg"
            printf '%s\n' "Then restart VS Code and rerun this script."
            ;;
        Darwin*)
            error "Install FFmpeg with this command, then rerun this script:"
            printf '%s\n' "  brew install ffmpeg"
            ;;
        Linux*)
            error "Install FFmpeg with this command, then rerun this script:"
            printf '%s\n' "  sudo apt-get install ffmpeg"
            ;;
        *)
            error "Install FFmpeg for your operating system, then rerun this script."
            ;;
    esac
    exit 1
fi

# Make user-local uv installs available to this script and child processes.
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

if ! command -v uv >/dev/null 2>&1; then
    info "'uv' is missing. Installing uv automatically..."
    uv_install_result=1
    uv_installed_with_winget=0

    if command -v curl >/dev/null 2>&1 && curl -LsSf https://astral.sh/uv/install.sh | sh; then
        uv_install_result=0
    else
        case "$os_name" in
            MINGW*|MSYS*|CYGWIN*)
                warn "The uv install script could not run. Trying the Windows package manager as a fallback..."
                if command -v winget >/dev/null 2>&1; then
                    if winget install astral-sh.uv --accept-source-agreements --accept-package-agreements; then
                        uv_install_result=0
                        uv_installed_with_winget=1
                    fi
                elif command -v powershell.exe >/dev/null 2>&1; then
                    if powershell.exe -NoProfile -Command 'winget install astral-sh.uv --accept-source-agreements --accept-package-agreements'; then
                        uv_install_result=0
                        uv_installed_with_winget=1
                    fi
                elif command -v powershell >/dev/null 2>&1; then
                    if powershell -NoProfile -Command 'winget install astral-sh.uv --accept-source-agreements --accept-package-agreements'; then
                        uv_install_result=0
                        uv_installed_with_winget=1
                    fi
                fi
                ;;
            *)
                error "Could not install uv. Check your internet connection and install uv manually from https://docs.astral.sh/uv/getting-started/installation/."
                exit 1
                ;;
        esac
    fi

    if [[ "$uv_installed_with_winget" -eq 1 ]]; then
        windows_path_restart_notice
        exit 0
    fi

    hash -r
    if ! command -v uv >/dev/null 2>&1; then
        if [[ "$uv_install_result" -eq 0 ]]; then
            error "uv installation completed, but uv is not available in this terminal. Restart the terminal and rerun this script."
        else
            error "Automatic uv installation failed or winget is unavailable. Install uv manually, then rerun this script."
        fi
        exit 1
    fi
    success "uv is installed and available."
else
    success "uv is already installed."
fi

gen_status="installed"
printf '\n'
if [[ "$opt_skip_gen" -eq 1 ]]; then
    gen_status="skipped (--skip-gen)"
    warn "Skipping General Environment (.venv) setup (--skip-gen)."
    if [[ ! -d "$REPO_ROOT/.venv" ]]; then
        warn "General Environment (.venv) was not found; run 'make install-gen' before training or verification."
    fi
else
    info "Setting up the General Environment (.venv)..."
    case "$os_name" in
        MINGW*|MSYS*|CYGWIN*)
            info "Windows detected: Running 'uv sync --no-install-package torchcodec' to bypass non-Windows wheel dependencies..."
            info "Initializing project submodules..."
            if ! git submodule update --init --recursive; then
                error "Could not initialize project submodules."
                exit 1
            fi
            if uv sync --no-install-package torchcodec; then
                success "General Environment (.venv) setup completed."
            else
                error "Windows General Environment setup failed while running 'uv sync --no-install-package torchcodec'."
                exit 1
            fi
            ;;
        *)
            run_make_target install-gen
            ;;
    esac
fi

simulator_status="not installed"
printf '\n'
if [[ "$opt_skip_sim" -eq 1 ]]; then
    simulator_status="skipped (--skip-sim)"
    warn "Skipping Simulator Environment (.venv-sim) setup (--skip-sim)."
else
    case "$os_name" in
        MINGW*|MSYS*|CYGWIN*)
            simulator_status="skipped (Windows host)"
            printf '\n'
            printf '%s\n' "${COLOR_YELLOW}====================================================================${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}[NOTICE] Windows OS Detected - Skipping Local Isaac Sim Setup (.venv-sim)${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}====================================================================${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}• Isaac Sim (.venv-sim) requires a native Linux host environment.${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}• What you CAN do on this Windows PC:${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}  - General environment (.venv) tasks: dataset inspection, report drafting,${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}    code editing, and Hugging Face syncing.${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}• What to use for Isaac Sim and Data Collection:${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}  - Use our team's GlowsAI Cloud VM (Linux GPU) for simulation, teleop,${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}    recording, and rollout evaluation.${COLOR_RESET}"
            printf '%s\n' "${COLOR_YELLOW}====================================================================${COLOR_RESET}"
            ;;
        Linux*)
            info "Checking for an NVIDIA GPU..."
            if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L 2>/dev/null | grep -q 'GPU '; then
                success "NVIDIA GPU detected! This machine can run Isaac Sim locally."
                if [[ "$non_interactive" -eq 1 ]]; then
                    info "Non-interactive mode: installing Simulator Environment (.venv-sim) without prompting."
                    run_make_target install-sim
                    simulator_status="installed"
                else
                    while true; do
                        read -r -p "Do you want to install the Simulator Environment (.venv-sim)? (y/n) " install_sim
                        install_sim="$(printf '%s' "$install_sim" | tr '[:upper:]' '[:lower:]')"
                        case "$install_sim" in
                            y|yes)
                                run_make_target install-sim
                                simulator_status="installed"
                                break
                                ;;
                            n|no)
                                simulator_status="skipped by choice"
                                info "Skipping Simulator Environment setup."
                                break
                                ;;
                            *)
                                warn "Please answer y or n."
                                ;;
                        esac
                    done
                fi
            else
                simulator_status="skipped (no NVIDIA GPU detected)"
                printf '\n'
                printf '%s\n' "${COLOR_YELLOW}============================================================${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} Notice: No NVIDIA GPU detected on this machine.${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} What you CAN do on this PC: Documentation, report drafting,${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} .ttl spec verification, and Hugging Face asset syncing.${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} What you CANNOT do on this PC: Local Isaac Sim data${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} collection and model training.${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW} Next step: Use our GlowsAI Cloud VM for GPU simulation tasks.${COLOR_RESET}"
                printf '%s\n' "${COLOR_YELLOW}============================================================${COLOR_RESET}"
            fi
            ;;
        *)
            simulator_status="skipped (native Linux required)"
            info "Skipping local Simulator Environment setup; Isaac Sim requires a native Linux host."
            ;;
    esac
fi

printf '\n'
info "Hugging Face setup"
export PATH="$PWD/.venv/Scripts:$PWD/.venv/bin:$PATH"
export HF_USER="${HF_USER:-poeyjeong}"
info "Our team uses the shared Hugging Face account: ${HF_USER}."
info "Never commit or hardcode the shared access token in repository files."
success "Set HF_USER=${HF_USER} for this session."

if [[ "$opt_skip_login" -eq 1 ]]; then
    warn "Skipping Hugging Face login (--skip-login)."
else
    if command -v hf >/dev/null 2>&1; then
        hf_command="hf"
        hf_retry_command="hf auth login"
        hf_token_command=(hf auth login --token)
    elif command -v huggingface-cli >/dev/null 2>&1; then
        hf_command="huggingface-cli"
        hf_retry_command="huggingface-cli login"
        hf_token_command=(huggingface-cli login --token)
    else
        hf_command=""
        warn "Neither 'hf' nor 'huggingface-cli' is available in .venv. Hugging Face login is skipped; install the CLI or activate the General Environment and retry."
    fi

    if [[ -n "$hf_command" ]]; then
        if [[ -n "${HF_TOKEN:-}" ]]; then
            info "Authenticating with Hugging Face using HF_TOKEN from environment..."
            if "${hf_token_command[@]}" "$HF_TOKEN"; then
                unset HF_TOKEN
                success "Hugging Face authentication completed. The token is stored locally by the Hugging Face CLI."
            else
                unset HF_TOKEN
                error "Hugging Face authentication failed. You can retry later with '${hf_retry_command}'."
                exit 1
            fi
        elif [[ "$non_interactive" -eq 1 ]]; then
            warn "Non-interactive mode and HF_TOKEN is not set; skipping Hugging Face login. Authenticate later with '${hf_retry_command}'."
        else
            printf '\n'
            info "Team Username: ${HF_USER}"
            info "Token Type: Shared Hugging Face Access Token (Write Role)"
            info "Expected Format: Starts with hf_... (for example: hf_xxxxxxxxxxxxxxxxxxxx)"
            warn "This is the shared key sent via private team chat (LINE / Discord). Do NOT share your personal password or commit this token to GitHub."
            printf '\n'
            info "👉 Paste your token (hf_...) and press Enter to authenticate now."
            info "👉 Press Enter directly (leave blank) ONLY if you don't have the token yet and want to SKIP for now."
            read -r -s -p "Hugging Face Access Token: " hf_token
            printf '\n'
            if [[ -n "$hf_token" ]]; then
                if "${hf_token_command[@]}" "$hf_token"; then
                    success "Hugging Face authentication completed. The token is stored locally by the Hugging Face CLI."
                else
                    unset hf_token
                    error "Hugging Face authentication failed. You can retry later with '${hf_retry_command}'."
                    exit 1
                fi
                unset hf_token
            else
                info "Skipping Hugging Face login. Authenticate later with '${hf_retry_command}'."
            fi
        fi
    fi
fi

printf '\n'
printf '%s\n' '========================================'
printf '%s\n' '[INFO] Weights & Biases (W&B) Setup'
printf '%s\n' '========================================'
if [[ "$opt_skip_login" -eq 1 ]]; then
    warn "Skipping W&B login (--skip-login)."
else
    wandb_auth_key=''
    if [[ -n "${WANDB_API_KEY:-}" ]]; then
        info "Authenticating with W&B using WANDB_API_KEY from environment..."
        wandb_auth_key="$WANDB_API_KEY"
        unset WANDB_API_KEY
    elif [[ "$non_interactive" -eq 1 ]]; then
        warn "Non-interactive mode and WANDB_API_KEY is not set; skipping W&B login. Log in later using 'wandb login'."
    else
        printf '%s\n' '• Purpose          : Centralized team dashboard for training metrics & loss curves.'
        printf '%s\n' '• Key Required     : Shared W&B API Key (40-character key from team chat).'
        printf '%s\n' "• Key Format       : 40-character hex string or starting with 'wandb...'"
        printf '%s\n' '• Where to find it : Copy from private team chat (LINE / Discord).'
        printf '\n'
        printf '%s\n' '👉 Paste your W&B API Key and press Enter to log in.'
        printf '%s\n' '👉 Press Enter directly (leave blank) ONLY if you want to SKIP for now.'
        read -r -s -p "Enter W&B API Key: " wandb_auth_key
        printf '\n'
    fi

    if [[ -n "$wandb_auth_key" ]]; then
        wandb_command=()
        if command -v wandb >/dev/null 2>&1; then
            wandb_command=(wandb)
        elif [[ -x "$REPO_ROOT/.venv/bin/wandb" ]]; then
            wandb_command=("$REPO_ROOT/.venv/bin/wandb")
        elif [[ -x "$REPO_ROOT/.venv/Scripts/wandb.exe" ]]; then
            wandb_command=("$REPO_ROOT/.venv/Scripts/wandb.exe")
        elif [[ -x "$REPO_ROOT/.venv/Scripts/wandb" ]]; then
            wandb_command=("$REPO_ROOT/.venv/Scripts/wandb")
        fi

        if [[ ${#wandb_command[@]} -eq 0 ]]; then
            unset wandb_auth_key
            error "The 'wandb' command is not available in .venv. Install or activate the General Environment, then rerun this script."
            exit 1
        fi

        if "${wandb_command[@]}" login "$wandb_auth_key"; then
            unset wandb_auth_key
            success "W&B authentication completed successfully!"
        else
            unset wandb_auth_key
            error "W&B authentication failed. You can retry later with 'wandb login'."
            exit 1
        fi
    elif [[ "$non_interactive" -eq 0 ]]; then
        info "Skipped W&B login. You can log in later using 'wandb login'."
    fi
fi

printf '\n'
success "Project setup finished."
info "General Environment: ${gen_status}"
info "Simulator Environment: ${simulator_status}"
info "Hugging Face account: ${HF_USER}"
info "Remember to release your GlowsAI instance after GPU work."
