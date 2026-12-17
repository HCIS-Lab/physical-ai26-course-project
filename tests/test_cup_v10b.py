"""CPU state traces at the post-physics boundary."""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages/simulator/src"))
from simulator.datagen.state_machine.cup_stacking_v10.execution import (
    Config,
    Observation,
    Phase,
    sample,
)
from simulator.datagen.state_machine.cup_stacking_v10.recovery import (
    Intervention,
    Recovery,
)

EMPTY = Observation((0, 0, 0), 0, 0, (0, 0, 1), (0.2, 0, 1), (0, 0, -0.16))


def make(**kwargs):
    cfg = Config()
    return Recovery(cfg, sample(cfg, 100, 1), Intervention(**kwargs), 100, 1)


def lift(run, obs=EMPTY):
    run.phase = Phase.LIFT
    run.steps = 11
    run.lift_start = EMPTY.blue
    run.hand_at_close = 1.11
    run.advance(obs)


def test_nominal_recording_starts_after_warmup():
    run = make(kind="none", retries=0)
    for step in range(8):
        run.total = step
        run.start_nominal_recording(5)
        assert run.record_from == (None if step < 5 else 5)
    assert make(kind="none", retries=0).record_from is None
    for invalid in (make(kind="none"), make(retries=0)):
        with pytest.raises(ValueError):
            invalid.start_nominal_recording(0)


def test_one_shot_and_reset():
    run = make(delay=2)
    run.phase = Phase.APPROACH
    assert not any(run.offset())
    run.steps = 2
    assert run.offset()[2] == 0.06
    lift(run)
    assert run.record_from == run.total == 1 and run.phase == Phase.HOVER
    run.phase = Phase.APPROACH
    run.steps = 2
    assert not any(run.offset())
    lift(run)
    assert run.reason == "retry_limit" and run.retries == 1
    fresh = make(delay=2)
    assert fresh.record_from is fresh.trigger is None and not fresh.failures


def test_no_inferred_failure_from_command():
    run = make()
    run.phase = Phase.APPROACH
    run.offset()
    lift(run, replace(EMPTY, blue=(0, 0, 1.09)))
    assert run.trigger == 0 and not run.failures
    lift(run, replace(EMPTY, relative=(0, 0, -0.08)))
    assert not run.failures


def test_bounds_and_seeds():
    assert make(probability=0.5).selected == make(probability=0.5).selected
    assert not make(probability=0).selected
    for kwargs in (
        {"probability": 2},
        {"magnitude": float("nan")},
        {"delay": -1},
        {"retries": -1},
    ):
        with pytest.raises(ValueError):
            make(**kwargs)
    run = make(retries=0)
    lift(run)
    assert run.reason == "retry_limit" and run.record_from is None
    run = make()
    run.total = run.config.budget - 1
    lift(run)
    assert run.reason == "episode_timeout" and not run.failures


def test_approach_and_displacement_need_measured_error():
    run = make(kind="displace")
    run.phase = Phase.APPROACH
    run.previous = EMPTY
    run.offset()
    run.advance(EMPTY)
    assert not run.failures
    run.advance(replace(EMPTY, blue=(0.04, 0, 1)))
    assert run.failures[0]["kind"] == "displace"
    assert run.phase == Phase.HOVER and run.record_from == 2


def test_place_correction_preserves_grasp_and_slip_restarts():
    run = make(kind="place")
    run.phase = Phase.TRANSPORT
    run.grasp_offset = EMPTY.relative
    assert run.offset() == (0.06, 0, 0)
    run.advance(EMPTY)
    assert run.phase == Phase.TRANSPORT and run.grasp_offset == EMPTY.relative
    assert run.steps == 0 and run.record_from == 1 and not any(run.offset())
    run = make(kind="slip")
    run.peak_rise = 0.05
    lift(run)
    assert run.failures[0]["kind"] == "slip" and run.phase == Phase.HOVER


