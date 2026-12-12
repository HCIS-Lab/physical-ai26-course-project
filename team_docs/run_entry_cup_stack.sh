#!/usr/bin/env bash
# End-to-end Entry-Level Cup Stacking pipeline for Group 6 on Linux (GlowsAI).
# Runs setup, state-machine collection, RDF/SHACL verification, LeRobot training,
# Isaac Sim rollout evaluation, and rollout-vs-dataset comparison.
# Target platform: Linux (GlowsAI); requires GNU find (-printf).

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

STAGE="all"
TASK="HCIS-CupStacking-SingleArm-v0"
DATASET_NAME="cup-stacking-entry"
POLICY="diffusion"
POLICY_NAME="cup-stacking-entry-diffusion"
EPISODES=40
STEPS=20000
EVAL_ROUNDS=50
SEED=42
BATCH=8
RUN_NAME="entry-cup-stack-$(date -u +%Y%m%d-%H%M%S)"
SMOKE=0
DRY_RUN=0
PUSH=0
RESUME=0
WANDB_ENABLE="true"
SKIP_SETUP=0
CONTINUE_ON_VERIFY_FAIL=0
STEPS_EVAL=0

START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
ROLLOUT_LOG="${ROLLOUT_LOG:-}"
COMPARE_VERDICT=""
PIPELINE_FAILED=0
VERIFY_FAILED=0

usage() {
    cat <<'EOF'
Usage: bash team_docs/run_entry_cup_stack.sh [OPTIONS]

Run the Entry-Level Cup Stacking pipeline (HCIS-CupStacking-SingleArm-v0).
Target platform: Linux (GlowsAI); requires GNU find (-printf).

Options:
  --stage STAGE             Stage to run: preflight, setup, collect, verify,
                            train, rollout, compare, or all (default: all)
  --dataset-name NAME       Dataset name under datasets/<hf_user>/
                            (default: cup-stacking-entry; --smoke appends -smoke)
  --resume                  Pass --resume to generate.py to add episodes to an
                            existing dataset (--episodes then counts the total
                            episodes the dataset should hold, existing included)
  --episodes N              Collection attempts passed to --num_demos (default: 40)
  --eval-rounds N           Rollout evaluation episodes, must be > 0 (default: 50)
  --steps N                 Training optimization steps (default: 20000)
  --steps-eval              Save intermediate checkpoints every max(1, steps/4) steps
                            for step-level evaluation
  --policy TYPE             LeRobot policy type (default: diffusion)
  --run-name NAME           Run identifier and training output folder name
                            (default: entry-cup-stack-<YYYYmmdd-HHMMSS>)
  --seed N                  Random seed for collection and rollout (default: 42)
  --batch N                 Training batch size (default: 8)
  --smoke                   Quick wiring check (episodes=4, steps=200, eval-rounds=3;
                            appends -smoke to dataset and policy names, forces
                            --continue-on-verify-fail, refuses --push; results are
                            not reportable)
  --dry-run                 Print every expanded command and exit 0 without executing
  --push                    Upload dataset to Hugging Face Hub after verify and allow
                            LeRobot policy push_to_hub (default: off)
  --no-wandb                Disable Weights & Biases logging (--wandb.enable=false)
  --skip-setup              Skip the setup stage when running --stage all
  --continue-on-verify-fail Proceed to training even if store.py verify fails
  -h, --help                Show this help message and exit
EOF
}

log_info()  { printf '[INFO] %s\n' "$*"; }
log_warn()  { printf '[WARN] %s\n' "$*" >&2; }
log_error() { printf '[ERROR] %s\n' "$*" >&2; }

require_arg() {
    local flag="$1"
    local remaining="$2"
    if [[ "$remaining" -lt 2 ]]; then
        log_error "Option ${flag} requires a value."
        usage >&2
        exit 2
    fi
}

require_positive_int() {
    local flag="$1"
    local value="$2"
    if [[ ! "$value" =~ ^[1-9][0-9]*$ ]]; then
        log_error "Option ${flag} must be a positive integer (got '${value}')."
        usage >&2
        exit 2
    fi
}

