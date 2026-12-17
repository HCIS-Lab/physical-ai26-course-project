"""
References: https://github.com/LightwheelAI/leisaac
Unified data generation script using state machines.

Selects the state machine for --task and runs --num_demos episodes. The task's
reset events randomize the object positions at the start of every episode.

With --num_envs N, the N envs run one episode each per round, in lockstep
(the state machine steps all envs together and the round ends when it is
done). Each env's episode is judged and recorded on its own: a round records
the envs that succeeded. --num_demos counts episodes over all envs and is
rounded up to whole rounds for v9. Parallel v10b masks unused final slots.

Usage:
    python scripts/datagen/generate.py \
        --task HCIS-CupStacking-SingleArm-v0 --num_demos 10 \
        --num_envs 1 --device cuda --enable_cameras \
        --record --use_lerobot_recorder --lerobot_dataset_repo_id <hf_user>/cup_stacking
"""

import multiprocessing

if multiprocessing.get_start_method() != "spawn":
    multiprocessing.set_start_method("spawn", force=True)

import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from isaaclab.app import AppLauncher

parser = argparse.ArgumentParser(description="State machine data generation for LeIsaac tasks.")
parser.add_argument("--teacher", choices=("v9", "v10a", "v10b"), default="v9",
                    help="Opt into adaptive execution for single-environment cup stacking.")
parser.add_argument("--num_envs", type=int, default=1, help="Number of environments to simulate.")
parser.add_argument("--task", type=str, required=True, help="Name of the task.")
parser.add_argument("--seed", type=int, default=None, help="Seed for the environment.")
parser.add_argument("--record", action="store_true", help="Whether to enable record function.")
parser.add_argument("--step_hz", type=int, default=60, help="Environment stepping rate in Hz.")
parser.add_argument(
    "--dataset_file", type=str, default="./datasets/dataset.hdf5", help="File path to export recorded demos."
)
parser.add_argument("--resume", action="store_true", help="Whether to resume recording in the existing dataset file.")
parser.add_argument(
    "--num_demos",
    type=int,
    default=0,
    help="Number of episodes to run (successful or not).",
)
parser.add_argument("--quality", action="store_true", help="Whether to enable quality render mode.")
parser.add_argument("--use_lerobot_recorder", action="store_true", help="Whether to use lerobot recorder.")
parser.add_argument("--lerobot_dataset_repo_id", type=str, default=None, help="Lerobot Dataset repository ID.")
parser.add_argument("--lerobot_dataset_fps", type=int, default=60, help="Lerobot Dataset frames per second (one frame per env.step at 60 Hz).")

parser.add_argument("--diagnostic-act", help="Local ACT checkpoint for diagnostic handoff only")
parser.add_argument("--suite", choices=("development", "heldout"))
parser.add_argument("--physics-only", action="store_true", help="Camera-free v10b diagnostics only")
parser.add_argument("--record-nominal", action="store_true",
                    help="Record v10b after camera warm-up with --perturbation none --retries 0")
parser.add_argument("--perturbation", choices=("none", "miss", "approach", "place", "displace", "slip", "early", "prelift"), default="miss")
parser.add_argument("--magnitude", type=float, default=0.06)
parser.add_argument("--direction", type=float, default=0.0, help="Azimuth in radians")
parser.add_argument("--delay", type=int, default=0)
parser.add_argument("--probability", type=float, default=1.0)
parser.add_argument("--retries", type=int, default=1)
AppLauncher.add_app_launcher_args(parser)
args_cli = parser.parse_args()

adaptive = args_cli.teacher != "v9"
corrective = args_cli.teacher == "v10b"
if args_cli.record_nominal and (
    not corrective or not args_cli.record or not args_cli.enable_cameras
    or args_cli.perturbation != "none" or args_cli.retries != 0
):
    parser.error("--record-nominal requires v10b, --record, --enable_cameras, --perturbation none and --retries 0")
if args_cli.diagnostic_act and (not corrective or args_cli.record or not args_cli.enable_cameras
                                or args_cli.physics_only or args_cli.retries < 1):
    parser.error("ACT diagnostics require non-recording v10b with cameras and an enabled retry")
