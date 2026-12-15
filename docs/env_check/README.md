# Group 6: act_v2_base gives 98% on Windows but ~20% on Linux with the same settings

## Summary

`pai26-group6/act_v2_base` (revision `step-300000`) scores 49/50 on the public eval on our Windows machine, but about 20% on a Linux machine with what we believe are the same settings. We would like help finding the cause, in particular whether it comes from rendering differences between the two machines.

One fact that may matter: **the V2 training data (`pai26-group6/toyblocks-v2`) was recorded on this same Windows machine.** So the policy was trained on images rendered by this machine's GPU and driver.

## Repository

- Repo: https://github.com/chloedeuxpancera/physical-ai26-group6, branch `main`, commit `f9b2f99`
- Upstream (`HCIS-Lab/physical-ai26-course-project`) is merged up to `60e3e6e`, which includes the damping, per-episode seeding and re-render fixes.
- Submodule `dependencies/IsaacLab` is at `4df6560`, the same as upstream, with no local changes.

### Code that differs from upstream

The files used by rollout are **identical to upstream** (`scripts/rollout.py`, `eval/toy_blocks_collection_eval.py`, everything under `packages/simulator/` except the file below, and `dependencies/`).

| File | Change | Used by rollout? |
|---|---|---|
| `packages/simulator/.../toy_blocks_collection/toy_blocks_collection_env_cfg.py` | Data collection only: `reference_weights` 0.99/0.01 → 0.5/0.5, and the light ranges widened to the eval ranges (2500–8000, 3000–6500 K) | No. The eval file defines its own env cfg. |
| `eval/diag_shift_in_eval.py`, `eval/diag_shift_out_eval.py` | Added: copies of the public eval with shifted block centres | Only for our diagnostic runs |
| `scripts/record_rollout.py` | Added: wraps `rollout.py` to save per-episode videos; does not change the simulation | Only when recording |
| `scripts/verification/*`, `specs/data_verification/*`, `tests/*`, `scripts/store.py` | Dataset verification tooling | No |
| `reports/evaluation/*` | Rollout logs and JSONL | No |

The training-data layout settings (official + wide stages) are on our branch `dataset-v2` (commit `cc1204f`), in the same `toy_blocks_collection_env_cfg.py`.

## Windows machine (98%)

| Item | Value |
|---|---|
| OS | Windows 10 Education 22H2 (build 19045) |
| GPU / driver | RTX 4090, driver 580.97 (CUDA 13.0 driver API) |
| Python | 3.11.5 |
| Isaac Sim / Isaac Lab | 5.1.0.0 / 0.54.3 (editable, from the submodule) |
| torch / torchvision | 2.7.0+cu128 / 0.22.0+cu128, cuDNN 9.7.1 |
| lerobot / leisaac | 0.4.4 / 0.4.0 (git `24d3bcd`, same as `requirements-sim.txt`) |

**Packages compared with `requirements-sim.txt`:** every pinned version that is installed matches exactly. The only pinned packages missing are Linux-only wheels: `nvidia-*-cu12` (on Windows the CUDA libraries ship inside the torch wheel), `triton`, `flash_attn` (GR00T only), `evdev`, `egl-probe`, and the `cmeel-*` / `pin` / `hpp-fcl` / `eigenpy` group. Full list: [`env_windows_sim_packages.txt`](env_windows_sim_packages.txt).

Note: the course install script (`make install-sim`) is Linux-only, so this environment was installed by hand with pip from `requirements-sim.txt`.

### Command and result

```
python scripts/rollout.py --task=eval/toy_blocks_collection_eval.py --policy_type=lerobot-act --policy_checkpoint_path=checkpoints/act_v2_base --policy_action_horizon=20 --device=cuda --enable_cameras --headless --num_envs=1 --eval_rounds=50 --seed=42
```

- Result: **49/50** (failed episode 39). Log and JSONL: `reports/evaluation/2026-12-14/act_v2_base_public_h20_damp10/`
- Other models with the same command: `act_v2_gw` 47/50, `act_v2_aug` 42/50.
- Checkpoint: `model.safetensors` sha256 starts with `06a8604d`; HF `main` and the `step-300000` tag point to the same commit `5b56c514`.

## Linux machine (~20%)

*To be filled in by the teammate who ran it:*

- OS, GPU model, driver version (`nvidia-smi`)
- Installed with `make install-sim` or Docker?
- `git log -1 --format=%h` and `git status` (any local changes?)
- The exact command used (headless or GUI, `--num_envs`, `--policy_action_horizon`)
- Package versions: `pip freeze` from `.venv-sim`
- Checkpoint sha256 of `model.safetensors`
- The terminal log and rollout JSONL

## What we would like to check

Since seeding is now per episode, both machines get the same layouts and lighting for the same seed and episode index, so the two JSONL files can be compared episode by episode. We can also save the first front and wrist camera frame of episode 0 on both machines and compare them directly, to see how much the rendered images differ.