require_non_negative_int() {
    local flag="$1"
    local value="$2"
    if [[ ! "$value" =~ ^[0-9]+$ ]]; then
        log_error "Option ${flag} must be a non-negative integer (got '${value}')."
        usage >&2
        exit 2
    fi
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --stage)
                require_arg "$1" "$#"
                STAGE="$2"
                shift 2
                ;;
            --dataset-name)
                require_arg "$1" "$#"
                DATASET_NAME="$2"
                shift 2
                ;;
            --resume)
                RESUME=1
                shift
                ;;
            --episodes)
                require_arg "$1" "$#"
                require_positive_int "$1" "$2"
                EPISODES="$2"
                shift 2
                ;;
            --eval-rounds)
                require_arg "$1" "$#"
                require_positive_int "$1" "$2"
                EVAL_ROUNDS="$2"
                shift 2
                ;;
            --steps)
                require_arg "$1" "$#"
                require_positive_int "$1" "$2"
                STEPS="$2"
                shift 2
                ;;
            --steps-eval)
                STEPS_EVAL=1
                shift
                ;;
            --policy)
                require_arg "$1" "$#"
                POLICY="$2"
                shift 2
                ;;
            --run-name)
                require_arg "$1" "$#"
                RUN_NAME="$2"
                shift 2
                ;;
            --seed)
                require_arg "$1" "$#"
                require_non_negative_int "$1" "$2"
                SEED="$2"
                shift 2
                ;;
            --batch)
                require_arg "$1" "$#"
                require_positive_int "$1" "$2"
                BATCH="$2"
                shift 2
                ;;
            --smoke)
                SMOKE=1
                EPISODES=4
                STEPS=200
                EVAL_ROUNDS=3
                shift
                ;;
            --dry-run)
                DRY_RUN=1
                shift
                ;;
            --push)
                PUSH=1
                shift
                ;;
            --no-wandb)
                WANDB_ENABLE="false"
                shift
                ;;
            --skip-setup)
                SKIP_SETUP=1
                shift
                ;;
            --continue-on-verify-fail)
                CONTINUE_ON_VERIFY_FAIL=1
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                usage >&2
                exit 2
                ;;
        esac
    done

    case "$STAGE" in
        preflight|setup|collect|verify|train|rollout|compare|all)
            ;;
        *)
            log_error "Unknown stage: ${STAGE}"
            usage >&2
            exit 2
            ;;
    esac

    POLICY_NAME="cup-stacking-entry-${POLICY}"

    if [[ "$SMOKE" -eq 1 ]]; then
        if [[ "$PUSH" -eq 1 ]]; then
            log_error "Option --push cannot be used with --smoke (smoke artifacts must not be uploaded to the Hub)."
            exit 2
        fi
        DATASET_NAME="${DATASET_NAME}-smoke"
        POLICY_NAME="${POLICY_NAME}-smoke"
        CONTINUE_ON_VERIFY_FAIL=1
    fi
}

load_dotenv() {
    # Load local tokens and HF_USER if present without ever echoing values.
    if [[ -f "${REPO_ROOT}/.env" ]]; then
        set -a
        # shellcheck disable=SC1091
        . ./.env
        set +a
        log_info "Loaded environment variables from repository-root .env (values not printed)."
    fi
}

format_cmd() {
    local out=""
    local arg=""
    local escaped=""
    for arg in "$@"; do
        if [[ -n "$out" ]]; then
            out+=" "
        fi
        if [[ "$arg" =~ ^[A-Za-z0-9_./:=+-]+$ ]]; then
            out+="$arg"
        else
            escaped="${arg//\'/\'\\\'\'}"
            out+="'${escaped}'"
        fi
    done
    printf '%s' "$out"
}

init_run_dir() {
    RUN_DIR="outputs/entry_cup_stack/${RUN_NAME}"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        mkdir -p "$RUN_DIR"
        if [[ ! -f "${RUN_DIR}/stages.tsv" ]]; then
            printf 'stage\tcommand\texit_code\n' > "${RUN_DIR}/stages.tsv"
        fi
    fi
}

init_stage_log() {
    local stage="$1"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        : > "${RUN_DIR}/${stage}.log"
    fi
}

record_stage() {
    local stage="$1"
    local cmd_str="$2"
    local rc="$3"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        printf '%s\t%s\t%s\n' "$stage" "$cmd_str" "$rc" >> "${RUN_DIR}/stages.tsv"
    fi
}

run() {
    local stage="$1"
    shift
    local cmd_str
    cmd_str="$(format_cmd "$@")"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf '[DRY-RUN][%s] %s\n' "$stage" "$cmd_str"
        return 0
    fi

    local log_file="${RUN_DIR}/${stage}.log"
    printf '[RUN][%s] %s\n' "$stage" "$cmd_str" | tee -a "$log_file"
    local rc=0
    set +e
    "$@" 2>&1 | tee -a "$log_file"
    rc="${PIPESTATUS[0]}"
    set -e
    record_stage "$stage" "$cmd_str" "$rc"
    return "$rc"
}

run_sim() {
    local stage="$1"
    shift
    local inner_cmd
    inner_cmd="$(format_cmd "$@")"
    local display_cmd="(source scripts/sim_env.sh && ${inner_cmd})"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf '[DRY-RUN][%s] %s\n' "$stage" "$display_cmd"
        return 0
    fi

    local log_file="${RUN_DIR}/${stage}.log"
    printf '[RUN][%s] %s\n' "$stage" "$display_cmd" | tee -a "$log_file"
    local rc=0
    set +e
    (
        set -e
        # Subshell isolates .venv-sim PATH and Isaac env vars from general-env stages.
        # shellcheck disable=SC1091
        source scripts/sim_env.sh || exit 1
        "$@"
    ) 2>&1 | tee -a "$log_file"
    rc="${PIPESTATUS[0]}"
    set -e
    record_stage "$stage" "$display_cmd" "$rc"
    return "$rc"
}

