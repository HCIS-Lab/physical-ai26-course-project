"""Independent v10b controllers with shared physics, rendering and IK."""

import copy
import hashlib
import json

import torch

from ..cup_stacking import CupStackingStateMachine


def collect(env, prototype, args, run_dir, terminate, running):
    """Run exact attempt counts, excluding idle lanes from recording and export."""
    controllers = [copy.copy(prototype) for _ in range(env.num_envs)]
    for i, controller in enumerate(controllers):
        controller.env_id = i
        controller.defer_ik = True
    recorder = env.recorder_manager if args.record else None
    robot = env.scene["robot"]
    for start in range(0, args.num_demos, env.num_envs):
        active = controllers[: args.num_demos - start]
        digests = [hashlib.sha256() for _ in active]
        for i, controller in enumerate(active):
            controller.attempt = start + i
            controller.reset()
        # Finished lanes keep their last joint target. Their buffers are frozen.
        actions = torch.cat(
            (
                prototype._arm_joint_pos(robot),
                robot.data.joint_pos.new_ones((env.num_envs, 1)),
            ),
            dim=1,
        )
        while not all(c.is_episode_done for c in active):
            if not running():
                return
            capture = [False] * env.num_envs
            targets = prototype._ee_pos_w(robot).clone()
            rotations = prototype._ee_quat_w(robot).clone()
            grippers = actions[:, -1:].clone()
            live = []
            for i, controller in enumerate(active):
                if controller.is_episode_done:
                    continue
                live.append(i)
                pos, quat, grip = controller.get_action(env)
                targets[i], rotations[i], grippers[i] = pos[i], quat[i], grip[i]
                if args.record_nominal:
                    controller.run.start_nominal_recording(recorder._skip_frames)
                capture[i] = controller.run.record_from is not None
            commands = CupStackingStateMachine._joint_position_franka_action(
                prototype, env, targets, rotations, grippers
            )
            actions = commands if len(live) == env.num_envs else actions.clone()
            if len(live) != env.num_envs:
                actions[live] = commands[live]
            if recorder is not None:
                recorder.capture_mask = capture
                if any(capture):
                    pairs = (
                        torch.cat((env.obs_buf["policy"]["joint_pos"], actions), dim=1)
                        .cpu()
                        .numpy()
                    )
                    for i in live:
                        if capture[i]:
                            digests[i].update(pairs[i].tobytes())
            env.step(actions)
            for i in live:
                active[i].advance()

        rows = []
        mask = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
        index = (
            recorder.exported_successful_episode_count if recorder is not None else 0
        )
        for i, controller in enumerate(active):
            row = controller.metadata()
            success = controller.run.reason == "success"
            # A natural miss before a placement perturbation belongs to a different dataset.
            matched = args.record_nominal or (
                row["trigger"] is not None
                and row["failures"]
                and row["failures"][0]["kind"] == args.perturbation
            )
            row["matched_scenario"] = bool(matched)
            save = bool(
                recorder is not None
                and success
                and matched
                and row["record_from"] is not None
            )
            mask[i] = save
            row.update(
                env_id=i,
                strict_success=success,
                saved=int(save),
                dataset_index=index if save else None,
            )
            if recorder is not None:
                row.update(
                    buffered_frames=recorder._buffers.frames(i),
                    skip_frames=recorder._skip_frames,
                    pair_sha256=digests[i].hexdigest(),
                )
            index += int(save)
            rows.append(row)
        terminate(env, mask)
        env.reset()
        terminate(env, False)
        if recorder is not None and recorder.exported_successful_episode_count != index:
            raise RuntimeError(
                "Parallel export count disagrees with successful attempts"
            )
        with (run_dir / "attempts.jsonl").open("a") as log:
            for row in rows:
                log.write(json.dumps(row) + "\n")
                print(
                    f"v10b {row['attempt']}/{args.num_demos}: {row['reason']}, saved={row['saved']}"
                )
