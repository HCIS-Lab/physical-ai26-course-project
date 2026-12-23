"""Isaac Lab adapter for the corrective cup teacher."""

from dataclasses import replace

import torch

from .execution import Config, Phase
from .recovery import Recovery
from .state_machine import AdaptiveCupTeacher


class CodeTeacher(AdaptiveCupTeacher):
    """Apply perturbations before IK and use v10a's post-step observations."""

    def __init__(self, seed, intervention):
        base = Config()
        super().__init__(
            seed,
            replace(base, timeouts=(420, 180, 80, 270, 260, 150, 150), budget=1800),
        )
        self.intervention = intervention
        self.env_id = 0

    def reset(self):
        super().reset()
        self.shortfall = None
        self.run = Recovery(
            self.config,
            self.run.params,
            self.intervention[(self.attempt - 1) % len(self.intervention)],
            self.seed,
            self.attempt,
        )

    def _phase_move_above_target(self, blue, num_envs, device):
        run = self.run
        if run.spec.kind == "early" and run.selected and not run.failures:
            if self.shortfall is None:
                delta = self._initial_ee_pos_w - blue
                delta[:, 2] = 0
                distance = delta.norm(dim=1, keepdim=True)
                self.shortfall = delta * (
                    run.spec.magnitude / distance.clamp_min(run.spec.magnitude)
                )
            if run.steps >= run.spec.delay:
                blue = blue + self.shortfall
        return super()._phase_move_above_target(blue, num_envs, device)

    def _disturb_grip(self, cup):
        """Push along the fingers with the jaws still commanded closed."""
        run = self.run
        i = self.env_id
        yaw = self._gripper_down_yaw_w[i] + run.spec.direction
        # Synthetic lateral displacement avoids injecting upward momentum.
        pose = cup.data.root_pose_w[i : i + 1].clone()
        pose[0, :2] += torch.stack((yaw.cos(), yaw.sin())) * run.spec.magnitude
        cup.write_root_pose_to_sim(pose, env_ids=pose.new_tensor([i], dtype=torch.long))

    def _joint_position_franka_action(
        self, env, target_pos_w, target_quat_w, gripper_cmd
    ):
        offset = self.run.offset()
        run = self.run
        if run.trigger is not None and not run.failures:
            if run.spec.kind == "early" and run.phase in (Phase.APPROACH, Phase.CLOSE):
                target_pos_w = target_pos_w + self.shortfall
            if run.spec.kind == "prelift":
                target_pos_w = target_pos_w.new_tensor([run.origin]).expand_as(
                    target_pos_w
                )
                if run.total == run.trigger:
                    self._disturb_grip(env.scene["blue_cup"])
        if run.spec.kind == "displace" and run.trigger == run.total:
            cup = env.scene["blue_cup"]
            pose = cup.data.root_pose_w.clone()
            pose[:, :3] += pose.new_tensor(run.vector)
            cup.write_root_pose_to_sim(pose)
        if run.spec.kind == "slip" and run.trigger is not None and not run.failures:
            gripper_cmd = gripper_cmd.fill_(1.0)
        if any(offset):
            target_pos_w = target_pos_w + target_pos_w.new_tensor(offset)
        return super()._joint_position_franka_action(
            env, target_pos_w, target_quat_w, gripper_cmd
        )

    def metadata(self):
        return {**super().metadata(), **self.run.metadata()}