summarize_verify_log() {
    # `verify --json` is unusable on a lighting spec (see team_docs/AGENTS.md, known gaps):
    # read the plain-text report instead. One line per spec: requirement coverage and the verdict.
    local logfile="$1"
    if [[ ! -f "$logfile" ]]; then
        printf 'not available (verify.log not found)\n'
        return 0
    fi
    awk '
        function flush_spec() {
            if (spec == "") return
            entry = (out == "" ? "no coverage line found" : out)
            line_out = spec ": " entry
            cur = (cur == "" ? line_out : cur "\n" line_out)
            spec = ""
            out = ""
        }
        function commit_run() {
            flush_spec()
            if (cur != "") {
                last = cur
                cur = ""
            }
        }
        /^\[RUN\]\[verify\].*store\.py verify/ {
            last = ""
            cur = ""
            spec = ""
            out = ""
            next
        }
        /^\[RUN\]\[verify\]/ {
            commit_run()
            next
        }
        /^\[RUN\]|^\[INFO\]|^\[WARN\]|^\[ERROR\]|^Store[[:space:]]*:/ { next }
        /^Spec[[:space:]]*:/ {
            flush_spec()
            line = $0
            sub(/^Spec[[:space:]]*:[[:space:]]*/, "", line)
            split(line, parts, /[[:space:]]+/)
            spec = parts[1]
            next
        }
        spec != "" && /^\[/ && /covered/ {
            line = $0
            sub(/^\[/, "", line)
            sub(/\][[:space:]]*/, ": ", line)
            out = (out == "" ? line : out "; " line)
            next
        }
        spec != "" && /^RESULT:/ {
            line = $0
            sub(/^RESULT:[[:space:]]*/, "", line)
            out = (out == "" ? line : out "; " line)
            next
        }
        END {
            commit_run()
            if (last == "") {
                print "verify log present, no spec report found"
            } else {
                print last
            }
        }
    ' "$logfile"
}

print_resolved_settings() {
    cat <<EOF
============================================================
Entry-Level Cup Stacking Pipeline — Resolved Settings
============================================================
  Run name     : ${RUN_NAME}
  Stage        : ${STAGE}
  Task         : ${TASK}
  Dataset      : ${HF_USER}/${DATASET_NAME} (datasets/${HF_USER}/${DATASET_NAME})
  Resume       : ${RESUME}
  Policy       : ${POLICY} (${HF_USER}/${POLICY_NAME})
  Episodes     : ${EPISODES}
  Steps        : ${STEPS}
  Batch size   : ${BATCH}
  Eval rounds  : ${EVAL_ROUNDS}
  Seed         : ${SEED}
  HF user      : ${HF_USER}
  W&B enabled  : ${WANDB_ENABLE}
  Push to Hub  : ${PUSH}
  Run dir      : ${RUN_DIR}
============================================================
EOF
}

stage_preflight() {
    local check_venvs="${1:-1}"
    local failed=0

    print_resolved_settings

    # Dry-run must succeed on CPU-only hosts, so GPU and env gaps warn instead of failing.
    if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L 2>/dev/null | grep -q 'GPU '; then
        log_info "NVIDIA GPU detected via nvidia-smi."
    elif [[ "$DRY_RUN" -eq 1 ]]; then
        log_warn "nvidia-smi is unavailable or lists no NVIDIA GPU (warning only under --dry-run)."
    else
        log_error "nvidia-smi is unavailable or lists no NVIDIA GPU."
        failed=1
    fi

    if [[ -n "${CONDA_DEFAULT_ENV:-}" ]]; then
        if [[ "$DRY_RUN" -eq 1 ]]; then
            log_warn "Conda environment '${CONDA_DEFAULT_ENV}' is active; a real run would stop here."
        else
            log_error "Conda environment '${CONDA_DEFAULT_ENV}' is active. Run 'conda deactivate' in this shell before running the pipeline: the simulator and the training environment both expect no active conda env, and setup_team_env.sh deactivates it only for its own process."
            failed=1
        fi
    fi

    # make is what installs the two environments; uv is what the later stages run through. They are
    # required only where they are actually used, so a fresh host can run --stage all end to end.
    local -a tools=(git ffmpeg)
    if [[ "$SKIP_SETUP" -eq 1 ]]; then
        tools+=(uv)
    elif [[ "$STAGE" == "all" || "$STAGE" == "setup" ]]; then
        tools+=(make)
    else
        tools+=(uv)
    fi

    local tool
    for tool in "${tools[@]}"; do
        if command -v "$tool" >/dev/null 2>&1; then
            log_info "Found required tool: ${tool}"
        elif [[ "$DRY_RUN" -eq 1 ]]; then
            log_warn "Required tool '${tool}' is missing from PATH (warning only under --dry-run)."
        else
            log_error "Required tool '${tool}' is missing from PATH."
            failed=1
        fi
    done

    if [[ "$check_venvs" -eq 1 || "$DRY_RUN" -eq 1 ]]; then
        if [[ -x ".venv/bin/python" ]]; then
            log_info "Found general environment interpreter: .venv/bin/python"
        elif [[ "$DRY_RUN" -eq 1 ]]; then
            log_warn "Missing .venv/bin/python (fix with: make install-gen)."
        else
            log_error "Missing .venv/bin/python. Install it with: make install-gen"
            failed=1
        fi

        if [[ -x ".venv-sim/bin/python" ]]; then
            log_info "Found simulator environment interpreter: .venv-sim/bin/python"
        elif [[ "$DRY_RUN" -eq 1 ]]; then
            log_warn "Missing .venv-sim/bin/python (fix with: make install-sim)."
        else
            log_error "Missing .venv-sim/bin/python. Install it with: make install-sim"
            failed=1
        fi
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
        return 0
    fi

    return "$failed"
}

stage_setup() {
    if [[ "$SKIP_SETUP" -eq 1 ]]; then
        log_info "Skipping setup stage (--skip-setup)."
        return 0
    fi

    init_stage_log "setup"

    if ! run setup bash team_docs/setup_team_env.sh --yes --skip-login; then
        return 1
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf '[DRY-RUN][setup] verify interpreters: .venv/bin/python and .venv-sim/bin/python\n'
        return 0
    fi

    local missing=0
    if [[ ! -x ".venv/bin/python" ]]; then
        log_error "General environment interpreter missing after setup. Run: make install-gen"
        missing=1
    fi
    if [[ ! -x ".venv-sim/bin/python" ]]; then
        log_error "Simulator environment interpreter missing after setup. Run: make install-sim"
        missing=1
    fi
    if [[ "$missing" -ne 0 ]]; then
        record_stage "setup" "assert interpreters (.venv and .venv-sim)" 1
        return 1
    fi
    return 0
}

stage_collect() {
    init_stage_log "collect"

    local dataset_dir="datasets/${HF_USER}/${DATASET_NAME}"
    if [[ "$RESUME" -eq 0 && -d "$dataset_dir" ]] && [[ -n "$(find "$dataset_dir" -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null)" ]]; then
        log_error "Dataset directory ${dataset_dir} already exists and is non-empty."
        log_error "Pass --resume to add episodes (--episodes then counts the total the dataset should hold, existing episodes included) or --dataset-name <new-name> for a fresh dataset."
        if [[ "$DRY_RUN" -eq 0 ]]; then
            record_stage "collect" "guard ${dataset_dir} absent" 1
            return 1
        fi
        log_warn "Dry run: continuing to print the collect command despite the existing dataset."
    fi

    local -a gen_cmd=(
        python scripts/datagen/generate.py
        --task "$TASK" --num_demos "$EPISODES" --num_envs 1 --seed "$SEED"
        --device cuda --headless --enable_cameras
        --record --use_lerobot_recorder
        --lerobot_dataset_repo_id "${HF_USER}/${DATASET_NAME}"
    )
    if [[ "$RESUME" -eq 1 ]]; then
        gen_cmd+=(--resume)
    fi

    if ! run_sim collect "${gen_cmd[@]}"; then
        return 1
    fi

    local info_json="datasets/${HF_USER}/${DATASET_NAME}/meta/info.json"
    local info_py='import json, sys; d = json.load(open(sys.argv[1])); eps = d.get("total_episodes"); print("total_episodes=%s total_frames=%s fps=%s" % (eps, d.get("total_frames"), d.get("fps"))); sys.exit(0 if isinstance(eps, int) and not isinstance(eps, bool) and eps > 0 else 2)'
    if [[ "$DRY_RUN" -eq 1 ]]; then
        run collect .venv/bin/python -c "$info_py" "$info_json"
        return 0
    fi

    if [[ ! -f "$info_json" ]]; then
        log_error "Dataset metadata not found at ${info_json}; check collect.log for [Data Usage] lines."
        record_stage "collect" "check ${info_json}" 1
        return 1
    fi

    local rc=0
    run collect .venv/bin/python -c "$info_py" "$info_json" || rc=$?
    if [[ "$rc" -eq 2 ]]; then
        log_error "State machine produced no successful episode (total_episodes is missing or 0 in ${info_json})."
        log_error "Look at the [Data Usage] lines in ${RUN_DIR}/collect.log and raise --episodes (only successful attempts are recorded)."
        return 1
    elif [[ "$rc" -ne 0 ]]; then
        log_error "Failed to parse ${info_json} with .venv/bin/python (exit ${rc})."
        return "$rc"
    fi
}

stage_verify() {
    init_stage_log "ingest"
    init_stage_log "verify"

    local hf_bin="hf"
    if [[ -x ".venv/bin/hf" ]]; then
        hf_bin=".venv/bin/hf"
    fi

    if [[ "$PUSH" -eq 1 ]]; then
        if ! run verify "$hf_bin" auth whoami; then
            log_error "Hugging Face CLI is not authenticated (--push requires an authenticated hf): set HF_TOKEN in the environment or a repo-root .env."
            return 1
        fi
    fi

    if ! run ingest uv run python scripts/store.py ingest \
        --dataset "datasets/${HF_USER}/${DATASET_NAME}" \
        --task "$TASK"; then
        return 1
    fi

    local verify_rc=0
    if ! run verify uv run python scripts/store.py verify \
        --store "stores/${DATASET_NAME}" \
        --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl \
        --format text; then
        verify_rc=1
        VERIFY_FAILED=1
        PIPELINE_FAILED=1
        log_error "Dataset verification failed against the cup stacking specs."
        log_error "Inspect short cells with: uv run python scripts/store.py explore --store stores/${DATASET_NAME}"
        log_error "Then re-run with --stage collect --resume --episodes <higher-total> to add episodes and re-run --stage verify."
        if [[ "$CONTINUE_ON_VERIFY_FAIL" -eq 0 ]]; then
            return "$verify_rc"
        fi
        log_warn "Continuing past verify failure because --continue-on-verify-fail was set."
    fi

    if [[ "$PUSH" -eq 1 ]]; then
        if [[ "$VERIFY_FAILED" -eq 1 ]]; then
            log_warn "Skipping dataset upload to Hugging Face Hub because verification failed."
        elif ! run verify "$hf_bin" upload "${HF_USER}/${DATASET_NAME}" \
            "datasets/${HF_USER}/${DATASET_NAME}" --repo-type dataset; then
            return 1
        fi
    fi

    return 0
}

stage_train() {
    init_stage_log "train"

    local out_dir="outputs/train/${RUN_NAME}"
    # lerobot-train aborts when output_dir already exists; fail early with actionable advice.
    if [[ -e "$out_dir" ]]; then
        log_error "${out_dir} already exists; pass --run-name <new-name> to start a new training run."
        if [[ "$DRY_RUN" -eq 0 ]]; then
            record_stage "train" "guard ${out_dir} absent" 1
            return 1
        fi
    fi

    local lerobot_bin=""
    if [[ -x ".venv/bin/lerobot-train" ]]; then
        lerobot_bin=".venv/bin/lerobot-train"
    elif command -v lerobot-train >/dev/null 2>&1; then
        lerobot_bin="$(command -v lerobot-train)"
    elif [[ "$DRY_RUN" -eq 1 ]]; then
        lerobot_bin=".venv/bin/lerobot-train"
    else
        log_error "lerobot-train not found in .venv/bin or PATH. Run: make install-gen"
        record_stage "train" "locate lerobot-train" 1
        return 1
    fi

    local push_flag="false"
    if [[ "$PUSH" -eq 1 ]]; then
        if [[ "$VERIFY_FAILED" -eq 1 ]]; then
            log_warn "Disabling --policy.push_to_hub because dataset verification failed."
        else
            push_flag="true"
        fi
    fi

    if [[ "$STEPS_EVAL" -eq 1 ]]; then
        local save_freq=$(( STEPS / 4 ))
        if [[ "$save_freq" -lt 1 ]]; then
            save_freq=1
        fi
        run train "$lerobot_bin" \
            --dataset.repo_id="${HF_USER}/${DATASET_NAME}" \
            --dataset.root="datasets/${HF_USER}/${DATASET_NAME}" \
            --policy.type="${POLICY}" --policy.device=cuda \
            --output_dir="${out_dir}" --job_name="${RUN_NAME}" \
            --policy.repo_id="${HF_USER}/${POLICY_NAME}" \
            --policy.push_to_hub="${push_flag}" \
            --batch_size="${BATCH}" --steps="${STEPS}" --save_freq="${save_freq}" \
            --wandb.enable="${WANDB_ENABLE}"
    else
        run train "$lerobot_bin" \
            --dataset.repo_id="${HF_USER}/${DATASET_NAME}" \
            --dataset.root="datasets/${HF_USER}/${DATASET_NAME}" \
            --policy.type="${POLICY}" --policy.device=cuda \
            --output_dir="${out_dir}" --job_name="${RUN_NAME}" \
            --policy.repo_id="${HF_USER}/${POLICY_NAME}" \
            --policy.push_to_hub="${push_flag}" \
            --batch_size="${BATCH}" --steps="${STEPS}" \
            --wandb.enable="${WANDB_ENABLE}"
    fi
}

stage_rollout() {
    init_stage_log "rollout"

    local checkpoint_path="outputs/train/${RUN_NAME}/checkpoints/last/pretrained_model"
    local marker_file="${RUN_DIR}/.rollout_start_marker"

    if [[ "$DRY_RUN" -eq 0 && ! -d "$checkpoint_path" ]]; then
        log_error "Checkpoint directory not found: ${checkpoint_path}"
        log_error "A standalone --stage rollout needs the --run-name of an existing training run."
        record_stage "rollout" "guard ${checkpoint_path} exists" 1
        return 1
    fi

    if [[ "$DRY_RUN" -eq 0 ]]; then
        touch "$marker_file"
    fi

    if ! run_sim rollout python scripts/rollout.py \
        --task=eval/cup_stacking_eval.py --policy_type="lerobot-${POLICY}" \
        --policy_checkpoint_path="${checkpoint_path}" \
        --device=cuda --enable_cameras --headless \
        --eval_rounds="${EVAL_ROUNDS}" --seed="${SEED}"; then
        rm -f -- "$marker_file"
        return 1
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
        export ROLLOUT_LOG="outputs/rollout/<timestamp>.jsonl"
        printf '[DRY-RUN][rollout] export ROLLOUT_LOG=%s (newest outputs/rollout/*.jsonl after start marker)\n' "$ROLLOUT_LOG"
        return 0
    fi

    local newest_log=""
    if [[ -d "outputs/rollout" ]]; then
        newest_log="$(
            find outputs/rollout -maxdepth 1 -type f -name '*.jsonl' -newer "$marker_file" \
                -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -n 1 | cut -d' ' -f2-
        )"
    fi
    rm -f -- "$marker_file"

    if [[ -z "$newest_log" ]]; then
        log_error "Rollout completed, but no new outputs/rollout/*.jsonl log appeared after start."
        record_stage "rollout" "locate rollout log" 1
        return 1
    fi

    export ROLLOUT_LOG="$newest_log"
    log_info "Detected rollout log: ${ROLLOUT_LOG}"
    return 0
}