if args_cli.suite:
    if not corrective or args_cli.record or args_cli.seed is not None or args_cli.num_demos:
        parser.error("Suites set their own seed/count and require v10b without recording")
    from simulator.datagen.state_machine.cup_stacking_v10.scenarios import SUITES
    args_cli.seed, suite_schedule = SUITES[args_cli.suite]
    args_cli.num_demos = len(suite_schedule)
if args_cli.physics_only and (not corrective or args_cli.record or not args_cli.headless):
    parser.error("--physics-only requires headless v10b without recording")
if corrective and (args_cli.step_hz != 60 or args_cli.lerobot_dataset_fps != 60):
    parser.error("v10b requires 60 Hz")
if adaptive:
    if args_cli.task != "HCIS-CupStacking-SingleArm-v0" or args_cli.num_envs < 1:
        parser.error("v10 requires HCIS-CupStacking-SingleArm-v0 and positive --num_envs")
    if args_cli.num_envs > 1 and (not corrective or args_cli.suite or args_cli.diagnostic_act
                                  or args_cli.perturbation == "displace"):
        parser.error("Parallel v10b requires a single scenario without displace or ACT")
    if args_cli.resume:
        parser.error("v10 needs a fresh run because saved episodes exclude failed attempts")
    if args_cli.record and not (args_cli.use_lerobot_recorder and args_cli.lerobot_dataset_repo_id):
        parser.error("v10 recording requires --use_lerobot_recorder and a new --lerobot_dataset_repo_id")
    if args_cli.record:
        from lerobot.utils.constants import HF_LEROBOT_HOME

        if (Path(HF_LEROBOT_HOME) / args_cli.lerobot_dataset_repo_id).exists():
            parser.error("Choose a new v10 dataset ID to preserve existing data")

app_launcher_args = vars(args_cli)
app_launcher = AppLauncher(app_launcher_args)
simulation_app = app_launcher.app

import gymnasium as gym
import simulator.tasks  # noqa: F401
import torch
from isaaclab.envs import DirectRLEnv, ManagerBasedRLEnv
from isaaclab.managers import DatasetExportMode, TerminationTermCfg
from isaaclab_tasks.utils import parse_env_cfg
from leisaac.enhance.managers import EnhanceDatasetExportMode, StreamingRecorderManager

from simulator.datagen.state_machine.cup_stacking import CupStackingStateMachine
from simulator.datagen.state_machine.cutlery_arrangement import CutleryArrangementStateMachine
from simulator.datagen.state_machine.toy_blocks_collection import ToyBlocksCollectionStateMachine

# Maps gym task id → (StateMachineClass, device_type)
TASK_REGISTRY = {
    "HCIS-CupStacking-SingleArm-v0": (CupStackingStateMachine, "keyboard"),
    "HCIS-ToyBlocksCollection-SingleArm-v0": (ToyBlocksCollectionStateMachine, "keyboard"),
    "HCIS-CutleryArrangement-SingleArm-v0": (CutleryArrangementStateMachine, "keyboard"),
}

class RateLimiter:
    """Convenience class for enforcing rates in loops."""

    def __init__(self, hz):
        self.hz = hz
        self.last_time = time.time()
        self.sleep_duration = 1.0 / hz
        self.render_period = min(0.0166, self.sleep_duration)

    def sleep(self, env):
        """Attempt to sleep at the specified rate in hz."""
        next_wakeup_time = self.last_time + self.sleep_duration
        while time.time() < next_wakeup_time:
            time.sleep(self.render_period)
            env.sim.render()

        self.last_time = self.last_time + self.sleep_duration

        # detect time jumping forwards (e.g. loop is too slow)
        if self.last_time < time.time():
            while self.last_time < time.time():
                self.last_time += self.sleep_duration


