"""One-shot interventions and post-physics recovery guards for cup stacking."""

import math
import random
from dataclasses import asdict, dataclass

from .execution import Execution, Phase


@dataclass(frozen=True)
class Intervention:
    """Timing is zero-based within the trigger phase. Distances are metres."""

    kind: str = "miss"
    magnitude: float = 0.06
    direction: float = 0.0
    delay: int = 0
    probability: float = 1.0
    retries: int = 1

    def __post_init__(self):
        if self.kind not in (
            "miss",
            "none",
            "approach",
            "displace",
            "place",
            "slip",
            "early",
            "prelift",
        ):
            raise ValueError("Unknown perturbation")
        if not 0 < self.magnitude <= 0.15 or not math.isfinite(self.direction):
            raise ValueError("Invalid perturbation vector")
        if not 0 <= self.probability <= 1 or min(self.delay, self.retries) < 0:
            raise ValueError("Invalid probability, delay or retry limit")


class Recovery(Execution):
    """Retain the global budget and original sample across all retries."""

    def __init__(self, config, params, intervention, seed, attempt):
        super().__init__(config, params)
        self.spec = intervention
        self.key = f"v10b:{seed}:{attempt}"
        self.selected = (
            intervention.kind != "none"
            and random.Random(self.key).random() < intervention.probability
        )
        self.trigger = None
        self.failures = []
        self.retries = 0
        self.record_from = None
        self.history = []
        self.hover_checkpoint = None
        self.hand_at_close = None
        self.table_z = None
        self.peak_rise = 0.0
        self.origin = None
        self.grip_frames = 0
        self.grip = None
        self.empty_frames = 0
        self.max_rise = 0.0

    def start_nominal_recording(self, skip_frames):
        """Start hashing and capturing on the first command after camera warm-up."""
        if self.spec.kind != "none" or self.spec.retries:
            raise ValueError("Nominal recording requires no intervention or retries")
        if self.total == skip_frames:
            self.record_from = self.total

    @property
    def vector(self):
        angle = self.spec.direction
        return (
            self.spec.magnitude * math.cos(angle),
            self.spec.magnitude * math.sin(angle),
            0,
        )

    def offset(self):
        """Latch the first affected command index, never perturb the retry."""
        kind = self.spec.kind
        if not self.selected or self.failures:
            return (0, 0, 0)
        if kind == "early":
            if (
                self.phase == Phase.HOVER
                and self.steps >= self.spec.delay
                and self.trigger is None
            ):
                self.trigger = self.total
            return (0, 0, 0)
        if kind == "prelift":
            if (
                self.phase == Phase.CLOSE
                and self.trigger is None
                and self.steps >= max(20, self.spec.delay)
                and self.grip_frames >= 5
            ):
                self.trigger = self.total
                self.grip = self.previous
                self.origin = self.grip.blue
            return (0, 0, 0)
        target = {"place": Phase.TRANSPORT, "slip": Phase.LIFT}.get(
            kind, Phase.APPROACH
        )
        if self.phase == target and self.steps >= self.spec.delay:
            if kind == "slip" and self.peak_rise < self.spec.magnitude:
                return (0, 0, 0)
            if self.trigger is None:
                self.trigger = self.total
                if self.previous:
                    self.origin = self.previous.blue
            if kind == "miss":
                return (0, 0, self.spec.magnitude)
            if kind == "approach":
                # Make the lateral error observable above the rim before contact.
                return (*self.vector[:2], 0.05)
            if kind == "place":
                return self.vector
        if kind == "miss" and self.phase == Phase.CLOSE and self.trigger is not None:
            return (0, 0, 0.08 + self.spec.magnitude)
        return (0, 0, 0)

    def _ready(self, obs):
        # Never issue a lift command until the intended failure has been observed.
        if (
            self.phase == Phase.CLOSE
            and self.selected
            and not self.failures
            and self.spec.kind in ("early", "prelift")
        ):
            return False
        return super()._ready(obs)

    def _check_close(self, obs):
        xy = math.hypot(*obs.relative[:2])
        if self.spec.kind == "early":
            empty = (
                xy >= 0.035 and obs.width < 0.015 and -0.01 <= -obs.relative[2] <= 0.095
            )
        else:
            if self.grip is None:
                held = (
                    0.04 <= obs.width <= 0.06
                    and xy <= 0.02
                    and 0.05 <= -obs.relative[2] <= 0.09
                )
                self.grip_frames = self.grip_frames + 1 if held else 0
                return
            rise = obs.blue[2] - self.grip.blue[2]
            self.max_rise = max(
                self.max_rise, rise, rise - obs.relative[2] + self.grip.relative[2]
            )
            if self.max_rise > 0.01:
                self.reason = "lift_before_slip"
                return
            empty = xy >= 0.035 and obs.width < 0.02
        self.empty_frames = self.empty_frames + 1 if empty else 0
        if self.trigger is not None and self.empty_frames >= 3:
            self._retry(obs, self.spec.kind, Phase.HOVER)

    def _retry(self, obs, kind, phase):
        self.failures.append(
            {
                "kind": kind,
                "step": self.total,
                "phase": self.phase.name,
                "state": asdict(obs),
            }
        )
        if self.retries >= self.spec.retries:
            self.reason = "retry_limit"
            return
        self.retries += 1
        if self.record_from is None:
            self.record_from = self.total
        self.phase = phase
        self.steps = self.ready_steps = 0
        if phase == Phase.HOVER:
            self.lift_start = self.grasp_offset = None
            self.peak_rise = 0.0

    def advance(self, obs):
        if self.reason is not None:
            return
        phase = self.phase
        if self.steps == 0:
            self.history.append({"phase": phase.name, "start": self.total})
        elapsed = self.steps + 1
        super().advance(obs)
        if self.reason:
            return
        if self.table_z is None and phase == Phase.HOVER and elapsed == 100:
            self.table_z = min(obs.blue[2], obs.pink[2])
        if (
            self.table_z is not None
            and min(obs.blue[2], obs.pink[2]) < self.table_z - 0.05
        ):
            self.reason = "below_table"
            return
        if (
            phase == Phase.CLOSE
            and self.selected
            and not self.failures
            and self.spec.kind in ("early", "prelift")
        ):
            self._check_close(obs)
            return
        if self.trigger is not None and not self.failures:
            kind = self.spec.kind
            if kind == "displace" and math.dist(obs.blue, self.origin) > 0.02:
                self._retry(obs, kind, Phase.HOVER)
                return
            if (
                kind == "approach"
                and phase == Phase.APPROACH
                and self.total - self.trigger >= 8
                and math.hypot(*obs.relative[:2]) > 0.02
            ):
                self._retry(obs, kind, Phase.HOVER)
                return
            if (
                kind == "place"
                and phase == Phase.TRANSPORT
                and self._held(obs)
                and math.hypot(*obs.error) < self.config.position
                and math.hypot(*obs.offset[:2]) > 0.02
            ):
                self._retry(obs, kind, Phase.TRANSPORT)
                return
        if phase == Phase.HOVER and elapsed == 300:
            self.hover_checkpoint = asdict(obs)
        if (
            phase in (Phase.TRANSPORT, Phase.PLACE)
            and self.grasp_offset is not None
            and not self._held(obs)
            and -obs.relative[2] > 0.12
        ):
            self._retry(obs, "slip", Phase.HOVER)
            return
        if phase == Phase.CLOSE and self.phase == Phase.LIFT:
            self.hand_at_close = obs.blue[2] - obs.relative[2]
        # A stationary cup alone is inconclusive until the hand has risen clear.
        if phase == self.phase == Phase.LIFT and self.steps >= 12:
            rise = obs.blue[2] - self.lift_start[2]
            self.peak_rise = max(self.peak_rise, rise)
            hand_rise = obs.blue[2] - obs.relative[2] - self.hand_at_close
            if (
                self.peak_rise >= 0.03
                and self.peak_rise - rise > 0.025
                and -obs.relative[2] > 0.11
            ):
                self._retry(obs, "slip", Phase.HOVER)
            elif rise < 0.02 and hand_rise > 0.035 and -obs.relative[2] > 0.145:
                self._retry(obs, "miss", Phase.HOVER)

    def metadata(self):
        durations = {}
        for i, event in enumerate(self.history):
            end = (
                self.history[i + 1]["start"]
                if i + 1 < len(self.history)
                else self.total
            )
            name = event["phase"]
            durations[name] = durations.get(name, 0) + end - event["start"]
        return {
            "phase_steps": durations,
            "intervention": asdict(self.spec),
            "intervention_seed": self.key,
            "selected": self.selected,
            "trigger": self.trigger,
            "origin": self.origin,
            "grip": asdict(self.grip) if self.grip else None,
            "max_rise_before_loss": self.max_rise,
            "failures": self.failures,
            "retries": self.retries,
            "record_from": self.record_from,
            "history": self.history,
            "hover_300": self.hover_checkpoint,
        }