summarize_compare_log() {
    local logfile="$1"
    if [[ ! -f "$logfile" ]]; then
        printf 'not available (compare.log not found)\n'
        return 0
    fi
    awk '
        /^\[RUN\]\[compare\]/ {
            out = ""
            pending = 0
            next
        }
        /^In distribution/ {
            if (pending) {
                entry = label ": in-distribution " in_dist ", success ?"
                out = (out == "" ? entry : out "; " entry)
                pending = 0
            }
            line = $0
            sub(/\r$/, "", line)
            label = "unknown"
            if (match(line, /\([^)]*\)/)) {
                inner = substr(line, RSTART + 1, RLENGTH - 2)
                if (line ~ /^In distribution on every axis \(/) {
                    label = "combined (" inner ")"
                } else {
                    sub(/^covered on every axis:[[:space:]]*/, "", inner)
                    label = inner
                }
            }
            in_dist = "?"
            if (match(line, /\):[[:space:]]*[0-9]+\/[0-9]+/)) {
                in_dist = substr(line, RSTART, RLENGTH)
                sub(/^\):[[:space:]]*/, "", in_dist)
            }
            pending = 1
            next
        }
        pending && /^[[:space:]]*success[[:space:]]+[0-9]+\/[0-9]+/ {
            line = $0
            sub(/\r$/, "", line)
            succ = "?"
            if (match(line, /[0-9]+\/[0-9]+/)) {
                succ = substr(line, RSTART, RLENGTH)
            }
            entry = label ": in-distribution " in_dist ", success " succ
            out = (out == "" ? entry : out "; " entry)
            pending = 0
            next
        }
        pending {
            entry = label ": in-distribution " in_dist ", success ?"
            out = (out == "" ? entry : out "; " entry)
            pending = 0
        }
        END {
            if (pending) {
                entry = label ": in-distribution " in_dist ", success ?"
                out = (out == "" ? entry : out "; " entry)
            }
            if (out == "") {
                print "compare log present, no in-distribution block found"
            } else {
                print out
            }
        }
    ' "$logfile"
}

