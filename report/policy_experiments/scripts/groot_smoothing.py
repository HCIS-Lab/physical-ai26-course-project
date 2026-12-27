"""Inference-time fixes for GR00T's within-chunk jitter (analysis only; the course rollout.py is not changed).

GR00T N1.5 samples each 16-step action chunk from noise. The offline replay showed that the resulting
step-to-step wiggle (~0.3 deg) is random: two seeds give uncorrelated wiggles. So it can be reduced at
inference time without retraining:

  avgN   sample the chunk N times from the same observation and average the samples
  line   replace each arm joint's 16 values by a least-squares straight line (gripper left as is)

Modes combine with "+", e.g. "avg8+line". apply(mode) patches GrootPolicy.predict_action_chunk in place.
"""
import torch


def _line_fit(actions: torch.Tensor, arm_dims: int = 7) -> torch.Tensor:
    # actions: (B, T, D) in the policy's normalized space; fit each arm dim over T
    B, T, D = actions.shape
    t = torch.arange(T, dtype=torch.float32, device=actions.device)
    A = torch.stack([torch.ones_like(t), t], dim=1)  # (T, 2)
    proj = A @ torch.linalg.pinv(A)  # (T, T) projection onto straight lines
    out = actions.clone()
    arm = actions[:, :, :arm_dims].float()
    out[:, :, :arm_dims] = torch.einsum("st,btd->bsd", proj, arm).to(actions.dtype)
    return out


def apply(mode: str) -> None:
    if not mode or mode == "none":
        return
    from lerobot.policies.groot.modeling_groot import GrootPolicy

    parts = mode.split("+")
    n = 1
    line = False
    for p in parts:
        if p.startswith("avg"):
            n = int(p[3:])
        elif p == "line":
            line = True
        else:
            raise ValueError(f"unknown GR00T smoothing mode part: {p}")
    orig = GrootPolicy.predict_action_chunk

    def patched(self, batch):
        chunks = [orig(self, batch) for _ in range(n)]
        actions = torch.stack(chunks).float().mean(0) if n > 1 else chunks[0]
        if line:
            actions = _line_fit(actions)
        return actions

    GrootPolicy.predict_action_chunk = patched
    print(f"[groot_smoothing] mode={mode}: {n} sample(s) per chunk, line fit={line}", flush=True)
