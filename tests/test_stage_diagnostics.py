"""Synthetic milestone traces and asynchronous reset boundaries."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages/simulator/src"))
from simulator.utils.stage_diagnostics import classify, write_round


def trajectory():
    frames = np.zeros((100, 11))
    frames[:, 2] = 0.4
    frames[:, 3] = 0.08
    frames[:, 7] = 0.2
    frames[:, 10] = 1
    frames[30:, 2] = 0.08
    frames[40:80, 10] = -1
    frames[40:80, 3] = 0.06
    frames[40:50, 6] = 0.02
    frames[50:70, 6] = 0.16
    frames[60:, 0] = frames[60:, 4] = 0.2
    frames[70:, 6] = 0.11
    frames[30:, 2] += frames[30:, 6]
    return frames


@pytest.mark.parametrize(
    "end,stage",
    [
        (30, "approach"),
        (40, "grasp"),
        (50, "lift"),
        (60, "transport"),
        (70, "placement"),
        (80, "release"),
        (100, "unknown"),
    ],
)
def test_first_missing_milestone(end, stage):
    assert classify(trajectory()[:end], "failed")["failure_stage"] == stage


def test_drop_and_retry():
    frames = trajectory()
    frames[56:60, 6] = 0
    frames[56:60, 10] = 1
    row = classify(frames, "succeeded")
    assert row["failure_stage"] is None
    assert row["drop_steps"] == [57]
    assert row["close_steps"] == [41, 61]


def test_async_tail_and_partial_batch(tmp_path):
    frames = np.stack([trajectory()] * 3, axis=1)
    write_round(tmp_path, "run", frames, [40, 100, 0], ["failed", "succeeded"], 6)
    rows = [
        json.loads(line)
        for line in (tmp_path / "stages.jsonl").read_text().splitlines()
    ]
    assert [r["episode"] for r in rows] == [6, 7]
    assert rows[0]["failure_stage"] == "grasp"
    assert len(np.load(tmp_path / "episode-006.npy")) == 40
    assert rows[1]["failure_stage"] is None
    assert not (tmp_path / "episode-008.npy").exists()
    assert classify(frames[:0, 0], "aborted")["failure_stage"] is None


def test_pre_reset_snapshot_is_independent_of_live_state():
    from types import SimpleNamespace

    import torch
    from simulator.utils.stage_diagnostics import observe_cups

    robot = SimpleNamespace(
        body_names=["panda_hand"],
        joint_names=["panda_finger_joint1", "panda_finger_joint2"],
        body_pos_w=torch.ones(2, 1, 3),
        joint_pos=torch.full((2, 2), 0.04),
    )
    cup = SimpleNamespace(data=SimpleNamespace(root_pos_w=torch.ones(2, 3)))
    env = SimpleNamespace(
        scene={"robot": SimpleNamespace(data=robot), "blue_cup": cup, "pink_cup": cup},
        device="cpu",
        num_envs=2,
        _cup_trace=[],
        action_manager=SimpleNamespace(action=torch.ones(2, 8)),
    )
    assert not observe_cups(env).any()
    cup.data.root_pos_w.zero_()
    assert env._cup_trace[0].shape == (2, 11)
    assert env._cup_trace[0][:, 4:10].eq(1).all()