stage_compare() {
    init_stage_log "compare"

    local rollout_log="${ROLLOUT_LOG}"

    if [[ -z "$rollout_log" ]]; then
        if [[ "$DRY_RUN" -eq 1 ]]; then
            rollout_log="outputs/rollout/<timestamp>.jsonl"
        elif [[ -d "outputs/rollout" ]]; then
            rollout_log="$(
                find outputs/rollout -maxdepth 1 -type f -name '*.jsonl' \
                    -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -n 1 | cut -d' ' -f2-
            )"
        fi
    fi

    if [[ -z "$rollout_log" ]]; then
        log_error "No rollout log found. Run --stage rollout first or export ROLLOUT_LOG=<path>."
        record_stage "compare" "locate rollout log" 1
        return 1
    fi

    export ROLLOUT_LOG="$rollout_log"
    # Omit --json: upstream store.py compare crashes on Decimal fields from lighting TTL specs.
    if ! run compare uv run python scripts/store.py compare \
        --store "stores/${DATASET_NAME}" \
        --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl \
        --rollout-log "${ROLLOUT_LOG}" --format text; then
        return 1
    fi

    if [[ "$DRY_RUN" -eq 0 ]]; then
        COMPARE_VERDICT="$(summarize_compare_log "${RUN_DIR}/compare.log")"
        log_info "Compare summary: ${COMPARE_VERDICT}"
    fi
}