def auto_terminate(env: ManagerBasedRLEnv | DirectRLEnv, success: bool | torch.Tensor):
    """Set the success term the recorder reads at the next reset: one bool for every env, or a (num_envs,) mask."""
    if isinstance(success, torch.Tensor):
        mask = success.to(device=env.device, dtype=torch.bool).clone()
    else:
        mask = torch.full((env.num_envs,), bool(success), dtype=torch.bool, device=env.device)
    if hasattr(env, "termination_manager"):
        if "success" not in env.termination_manager.active_terms:
            return  # not recording: success term was removed in the env cfg
        env.termination_manager.set_term_cfg("success", TerminationTermCfg(func=lambda env: mask))
        env.termination_manager.compute()
    elif hasattr(env, "_get_dones"):
        env.cfg.return_success_status = bool(mask.all().item())


def _configure_env_cfg(env_cfg, args_cli, is_direct_env, output_dir, output_file_name):
    """Configure termination and recorder settings on env_cfg."""
    if is_direct_env:
        env_cfg.never_time_out = True
        env_cfg.auto_terminate = True
    else:
        if hasattr(env_cfg.terminations, "time_out"):
            env_cfg.terminations.time_out = None
        if hasattr(env_cfg.terminations, "success"):
            env_cfg.terminations.success = None

    if args_cli.record:
        if args_cli.use_lerobot_recorder:
            if args_cli.resume:
                env_cfg.recorders.dataset_export_mode = EnhanceDatasetExportMode.EXPORT_SUCCEEDED_ONLY_RESUME
            else:
                env_cfg.recorders.dataset_export_mode = DatasetExportMode.EXPORT_SUCCEEDED_ONLY
        else:
            if args_cli.resume:
                env_cfg.recorders.dataset_export_mode = EnhanceDatasetExportMode.EXPORT_ALL_RESUME
                assert os.path.exists(
                    args_cli.dataset_file
                ), "the dataset file does not exist, please don't use '--resume' if you want to record a new dataset"
            else:
                env_cfg.recorders.dataset_export_mode = DatasetExportMode.EXPORT_ALL
                assert not os.path.exists(
                    args_cli.dataset_file
                ), "the dataset file already exists, please use '--resume' to resume recording"
        env_cfg.recorders.dataset_export_dir_path = output_dir
        env_cfg.recorders.dataset_filename = output_file_name
        if is_direct_env:
            env_cfg.return_success_status = False
        else:
            if not hasattr(env_cfg.terminations, "success"):
                setattr(env_cfg.terminations, "success", None)
            env_cfg.terminations.success = TerminationTermCfg(
                func=lambda env: torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
            )
    else:
        env_cfg.recorders = None


def _replace_recorder_manager(env, env_cfg, args_cli):
    """Replace the default recorder manager with streaming or lerobot recorder."""
    del env.recorder_manager
    if args_cli.use_lerobot_recorder:
        from leisaac.enhance.datasets.lerobot_dataset_handler import LeRobotDatasetCfg
        from simulator.utils.lerobot_recorder import LeRobotRecorderManager

        dataset_cfg = LeRobotDatasetCfg(
            repo_id=args_cli.lerobot_dataset_repo_id,
            fps=args_cli.lerobot_dataset_fps,
        )
        env.recorder_manager = LeRobotRecorderManager(env_cfg.recorders, dataset_cfg, env)
    else:
        env.recorder_manager = StreamingRecorderManager(env_cfg.recorders, env)
        env.recorder_manager.flush_steps = 100
        env.recorder_manager.compression = "lzf"


# z below which a task object is considered to have fallen off the table.
# Objects sit at object_z ≈ 0.05; anything under the table surface trips this.
_FALL_THRESHOLD_Z: float = 0.0


def _any_object_fell(env, object_names, z_threshold: float) -> bool:
    """Return True if any named scene object has root_pos_w.z below z_threshold."""
    for name in object_names:
        try:
            obj = env.scene[name]
        except KeyError:
            continue
        if torch.any(obj.data.root_pos_w[:, 2] < z_threshold).item():
            return True
    return False


