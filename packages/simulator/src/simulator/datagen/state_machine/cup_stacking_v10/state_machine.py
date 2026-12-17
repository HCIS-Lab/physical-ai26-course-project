"""Opt-in cup teacher using v9 calibration, phase dispatch and Franka IK."""

from dataclasses import asdict

import torch
from isaaclab.utils.math import axis_angle_from_quat, quat_inv, quat_mul

from ..cup_stacking import (
    _GRIPPER_OPEN,
    CupStackingStateMachine,
    _clamp_delta,
    _constant_gripper,
    _shortest_quat,
)
from .execution import Config, Execution, Observation, Phase, sample


class AdaptiveCupTeacher(CupStackingStateMachine):
    """One synchronous environment, one independent sample per reset."""

    def __init__(self, seed: int, config: Config | None = None):
        super().__init__()
        self.seed = seed
        self.config = config or Config()
        self.attempt = 0

    def setup(self, env):
        if env.num_envs != 1 and not hasattr(self, "env_id"):
            raise ValueError("v10a requires --num_envs 1")
        super().setup(env)
        self._env = env
        names = list(env.scene["robot"].data.joint_names)
        self._fingers = [names.index(f"panda_finger_joint{i}") for i in (1, 2)]

    def reset(self):
        super().reset()
        self.attempt += 1
        self.run = Execution(self.config, sample(self.config, self.seed, self.attempt))
        self._target = self._orientation = None

    def _phase_move_above_target(self, blue, num_envs, device):
        self._hover = blue + blue.new_tensor(self.run.params.hover)
        # Interpolate only the command. Readiness always uses the final waypoint.
        alpha = min(1.0, self._step_count / max(1, self.config.min_steps[Phase.HOVER] - 1))
        target = torch.lerp(self._initial_ee_pos_w, self._hover, alpha)
        return target, _constant_gripper(num_envs, device, _GRIPPER_OPEN)

    def _phase_lift_blue(self, blue, num_envs, device):
        start = blue.new_tensor([self.run.lift_start])
        return super()._phase_lift_blue(start, num_envs, device)

    def get_action(self, env):
        if self._gripper_down_yaw_w is None:
            heading = self._current_hand_heading_yaw_w(env.scene["robot"])
            self._gripper_down_yaw_w = heading + self.run.params.yaw
        return super().get_action(env)

    def _joint_position_franka_action(self, env, target_pos_w, target_quat_w, gripper_cmd):
        self._target = self._hover if self.run.phase == Phase.HOVER else target_pos_w
        self._orientation = target_quat_w
        hand = self._ee_pos_w(env.scene["robot"])
        command = hand + _clamp_delta(target_pos_w - hand, self.run.params.correction)
        if getattr(self, "defer_ik", False):
            return command, target_quat_w, gripper_cmd
        return super()._joint_position_franka_action(env, command, target_quat_w, gripper_cmd)

    def advance(self):
        """Read updated physics before deciding the next command."""
        if self.is_episode_done:
            return
        scene = self._env.scene
        robot = scene["robot"]
        hand = self._ee_pos_w(robot)
        blue = scene["blue_cup"].data.root_pos_w
        pink = scene["pink_cup"].data.root_pos_w
        rotation = quat_mul(self._orientation, quat_inv(self._ee_quat_w(robot)))
        angle = axis_angle_from_quat(_shortest_quat(rotation)).norm(dim=-1)
        width = robot.data.joint_pos[:, self._fingers].sum(dim=-1)
        # Transfer a single row for all guards.
        row = torch.cat(
            (hand - self._target, angle[:, None], width[:, None], blue, pink, blue - hand), dim=1
        )[getattr(self, "env_id", 0)].tolist()
        obs = Observation(tuple(row[:3]), row[3], row[4], tuple(row[5:8]), tuple(row[8:11]), tuple(row[11:]))
        self.run.advance(obs)
        self._event = int(self.run.phase)
        self._step_count = self.run.steps
        self._episode_done = self.run.reason is not None

    def success_mask(self, env):
        offset = env.scene["blue_cup"].data.root_pos_w - env.scene["pink_cup"].data.root_pos_w
        return (
            (offset[:, :2].abs() <= 0.02).all(dim=1)
            & (offset[:, 2] >= 0.08)
            & (offset[:, 2] <= 0.10)
            & (self.run.reason == "success")
        )

    def metadata(self):
        return {
            "attempt": self.attempt,
            "seed": self.seed,
            "sample": asdict(self.run.params),
            "steps": self.run.total,
            "phase_steps": self.run.durations.copy(),
            "phase": self.run.phase.name,
            "reason": self.run.reason,
            "last_observation": asdict(self.run.previous) if self.run.previous else None,
        }