write_summary() {
    local summary_file="${RUN_DIR}/summary.md"
    local end_utc
    end_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf '[DRY-RUN][summary] write %s\n' "$summary_file"
        return 0
    fi

    local git_branch="unknown"
    local git_commit="unknown"
    git_branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || printf 'unknown')"
    git_commit="$(git rev-parse --short HEAD 2>/dev/null || printf 'unknown')"

    local py_bin=""
    if [[ -x ".venv/bin/python" ]]; then
        py_bin=".venv/bin/python"
    elif command -v python3 >/dev/null 2>&1; then
        py_bin="$(command -v python3)"
    fi

    local dataset_path="datasets/${HF_USER}/${DATASET_NAME}"
    local info_json="${dataset_path}/meta/info.json"
    local verify_log="${RUN_DIR}/verify.log"
    local compare_log="${RUN_DIR}/compare.log"
    local compare_log_display="not available"

    local dataset_stats="not available (info.json not found)"
    local verify_verdict="not available (verify.log not found)"
    local compare_verdict="${COMPARE_VERDICT}"

    if [[ -f "$compare_log" ]]; then
        compare_log_display="$compare_log"
        if [[ -z "$compare_verdict" ]]; then
            compare_verdict="$(summarize_compare_log "$compare_log")"
        fi
    elif [[ -z "$compare_verdict" ]]; then
        compare_verdict="not available (compare.log not found)"
    fi

    if [[ -f "$info_json" ]]; then
        if [[ -n "$py_bin" ]]; then
            if ! dataset_stats="$("$py_bin" - "$info_json" 2>/dev/null <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    d = json.load(fh)