def _on_episode_done(
    env,
    sm,
    args_cli,
    episodes,
    next_episode_idx,
    resume_recorded_demo_count,
    current_recorded_demo_count,
    start_record_state,
):
    """Handle end-of-episode logic.

    Returns (next_episode_idx, current_recorded_demo_count, start_record_state, should_break,
    success per env as a list of bools).
    """
    total_episodes = len(episodes)

    try:
        success_mask = sm.success_mask(env).bool()
    except Exception as e:
        print("Success check failed:", e)
        success_mask = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    successes = success_mask.tolist()
    success = any(successes)
    exportable = not corrective or sm.run.record_from is not None

    if env.num_envs == 1:
        print("Episode success!" if success else "Episode failed!")
    else:
        print(f"Round done: {sum(successes)}/{env.num_envs} envs succeeded "
              f"(envs {[i for i, ok in enumerate(successes) if ok]}).")

    if start_record_state:
        if args_cli.record:
            print("Stop Recording!!!")
        start_record_state = False

    if args_cli.record and success and exportable:
        auto_terminate(env, success_mask)
        current_recorded_demo_count += sum(successes)
    else:
        auto_terminate(env, False)

    if (
        args_cli.record
        and env.recorder_manager.exported_successful_episode_count + resume_recorded_demo_count
        > current_recorded_demo_count
    ):
        current_recorded_demo_count = (
            env.recorder_manager.exported_successful_episode_count + resume_recorded_demo_count
        )
        print(f"Recorded {current_recorded_demo_count} successful demonstrations.")

    # RecorderManager exports the episode from its pre-reset hook.  In
    # particular, LeRobotRecorderManager.finalize() only finalizes the dataset
    # writer; it does not export an episode that never reached reset.  Always
    # reset here, including after the final attempt, so the final successful
    # episode is flushed to parquet/video before leaving the loop.
    env.reset()
    sm.reset()
    auto_terminate(env, False)

    # This round ran episodes next_episode_idx .. next_episode_idx + num_envs - 1.
    if next_episode_idx + env.num_envs - 1 >= total_episodes:
        print(f"Completed all {total_episodes} episodes. Exiting the app.")
        return next_episode_idx, current_recorded_demo_count, start_record_state, True, successes

    next_episode_idx += env.num_envs

    return next_episode_idx, current_recorded_demo_count, start_record_state, False, successes


