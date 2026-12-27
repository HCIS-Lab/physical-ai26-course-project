"""Inference-time gripper debounce (analysis only; scripts/rollout.py and the policy files are not changed).

SmolVLA (E9) and Diffusion (E2) flip the gripper command between fully open and fully closed for a few
steps around the grasp, and E9 once opened a cup it was already holding (episode 6). This filter keeps one
gripper state per environment and sends -1 (closed) or +1 (open) for that state instead of the raw value:

  open   -> closed  after the policy has asked for "close" (value < 0) for CLOSE_N steps in a row
  closed -> open    after it has asked for "open" (value >= 0) for OPEN_N steps in a row

The arm joints are passed through untouched. Spec "3,30" means CLOSE_N 3, OPEN_N 30 (0.05 s and 0.5 s at
60 Hz): closing stays almost immediate, a short "open" blip while holding the cup is ignored. Success in
this task is the blue cup resting on the pink cup, so a later release does not change the outcome.
"""
import torch


class GripperFilter:
    def __init__(self, spec: str, index: int = 7):
        self.close_n, self.open_n = (int(x) for x in spec.split(","))
        self.index = index
        self.reset()

    def reset(self) -> None:
        self.closed = None  # bool per environment; created on the first call
        self.run = None  # steps in a row the raw command has disagreed with the state

    def __call__(self, actions: torch.Tensor) -> torch.Tensor:
        g = actions[:, self.index]
        if self.closed is None:
            self.closed = torch.zeros(g.shape[0], dtype=torch.bool, device=g.device)
            self.run = torch.zeros(g.shape[0], dtype=torch.long, device=g.device)
        disagree = (g < 0) != self.closed
        self.run = torch.where(disagree, self.run + 1, torch.zeros_like(self.run))
        need = torch.where(self.closed, torch.full_like(self.run, self.open_n), torch.full_like(self.run, self.close_n))
        flip = disagree & (self.run >= need)
        self.closed = self.closed ^ flip
        self.run = torch.where(flip, torch.zeros_like(self.run), self.run)
        out = actions.clone()
        out[:, self.index] = torch.where(self.closed, torch.full_like(g, -1.0), torch.full_like(g, 1.0))
        return out