if not isinstance(d, dict):
    raise ValueError("not a JSON object")
parts = []
for k in ("total_episodes", "total_frames", "fps"):
    if k in d:
        parts.append(f"{k}={d[k]}")
print(", ".join(parts) if parts else "present (no episode fields)")
PY
)"; then
                dataset_stats="not available (info.json unreadable)"
            fi
        else
            dataset_stats="not available (info.json unreadable)"
        fi
    fi
    if [[ -f "$verify_log" ]]; then
        verify_verdict="$(summarize_verify_log "$verify_log")"
        verify_verdict="${verify_verdict//$'\n'/; }"
    fi

    local bt='`'
    {
        cat <<EOF
# Entry-Level Cup Stacking Run Summary

- **Run ID:** ${bt}${RUN_NAME}${bt}
- **UTC start:** ${bt}${START_UTC}${bt}
- **UTC end:** ${bt}${end_utc}${bt}
- **Git branch / commit:** ${bt}${git_branch}${bt} @ ${bt}${git_commit}${bt}
- **Smoke mode:** ${bt}${SMOKE}${bt}

## Resolved Settings

| Setting | Value |
|---|---|
| Stage | ${bt}${STAGE}${bt} |
| Task | ${bt}${TASK}${bt} |
| Dataset | ${bt}${HF_USER}/${DATASET_NAME}${bt} |
| Resume | ${bt}${RESUME}${bt} |
| Policy | ${bt}${POLICY}${bt} (${bt}${HF_USER}/${POLICY_NAME}${bt}) |
| Episodes (attempts) | ${bt}${EPISODES}${bt} |
| Training steps | ${bt}${STEPS}${bt} |
| Batch size | ${bt}${BATCH}${bt} |
| Eval rounds | ${bt}${EVAL_ROUNDS}${bt} |
| Seed | ${bt}${SEED}${bt} |
| W&B enabled | ${bt}${WANDB_ENABLE}${bt} |
| Push enabled | ${bt}${PUSH}${bt} |

## Stages

| Stage | Exit code | Log path |
|---|---|---|
EOF
        if [[ -f "${RUN_DIR}/stages.tsv" ]]; then
            local st _cmd ec
            while IFS=$'\t' read -r st _cmd ec; do
                if [[ "$st" == "stage" ]]; then
                    continue
                fi
                printf '| %s | %s | %s%s/%s.log%s |\n' "$st" "$ec" "$bt" "$RUN_DIR" "$st" "$bt"
            done < "${RUN_DIR}/stages.tsv"
        fi

        cat <<EOF

## Artifacts and Verdicts

- **Dataset path:** ${bt}${dataset_path}${bt} (${dataset_stats})
- **Verify verdict:** ${verify_verdict}
- **Rollout log:** ${bt}${ROLLOUT_LOG:-not available}${bt}
- **Compare log:** ${bt}${compare_log_display}${bt}
- **Compare verdict:** ${compare_verdict}

## Paste into the Report

- **Section 2 (Dataset):** ${bt}${info_json}${bt}, ${bt}${RUN_DIR}/collect.log${bt}, Hugging Face URL ${bt}https://huggingface.co/datasets/${HF_USER}/${DATASET_NAME}${bt}
- **Section 3 (Verification):** ${bt}my_specs/cup_stacking/object_pose.ttl${bt}, ${bt}my_specs/cup_stacking/image_augmentation.ttl${bt}, ${bt}${verify_log}${bt}, ${bt}stores/${DATASET_NAME}/figures/${bt}
- **Section 4 (Training & Rollout):** ${bt}outputs/train/${RUN_NAME}/checkpoints/last/pretrained_model/train_config.json${bt}, ${bt}${RUN_DIR}/train.log${bt}, ${bt}${RUN_DIR}/rollout.log${bt}, ${bt}${compare_log}${bt}, ${bt}stores/${DATASET_NAME}/figures/compare/${bt}
EOF
    } > "$summary_file"
}