def main():
    """Run a state machine in a LeIsaac manipulation environment."""
    task_name = args_cli.task
    if task_name not in TASK_REGISTRY:
        raise ValueError(
            f"Task '{task_name}' is not registered in TASK_REGISTRY.\nAvailable tasks: {list(TASK_REGISTRY.keys())}"
        )
    SMClass, device = TASK_REGISTRY[task_name]

    if adaptive:
        from simulator.datagen.state_machine.cup_stacking_v10 import (
            state_machine as v10a,
        )

        run_dir = Path("outputs/datagen") / f"{args_cli.teacher}-{time.time_ns()}"
        run_dir.mkdir(parents=True)
        # The initial Isaac recorder opens an HDF5 file before LeRobot replaces it.
        args_cli.dataset_file = str(run_dir / "scratch.hdf5")
        print(f"{args_cli.teacher} run: {run_dir}")
    output_dir = os.path.dirname(args_cli.dataset_file)
    output_file_name = os.path.splitext(os.path.basename(args_cli.dataset_file))[0]
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    env_cfg = parse_env_cfg(task_name, device=args_cli.device, num_envs=args_cli.num_envs)
    # Same action space, gravity and gripper settings as scripts/rollout.py.
    env_cfg.use_teleop_device(device)
    env_cfg.seed = args_cli.seed if args_cli.seed is not None else int(time.time())

    if args_cli.num_demos <= 0:
        raise ValueError("--num_demos must be greater than 0.")
    episodes = list(range(args_cli.num_demos))

    is_direct_env = "Direct" in task_name
    _configure_env_cfg(env_cfg, args_cli, is_direct_env, output_dir, output_file_name)

    if args_cli.physics_only:
        env_cfg.scene.front = env_cfg.scene.wrist = None
        env_cfg.observations.policy.front = env_cfg.observations.policy.wrist = None
        env_cfg.num_rerenders_on_reset = 0
    env: ManagerBasedRLEnv | DirectRLEnv = gym.make(task_name, cfg=env_cfg).unwrapped

    if args_cli.record:
        _replace_recorder_manager(env, env_cfg, args_cli)

    rate_limiter = None if args_cli.physics_only else RateLimiter(args_cli.step_hz)

    if hasattr(env, "initialize"):
        env.initialize()

    # one-time state machine setup (e.g. FK calibration)
    if corrective:
        from simulator.datagen.state_machine.cup_stacking_v10.recovery import (
            Intervention,
        )
        from simulator.datagen.state_machine.cup_stacking_v10.teacher import CodeTeacher

        if args_cli.suite:
            schedule = suite_schedule
        else:
            schedule = (Intervention(
                kind=args_cli.perturbation,
                magnitude=args_cli.magnitude,
                direction=args_cli.direction,
                delay=args_cli.delay,
                probability=args_cli.probability,
                retries=args_cli.retries,
            ),)
        sm = CodeTeacher(env_cfg.seed, schedule)
    else:
        sm = v10a.AdaptiveCupTeacher(env_cfg.seed) if adaptive else SMClass()
    policy = None
    if args_cli.diagnostic_act:
        from simulator.datagen.state_machine.cup_stacking_v10.diagnostic import (
            PolicyRecovery,
        )

        policy = PolicyRecovery(args_cli.diagnostic_act, args_cli.device)
    if adaptive:
        revision = None
        if shutil.which("git"):
            result = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
            revision = result.stdout.strip() or None
        # Preserve uncommitted pilot code alongside its configuration.
        source_dir = run_dir / "source"
        source_dir.mkdir()
        shutil.copyfile(__file__, source_dir / "generate.py")
        teacher_dir = Path(v10a.__file__).parent
        for path in teacher_dir.glob("*.py"):
            shutil.copyfile(path, source_dir / path.name)
        manifest = {
            "command": sys.argv,
            "seed": sm.seed,
            "attempts": args_cli.num_demos,
            "config": asdict(sm.config),
            "revision": revision,
            "dataset": args_cli.lerobot_dataset_repo_id,
        }
        if policy:
            manifest["policy"] = policy.info
        if corrective:
            manifest["schedule"] = [asdict(item) for item in schedule]
        shutil.copyfile(Path(v10a.__file__).parents[3] / "utils/lerobot_recorder.py",
                        source_dir / "lerobot_recorder.py")
        (run_dir / "run.json").write_text(json.dumps(manifest, indent=2))
    sm.setup(env)
    env.reset()
    sm.reset()

    fall_check_object_names = tuple(getattr(sm, "task_object_names", ()))

    resume_recorded_demo_count = 0
    if args_cli.record and args_cli.resume:
        resume_recorded_demo_count = env.recorder_manager._dataset_file_handler.get_num_episodes()
        print(f"Resume recording from existing dataset file with {resume_recorded_demo_count} demonstrations.")
    current_recorded_demo_count = resume_recorded_demo_count

    next_episode_idx = min(resume_recorded_demo_count, len(episodes))
    if next_episode_idx >= len(episodes):
        print(f"Resume count {next_episode_idx} ≥ total episodes {len(episodes)}; nothing to do.")
        env.close()
        simulation_app.close()
        return
    next_episode_idx += 1

    start_record_state = False
    pair_digest = hashlib.sha256()
    interrupted = False

    def signal_handler(signum, frame):
        """Handle SIGINT (Ctrl+C) signal."""
        nonlocal interrupted
        interrupted = True
        print("\n[INFO] KeyboardInterrupt (Ctrl+C) detected. Cleaning up resources...")

    original_sigint_handler = signal.signal(signal.SIGINT, signal_handler)
    cnt = 1
    success_ID = []
    try:
        if corrective and env.num_envs > 1:
            from simulator.datagen.state_machine.cup_stacking_v10.batch import collect

            with torch.inference_mode():
                collect(env, sm, args_cli, run_dir, auto_terminate,
                        lambda: simulation_app.is_running() and not simulation_app.is_exiting() and not interrupted)
            return
        while simulation_app.is_running() and not simulation_app.is_exiting() and not interrupted:
            with torch.inference_mode():
                if sm.is_episode_done:
                    if adaptive:
                        attempt = sm.metadata()
                        if policy:
                            attempt["policy_steps"] = policy.steps
                            if policy.steps:
                                attempt["phase"] = "ACT"
                                attempt["last_observation"] = None
                                attempt["final_cups"] = policy.previous.tolist()
                                attempt["retries"] = None
                            policy.reset()
                        if corrective and args_cli.record:
                            attempt["pair_sha256"] = pair_digest.hexdigest()
                            pair_digest = hashlib.sha256()
                        if args_cli.record:
                            recorder = env.recorder_manager
                            before = recorder.exported_successful_episode_count
                            attempt["buffered_frames"] = recorder._buffers.frames(0)
                            attempt["skip_frames"] = recorder._skip_frames
                    (
                        next_episode_idx,
                        current_recorded_demo_count,
                        start_record_state,
                        should_break,
                        successes,
                    ) = _on_episode_done(
                        env,
                        sm,
                        args_cli,
                        episodes,
                        next_episode_idx,
                        resume_recorded_demo_count,
                        current_recorded_demo_count,
                        start_record_state,
                    )
                    if adaptive:
                        saved = recorder.exported_successful_episode_count - before if args_cli.record else 0
                        attempt.update(
                            strict_success=successes[0], saved=saved,
                            dataset_index=before if saved else None,
                        )
                        with (run_dir / "attempts.jsonl").open("a") as log:
                            log.write(json.dumps(attempt) + "\n")
                        print(f"{args_cli.teacher}: {attempt['phase']} {attempt['reason']}, saved={saved}")
                        eligible = not corrective or attempt["record_from"] is not None
                        if args_cli.record and saved != int(successes[0] and eligible):
                            raise RuntimeError("v10 recorder export disagrees with strict success")
                    for success in successes:
                        if success:
                            print(f"\033[92m[Data Usage]{cnt}/{len(episodes)} success.\033[0m")
                            success_ID.append(cnt)
                        else:
                            print(f"\033[91m[Data Usage]{cnt}/{len(episodes)} fail.\033[0m")
                        cnt += 1
                    if should_break:
                        break
                else:
                    if not start_record_state:
                        if args_cli.record:
                            print("Start Recording!!!")
                        start_record_state = True

                    takeover = policy is not None and sm.run.record_from is not None
                    if takeover:
                        actions = policy.action(env.obs_buf["policy"])
                    else:
                        sm.pre_step(env)
                        actions = sm.get_action(env)
                    if corrective and args_cli.record:
                        if args_cli.record_nominal:
                            sm.run.start_nominal_recording(env.recorder_manager._skip_frames)
                        env.recorder_manager.capture_frame = sm.run.record_from is not None
                        if env.recorder_manager.capture_frame:
                            state = env.obs_buf["policy"]["joint_pos"]
                            pair_digest.update(torch.cat((state, actions), dim=1).cpu().numpy().tobytes())
                    env.step(actions)
                    if takeover:
                        policy.score(sm, env)
                    else:
                        sm.advance()

                    if fall_check_object_names and _any_object_fell(
                        env, fall_check_object_names, _FALL_THRESHOLD_Z
                    ):
                        print(
                            "[INFO] Task object fell off the table; aborting this "
                            "episode and skipping to next."
                        )
                        sm._episode_done = True

                if rate_limiter:
                    rate_limiter.sleep(env)

            if interrupted:
                break
    except Exception as e:
        import traceback

        print(f"\n[ERROR] An error occurred: {e}\n")
        traceback.print_exc()
        print("[INFO] Cleaning up resources...")
        if adaptive:
            raise
    finally:
        signal.signal(signal.SIGINT, original_sigint_handler)
        if args_cli.record and hasattr(env.recorder_manager, "finalize"):
            env.recorder_manager.finalize()
        env.close()
        simulation_app.close()

    print(f"Successful episodes: {success_ID}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        # Isaac Sim can hang on shutdown after an error; exit hard so the shell sees the failure.
        os._exit(1)
