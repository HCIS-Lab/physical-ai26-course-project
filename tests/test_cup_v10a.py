"""CPU-only adaptive execution tests, independent of Isaac Sim."""

import random
import sys
from dataclasses import replace
from pathlib import Path

import pytest

SIM_SRC = Path(__file__).resolve().parents[1] / "packages/simulator/src"
if str(SIM_SRC) not in sys.path:
    sys.path.insert(0, str(SIM_SRC))

from simulator.datagen.state_machine.cup_stacking_v10.execution import (
    Config,
    Execution,
    Observation,
    Phase,
    sample,
    strict_stack,
)

OPEN = Observation((0, 0, 0), 0, 0.08, (0.2, 0, 1), (0, 0, 1), (0, 0, -0.07))
CLOSED = replace(OPEN, width=0.06, error=(0, 0, 0.07))
LIFTED = replace(CLOSED, blue=(0.2, 0, 1.18), error=(0, 0, 0))
ABOVE = replace(LIFTED, blue=(0, 0, 1.18))
PLACED = replace(ABOVE, blue=(0, 0, 1.09), error=(0, 0, 0.07))
RELEASED = replace(OPEN, blue=PLACED.blue, relative=(0, 0, -0.16))


def attempt(**overrides):
    cfg = replace(Config(min_steps=(2,) * 7, timeouts=(8,) * 7, dwell=(2, 2)), **overrides)
    return Execution(cfg, sample(cfg, 100, 1))


def dwell(run, observation):
    run.advance(observation)
    run.advance(observation)


def test_minimum_pose_and_consecutive_dwell():
    run = attempt(min_steps=(4,) * 7)
    dwell(run, OPEN)
    assert run.phase == Phase.HOVER
    run.advance(replace(OPEN, angle=0.2))
    run.advance(OPEN)
    run.advance(replace(OPEN, error=(0.1, 0, 0)))
    run.advance(OPEN)
    assert run.phase == Phase.HOVER
    run.advance(OPEN)
    assert run.phase == Phase.APPROACH and run.steps == 0


def test_full_sequence_rejects_unstable_grasp_slip_and_premature_release():
    run = attempt()
    for obs in (OPEN, OPEN, CLOSED):
        dwell(run, obs)
    assert run.lift_start == CLOSED.blue
    dwell(run, replace(LIFTED, blue=CLOSED.blue))
    run.advance(replace(LIFTED, relative=(0, 0, -0.10)))
    run.advance(LIFTED)
    assert run.phase == Phase.LIFT
    dwell(run, LIFTED)
    dwell(run, replace(ABOVE, relative=(0, 0, -0.03)))
    assert run.phase == Phase.TRANSPORT
    dwell(run, ABOVE)
    dwell(run, ABOVE)
    assert run.phase == Phase.PLACE
    dwell(run, PLACED)
    dwell(run, replace(RELEASED, width=0.05))
    run.advance(replace(RELEASED, blue=(0, 0, 1.095)))
    run.advance(RELEASED)
    assert run.reason is None
    dwell(run, RELEASED)
    assert run.reason == "success" and sum(run.durations.values()) == run.total


def test_timeout_never_advances_or_leaks_to_next_attempt():
    run = attempt(timeouts=(2,) * 7)
    dwell(run, CLOSED)
    run.advance(OPEN)
    assert (run.reason, run.phase, run.total) == ("phase_timeout", Phase.HOVER, 2)
    fresh = attempt(budget=3)
    dwell(fresh, OPEN)
    fresh.advance(OPEN)
    assert fresh.reason == "episode_timeout" and fresh.phase == Phase.APPROACH
    assert fresh.durations == {"HOVER": 2, "APPROACH": 1}
    assert fresh.lift_start is fresh.grasp_offset is None


@pytest.mark.parametrize(
    "offset, expected",
    [
        ((0.02, -0.02, 0.08), True),
        ((0, 0, 0.10), True),
        ((0.021, 0, 0.09), False),
        ((0, -0.021, 0.09), False),
        ((0, 0, 0.079), False),
        ((0, 0, 0.101), False),
    ],
)
def test_official_geometry(offset, expected):
    assert strict_stack(offset) is expected


def test_sampling_is_local_reproducible_and_varies_motion_and_dwell():
    cfg = Config()
    state = random.getstate()
    samples = [sample(cfg, 100, i) for i in range(1, 21)]
    assert samples == [sample(cfg, 100, i) for i in range(1, 21)]
    assert state == random.getstate()
    assert len({s.hover for s in samples}) == len({s.correction for s in samples}) == 20
    assert len({s.dwell for s in samples}) > 1
    assert all(0.012 <= s.correction <= 0.015 and abs(s.yaw) <= 0.15 for s in samples)


def test_fall_and_nonfinite_state_abort():
    run = attempt()
    run.advance(replace(OPEN, pink=(0, 0, -1)))
    assert run.reason == "object_fell"
    run = attempt()
    run.advance(replace(OPEN, angle=float("nan")))
    assert run.reason == "nonfinite_state"