run_all_stages() {
    # When setup will install venvs, preflight checks GPU and host tools first;
    # when setup is skipped, preflight verifies the venvs before collection starts.
    if [[ "$SKIP_SETUP" -eq 1 ]]; then
        if ! stage_preflight 1; then
            PIPELINE_FAILED=1
            return 1
        fi
    else
        if ! stage_preflight 0; then
            PIPELINE_FAILED=1
            return 1
        fi
        if ! stage_setup; then
            PIPELINE_FAILED=1
            return 1
        fi
    fi

    if ! stage_collect; then
        PIPELINE_FAILED=1
        return 1
    fi

    if ! stage_verify; then
        PIPELINE_FAILED=1
        return 1
    fi

    if ! stage_train; then
        PIPELINE_FAILED=1
        return 1
    fi

    if ! stage_rollout; then
        PIPELINE_FAILED=1
        return 1
    fi

    if ! stage_compare; then
        PIPELINE_FAILED=1
        return 1
    fi

    return 0
}

main() {
    parse_args "$@"
    load_dotenv
    export HF_USER="${HF_USER:-poeyjeong}"

    if [[ "$SMOKE" -eq 1 ]]; then
        printf '============================================================\n'
        printf '[SMOKE MODE] episodes=%s steps=%s eval_rounds=%s\n' "$EPISODES" "$STEPS" "$EVAL_ROUNDS"
        printf '[SMOKE MODE] Smoke-run numbers are for pipeline wiring only and are NOT reportable.\n'
        printf '============================================================\n'
        log_warn "Smoke mode forces --continue-on-verify-fail: verify is expected to fail on 4 episodes because each spec needs 8."
    fi

    init_run_dir

    case "$STAGE" in
        preflight)
            stage_preflight 1 || PIPELINE_FAILED=1
            ;;
        setup)
            stage_setup || PIPELINE_FAILED=1
            ;;
        collect)
            stage_collect || PIPELINE_FAILED=1
            ;;
        verify)
            stage_verify || PIPELINE_FAILED=1
            ;;
        train)
            stage_train || PIPELINE_FAILED=1
            ;;
        rollout)
            stage_rollout || PIPELINE_FAILED=1
            ;;
        compare)
            stage_compare || PIPELINE_FAILED=1
            ;;
        all)
            run_all_stages || PIPELINE_FAILED=1
            ;;
    esac

    write_summary

    printf '\n'
    log_info "Summary path : ${RUN_DIR}/summary.md"
    log_info "Rollout log  : ${ROLLOUT_LOG:-not produced in this stage}"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        exit 0
    fi
    if [[ "$SMOKE" -eq 1 && "$PIPELINE_FAILED" -eq 0 ]]; then
        # A smoke run is expected to miss the coverage specs (4 attempts cannot fill 8 cells); the
        # verify failure that follows is the point of the exercise, not a failure of the run.
        log_info "Smoke run completed; the verify failure above was expected (results are not reportable)."
        exit 0
    fi
    if [[ "$PIPELINE_FAILED" -ne 0 || "$VERIFY_FAILED" -ne 0 ]]; then
        exit 1
    fi
}

main "$@"
