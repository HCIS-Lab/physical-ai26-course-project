"""Diagnostic ACT handoff after a scripted failure. No expert commands after handoff."""

import hashlib
from pathlib import Path

import torch

from .execution import strict_stack


class PolicyRecovery:
    """Checkpoint inputs are limited to the same joint and RGB observations as rollout."""

    def __init__(self, checkpoint, device):
        from lerobot.policies.act.modeling_act import ACTPolicy
        from lerobot.policies.factory import make_pre_post_processors

        path = Path(checkpoint)
        with (path / "model.safetensors").open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        with torch.random.fork_rng():
            self.policy = (
                ACTPolicy.from_pretrained(str(path), local_files_only=True)
                .to(device)
                .eval()
            )
        override = {"device_processor": {"device": device}}
        self.pre, self.post = make_pre_post_processors(
            self.policy.config,
            pretrained_path=str(path),
            preprocessor_overrides=override,
            postprocessor_overrides=override,
        )
        self.info = {
            "checkpoint": str(path),
            "weights_sha256": digest,
            "horizon": self.policy.config.n_action_steps,
        }
        self.reset()

    def reset(self):
        self.policy.reset()
        self.steps = self.stable = 0
        self.previous = None

    def action(self, obs):
        batch = {"observation.state": obs["joint_pos"]}
        for camera in ("front", "wrist"):
            batch[f"observation.images.{camera}"] = (
                obs[camera].permute(0, 3, 1, 2).float() / 255
            )
        action = self.post(self.policy.select_action(self.pre(batch)))
        if action.shape != (1, 8) or not torch.isfinite(action).all():
            raise ValueError("Invalid ACT output")
        return action

    def score(self, teacher, env):
        """Score post-action physics only. Allow 20 simulated seconds after handoff."""
        scene = env.scene
        blue = scene["blue_cup"].data.root_pos_w[0]
        pink = scene["pink_cup"].data.root_pos_w[0]
        width = scene["robot"].data.joint_pos[0, teacher._fingers].sum()
        poses = torch.stack((blue, pink))
        settled = (
            self.previous is not None
            and (poses - self.previous).norm(dim=1).max() <= 0.001
        )
        self.previous = poses.clone()
        self.steps += 1
        run = teacher.run
        if self.steps == 1:
            run.history.append({"phase": "ACT", "start": run.total})
        run.total += 1
        self.stable = (
            self.stable + 1
            if settled and width >= 0.075 and strict_stack((blue - pink).tolist())
            else 0
        )
        if not torch.isfinite(poses).all() or min(blue[2], pink[2]) < 0:
            run.reason = "invalid_scene"
        elif self.stable >= run.params.dwell:
            run.reason = "success"
        elif self.steps >= 1200:
            run.reason = "policy_timeout"
        teacher._episode_done = run.reason is not None