def test_recovery_metrics_and_matrix():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/datagen"))
    from audit import summarize
    from matrix import variants

    row = {
        "trigger": 0,
        "failures": [{"kind": "miss"}],
        "intervention": {"kind": "miss"},
        "strict_success": False,
        "saved": 0,
        "reason": "retry_limit",
        "retries": 0,
        "steps": 360,
    }
    rows = [
        row,
        dict(row, strict_success=True, reason="success"),
        dict(row, failures=[]),
        dict(row, trigger=None, failures=[]),
    ]
    result = summarize(rows)
    assert result["tsr"]["rate"] == 0.25
    assert result["rsr"]["rate"] == 0.5
    assert result["effectiveness"]["rate"] == 2 / 3
    assert result["yield"] is None and result["success_seconds"] == [6]
    assert summarize(rows[-1:])["rsr"]["rate"] is None
    groups = [[825] * 20, [700, 750, 900], [800, 850]]
    lengths = [length for group in groups for length in group]
    arms = dict(variants(groups, 1650))
    assert len(arms) == 4
    for episodes in arms.values():
        assert len(set(episodes)) == len(episodes)
        assert sum(lengths[i] for i in episodes) == 16500
    with pytest.raises(ValueError):
        list(variants([groups[0], [700], groups[2]], 1650))


def test_approach_observes_lateral_error_and_keeps_budget():
    run = make(kind="approach", magnitude=0.04, direction=1.5707963267948966)
    run.phase = Phase.APPROACH
    assert run.offset() == pytest.approx((0, 0.04, 0.05))
    for _ in range(8):
        run.advance(EMPTY)
    assert run.record_from is None
    run.advance(replace(EMPTY, relative=(0, -0.025, -0.13)))
    assert run.record_from == run.total == 9 and run.phase == Phase.HOVER
    run.advance(EMPTY)
    assert run.metadata()["phase_steps"] == {"APPROACH": 9, "HOVER": 1}
    assert run.total == 10


def test_below_table_ends_before_retry():
    run = make()
    run.table_z = 1.0
    run.advance(replace(EMPTY, blue=(0, 0, 0.90)))
    assert run.reason == "below_table" and run.retries == 0
    run.advance(EMPTY)
    assert run.total == 1


def test_schedule_is_held_out_and_command_replay_is_deterministic():
    from simulator.datagen.state_machine.cup_stacking_v10.scenarios import SUITES

    dev_seed, dev = SUITES["development"]
    held_seed, held = SUITES["heldout"]
    assert dev_seed != held_seed and not set(dev).intersection(held)
    for intervention in held:
        cfg = Config()
        runs = [
            Recovery(cfg, sample(cfg, held_seed, 1), intervention, held_seed, 1)
            for _ in range(2)
        ]
        assert runs[0].metadata() == runs[1].metadata()
        assert runs[0].params == runs[1].params


def test_policy_rsr_excludes_untriggered_teacher_success():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/datagen"))
    from audit import summarize_policy

    assert summarize_policy(
        [
            {"policy_steps": 0, "strict_success": True},
            {"policy_steps": 1200, "strict_success": False},
        ]
    ) == {"count": 0, "of": 1, "rate": 0.0}


def test_early_requires_empty_close_at_lateral_offset():
    run = make(kind="early")
    run.offset()
    run.phase = Phase.CLOSE
    for _ in range(35):
        run.advance(replace(EMPTY, relative=(0, 0, -0.07)))
    assert run.phase == Phase.CLOSE and not run.failures
    for _ in range(3):
        run.advance(replace(EMPTY, relative=(0.06, 0, -0.07)))
    assert run.phase == Phase.HOVER and run.record_from == 38
    assert run.failures[0]["kind"] == "early"


@pytest.mark.parametrize("rise", [0.0, 0.015])
def test_prelift_requires_grip_then_measured_loss_without_lift(rise):
    run = make(kind="prelift")
    run.phase = Phase.CLOSE
    held = replace(EMPTY, width=0.05, relative=(0, 0, -0.07))
    for _ in range(20):
        run.offset()
        run.advance(held)
    assert run.trigger is None
    run.offset()
    assert run.grip == held and run.trigger == 20
    for _ in range(3):
        run.advance(replace(EMPTY, relative=(0.05, 0, -0.07), blue=(0.05, 0, 1 + rise)))
    if rise:
        assert run.reason == "lift_before_slip" and run.record_from is None
    else:
        assert run.phase == Phase.HOVER and run.record_from == 23
        assert run.failures[0]["kind"] == "prelift"
