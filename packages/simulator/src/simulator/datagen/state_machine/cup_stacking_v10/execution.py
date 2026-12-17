"""Single-environment v10a guards. Distances are metres, angles radians, times steps."""

import math
import random
from dataclasses import dataclass
from enum import IntEnum


class Phase(IntEnum):
    HOVER = 0
    APPROACH = 1
    CLOSE = 2
    LIFT = 3
    TRANSPORT = 4
    PLACE = 5
    RETREAT = 6


@dataclass(frozen=True)
class Config:
    """Provisional pilot settings in v9 event order."""

    min_steps: tuple[int, ...] = (150, 60, 32, 60, 90, 30, 50)
    timeouts: tuple[int, ...] = (300, 180, 80, 210, 260, 150, 150)
    budget: int = 1200
    dwell: tuple[int, int] = (5, 10)
    hover_height: tuple[float, float] = (0.145, 0.165)
    hover_xy: float = 0.008
    correction: tuple[float, float] = (0.012, 0.015)
    position: float = 0.012
    orientation: float = 0.10
    min_rise: float = 0.06
    slip: float = 0.015
    stable_delta: float = 0.001

    def __post_init__(self):
        if not 0 < self.correction[0] <= self.correction[1] <= 0.015:
            raise ValueError("Correction must be positive and within the v9 cap")
        if self.budget < 1 or not 1 <= self.dwell[0] <= self.dwell[1]:
            raise ValueError("Invalid episode budget or dwell")
        if len(self.min_steps) != len(Phase) or len(self.timeouts) != len(Phase):
            raise ValueError("Expected one minimum and timeout per phase")
        if any(not 1 <= low <= high for low, high in zip(self.min_steps, self.timeouts)):
            raise ValueError("Invalid phase limits")


@dataclass(frozen=True)
class Sample:
    hover: tuple[float, float, float]
    correction: float
    yaw: float
    dwell: int


def sample(config: Config, seed: int, attempt: int) -> Sample:
    """Keep teacher sampling independent of simulator and global RNG state."""
    rng = random.Random(f"v10a:{seed}:{attempt}")
    xy = config.hover_xy
    return Sample(
        (rng.uniform(-xy, xy), rng.uniform(-xy, xy), rng.uniform(*config.hover_height)),
        rng.uniform(*config.correction),
        rng.uniform(-0.15, 0.15),
        rng.randint(*config.dwell),
    )


Vector = tuple[float, float, float]


def strict_stack(offset: Vector) -> bool:
    """Mirror the inclusive geometry in eval/cup_stacking_eval.py."""
    x, y, z = offset
    return abs(x) <= 0.02 and abs(y) <= 0.02 and 0.08 <= z <= 0.10


@dataclass(frozen=True)
class Observation:
    error: Vector  # Hand minus final phase target, before command clipping.
    angle: float
    width: float
    blue: Vector
    pink: Vector
    relative: Vector  # Blue minus hand.

    @property
    def offset(self) -> Vector:
        return tuple(a - b for a, b in zip(self.blue, self.pink))


class Execution:
    """One attempt. Only post-action observations can advance the phase."""

    def __init__(self, config: Config, params: Sample):
        self.config = config
        self.params = params
        self.phase = Phase.HOVER
        self.steps = 0
        self.total = 0
        self.ready_steps = 0
        self.durations = {}
        self.reason = None
        self.previous = None
        self.lift_start = None
        self.grasp_offset = None

    def _ready(self, obs: Observation) -> bool:
        cfg = self.config
        if obs.angle > cfg.orientation:
            return False
        if self.phase == Phase.CLOSE:
            # v9 commands the cup root. Contact can prevent reaching that Z.
            return (
                math.hypot(*obs.error[:2]) <= cfg.position
                and -0.01 <= obs.error[2] <= 0.085
                and obs.width < 0.078
            )
        if self.phase == Phase.PLACE:
            # Contact with the lower cup can stop descent before the hand target.
            return (
                math.hypot(*obs.error[:2]) <= cfg.position
                and -0.01 <= obs.error[2] <= 0.09
                and strict_stack(obs.offset)
                and self._held(obs)
            )
        if math.hypot(*obs.error) > cfg.position:
            return False
        if self.phase == Phase.LIFT:
            return (
                obs.blue[2] - self.lift_start[2] >= cfg.min_rise
                and math.hypot(*obs.relative) <= 0.12
                and self.previous is not None
                and math.dist(obs.relative, self.previous.relative) <= cfg.stable_delta
            )
        if self.phase == Phase.TRANSPORT:
            return self._held(obs) and math.hypot(*obs.offset[:2]) <= 0.02
        if self.phase == Phase.RETREAT:
            return (
                obs.width >= 0.075
                and strict_stack(obs.offset)
                and self.previous is not None
                and math.dist(obs.blue, self.previous.blue) <= cfg.stable_delta
                and math.dist(obs.pink, self.previous.pink) <= cfg.stable_delta
            )
        return obs.width >= 0.075

    def _held(self, obs: Observation) -> bool:
        return math.dist(obs.relative, self.grasp_offset) <= self.config.slip

    def advance(self, obs: Observation) -> None:
        if self.reason is not None:
            return
        self.total += 1
        self.steps += 1
        phase = self.phase
        self.durations[phase.name] = self.steps
        if not all(
            map(math.isfinite, (*obs.blue, *obs.pink, *obs.relative, *obs.error, obs.angle, obs.width))
        ):
            self.reason = "nonfinite_state"
            return
        if min(obs.blue[2], obs.pink[2]) < 0:
            self.reason = "object_fell"
            return
        self.ready_steps = self.ready_steps + 1 if self._ready(obs) else 0
        self.previous = obs
        ready = self.steps >= self.config.min_steps[phase] and self.ready_steps >= self.params.dwell
        if ready and phase == Phase.RETREAT:
            self.reason = "success"
        elif self.total >= self.config.budget:
            self.reason = "episode_timeout"
        elif ready:
            if phase == Phase.CLOSE:
                self.lift_start = obs.blue
            elif phase == Phase.LIFT:
                self.grasp_offset = obs.relative
            self.phase = Phase(phase + 1)
            self.steps = self.ready_steps = 0
        elif self.steps >= self.config.timeouts[phase]:
            self.reason = "phase_timeout"
