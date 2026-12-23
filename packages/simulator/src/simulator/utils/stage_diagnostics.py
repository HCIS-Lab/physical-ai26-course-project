"""Passive cup rollout traces and offline stage estimates, independent of scoring."""

import json
from pathlib import Path

import numpy as np


def observe_cups(env):
    """Read post-physics poses before Isaac auto-resets a finished slot."""
    import torch

    robot = env.scene["robot"]
    if not hasattr(env, "_cup_indices"):
        env._cup_indices = (
            list(robot.data.body_names).index("panda_hand"),
            [
                list(robot.data.joint_names).index(f"panda_finger_joint{i}")
                for i in (1, 2)
            ],
        )
    hand, fingers = env._cup_indices
    # torch.cat snapshots the mutable simulation buffers without a per-step CPU sync.
    env._cup_trace.append(
        torch.cat(
            (
                robot.data.body_pos_w[:, hand],
                robot.data.joint_pos[:, fingers].sum(dim=1, keepdim=True),
                env.scene["blue_cup"].data.root_pos_w,
                env.scene["pink_cup"].data.root_pos_w,
                env.action_manager.action[:, -1:],
            ),
            dim=1,
        )
    )
    return torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)


def classify(trace, status):
    """Estimate the first unmet milestone. Event steps are one-based."""
    result = {
        "status": status,
        "steps": len(trace),
        "failure_stage": None,
        "milestones": {},
        "close_steps": [],
        "drop_steps": [],
    }
    if status == "aborted" or len(trace) < 30 or not np.isfinite(trace).all():
        if status == "failed":
            result["failure_stage"] = "unknown"
        return result
    hand, width = trace[:, :3], trace[:, 3]
    blue, pink, command = trace[:, 4:7], trace[:, 7:10], trace[:, 10]
    # Reset spawns the cup above the table. Use the settled height before contact.
    rise = blue[:, 2] - np.median(blue[19:30, 2])
    relative = hand - blue
    near = (np.linalg.norm(relative[:, :2], axis=1) <= 0.03) & (
        (relative[:, 2] >= -0.01) & (relative[:, 2] <= 0.11)
    )
    closed = command < 0
    result["close_steps"] = (
        np.flatnonzero(closed & ~np.r_[False, closed[:-1]]) + 1
    ).tolist()
    held = closed & (width < 0.078) & (np.linalg.norm(relative, axis=1) <= 0.12)
    offset = blue - pink
    aligned = np.max(np.abs(offset[:, :2]), axis=1) <= 0.02
    # Require sustained proximity and joint motion evidence before crediting a lift.
    gates = [
        ("approach", near),
        ("grasp", held & (rise >= 0.015)),
        ("lift", held & (rise >= 0.06)),
        ("transport", held & aligned & (rise >= 0.06)),
        ("placement", aligned & (offset[:, 2] >= 0.07) & (offset[:, 2] <= 0.12)),
        ("release", (command > 0) & (width >= 0.075)),
    ]
    start = 0
    for stage, mask in gates:
        hits = np.flatnonzero(mask[:-2] & mask[1:-1] & mask[2:])
        hits = hits[hits >= start]
        if not len(hits):
            if status == "failed":
                result["failure_stage"] = stage
            break
        start = int(hits[0])
        result["milestones"][stage] = start + 1
    if status == "failed" and result["failure_stage"] is None:
        result["failure_stage"] = "unknown"
    # Report separation after a lift separately from the final missing milestone.
    separated = (np.linalg.norm(relative, axis=1) > 0.12) & (rise < 0.035)
    carrying = False
    for i in range(len(trace)):
        if held[i] and rise[i] >= 0.06:
            carrying = True
        elif carrying and separated[i]:
            result["drop_steps"].append(i + 1)
            carrying = False
    return result


def write_round(directory, rollout, frames, lengths, statuses, first):
    """Discard auto-reset tails and keep one reproducible trace per counted episode."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "stages.jsonl").open("a") as output:
        for slot, status in enumerate(statuses):
            episode = first + slot
            trace = frames[: lengths[slot], slot]
            row = classify(trace, status)
            name = f"episode-{episode:03d}.npy"
            np.save(directory / name, trace)
            row.update(episode=episode, trace=name, rollout=str(rollout))
            print(json.dumps(row), file=output)
            print(
                f"[stages] episode {episode}: {status}, first unmet={row['failure_stage']}",
                flush=True,
            )
