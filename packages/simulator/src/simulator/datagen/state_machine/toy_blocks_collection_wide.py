"""G10 addition: customized scripted collector for the Toy Blocks task ("self-implemented method").

Added 2026-12-12 after review round 4 with Codex + Gemini (weakness W3: every demonstration was the
identical scripted motion). It is the course state machine (ToyBlocksCollectionStateMachine) with
two changes; the phase sequence, step counts, grasp, release and block order (green, blue, red) are
unchanged:

1. Pre-grasp offset, then clean correction (phase 0, "move above object", 250 steps).
   When the arm starts heading to a block we draw a horizontal offset (dx, dy) ~ U(-2, 2) cm, scaled
   down to at most 2.5 cm in length. For the first OFFSET_STEPS (100) steps of phase 0 the hover
   target is the block position PLUS the offset; for the remaining 150 steps it is the true block
   position. The demonstrations therefore contain "arm is off to the side -> moves back over the
   block" states, which a policy that drifts will see at test time.
   The recorded action label is simply what the scripted controller commanded (no relabelling),
   so every 100-step ACT action chunk is a smooth, executed trajectory. We deliberately did NOT use
   DART-style per-step noise with teacher relabelling: with 100-step chunks the labels would have to
   predict future random corrections that the current image cannot reveal (Gemini's objection).

2. Random heights, drawn once per episode and per env:
   hover height above the block      U(0.27, 0.33) m   (course: 0.30)
   lift / carry / retreat height     U(0.37, 0.43) m   (course: 0.40), and at least hover + 0.06 m

Randomness comes from a private torch.Generator (seed from env var G10_DATAGEN_SM_SEED, default
20001), separate from the environment's seed, so it never shifts the scene randomization.

This is "a customized scripted collector", not DART and not a human-like behaviour source.
"""

import os

import torch

from . import toy_blocks_collection as base
from .toy_blocks_collection import ToyBlocksCollectionStateMachine

OFFSET_MAX = 0.02
OFFSET_NORM_MAX = 0.025
OFFSET_STEPS = 100
HOVER_RANGE = (0.27, 0.33)
LIFT_RANGE = (0.37, 0.43)
LIFT_MIN_GAP = 0.06


class ToyBlocksCollectionWideStateMachine(ToyBlocksCollectionStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self._gen = torch.Generator(device="cpu")
        self._gen.manual_seed(int(os.environ.get("G10_DATAGEN_SM_SEED", "20001")))
        self._hover_z: torch.Tensor | None = None  # (num_envs,)
        self._lift_z: torch.Tensor | None = None
        self._offset_xy: torch.Tensor | None = None  # (num_envs, 2), redrawn per block
        self._offset_obj_idx: int = -1

    # ---- random draws -------------------------------------------------------------------------
    def _u(self, n: int, lo: float, hi: float) -> torch.Tensor:
        return lo + (hi - lo) * torch.rand(n, generator=self._gen)

    def _ensure_episode_draws(self, n: int, device) -> None:
        if self._hover_z is None or self._hover_z.shape[0] != n:
            hover = self._u(n, *HOVER_RANGE)
            lift = torch.maximum(self._u(n, *LIFT_RANGE), hover + LIFT_MIN_GAP)
            self._hover_z, self._lift_z = hover.to(device), lift.to(device)

    def _ensure_block_offset(self, n: int, device) -> None:
        if self._offset_xy is None or self._offset_obj_idx != self._current_object_idx:
            off = (torch.rand(n, 2, generator=self._gen) * 2.0 - 1.0) * OFFSET_MAX
            norm = off.norm(dim=1, keepdim=True).clamp_min(1e-9)
            off = off * torch.clamp(OFFSET_NORM_MAX / norm, max=1.0)
            self._offset_xy = off.to(device)
            self._offset_obj_idx = self._current_object_idx

    # ---- phases that use the hover / lift heights ----------------------------------------------
    def _phase_move_above_object(self, obj_pos_w, num_envs, device):
        self._ensure_episode_draws(num_envs, device)
        self._ensure_block_offset(num_envs, device)
        target = obj_pos_w.clone()
        target[:, 2] += self._hover_z
        if self._step_count < OFFSET_STEPS:
            target[:, 0:2] += self._offset_xy
        # Same smooth start as the course version: blend from where the hand was when the phase began.
        if self._initial_ee_pos_w is not None:
            denom = max(self._events_dt[self._event] - 1, 1)
            alpha = min(self._step_count / denom, 1.0)
            target = (1.0 - alpha) * self._initial_ee_pos_w + alpha * target
        return target, base._constant_gripper(num_envs, device, base._GRIPPER_OPEN)

    def _phase_lift(self, obj_pos_w, num_envs, device):
        self._ensure_episode_draws(num_envs, device)
        target = obj_pos_w.clone()
        target[:, 2] += self._lift_z
        return target, base._constant_gripper(num_envs, device, base._GRIPPER_CLOSE)

    def _phase_move_above_box(self, box_pos_w, num_envs, device):
        self._ensure_episode_draws(num_envs, device)
        target = box_pos_w.clone()
        target[:, 2] += self._lift_z
        return target, base._constant_gripper(num_envs, device, base._GRIPPER_CLOSE)

    def _phase_retreat(self, box_pos_w, num_envs, device):
        self._ensure_episode_draws(num_envs, device)
        target = box_pos_w.clone()
        target[:, 2] += self._lift_z
        return target, base._constant_gripper(num_envs, device, base._GRIPPER_OPEN)

    def reset(self) -> None:
        super().reset()
        self._hover_z = None  # redrawn at the start of the next episode
        self._lift_z = None
        self._offset_xy = None
        self._offset_obj_idx = -1
