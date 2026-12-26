#!/usr/bin/env python3
"""Offline open-loop check: feed recorded demo frames to each policy the way scripts/rollout.py feeds sim frames.

  extract  decode the chosen episodes once into uint8 .npy files (front, wrist) plus state/action/task.
  replay   load one policy as rollout.py's LeRobotSyncPolicy does (same from_pretrained, same saved
           pre/post-processors, same raw_observation_to_observation), call select_action on every frame in
           order (same action queue and re-planning interval as the rollout), save the predicted actions.
  summary  compare the predictions with the demo actions.

Run from the project folder with .venv/bin/python -I.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root (file in outputs/analysis/offline_replay/)
REPO = "Jeffery901102/cup_stacking_sm_v1"
DROOT = ROOT / "datasets" / REPO
JOINTS = [f"panda_joint{i}" for i in range(1, 8)] + ["panda_finger_joint1", "panda_finger_joint2"]
CAMS = ["front", "wrist"]
POLICIES = {
    "E1": ("act", ROOT / "outputs/train/E1_act/checkpoints/last/pretrained_model"),
    "E2": ("diffusion", ROOT / "outputs/train/E2_diffusion/checkpoints/last/pretrained_model"),
    "E3": ("groot", ROOT / "outputs/train/E3_groot/checkpoints/last/pretrained_model"),
}


def extract(args):
    import torch
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    out = Path(args.frames)
    out.mkdir(parents=True, exist_ok=True)
    for ep in args.episodes:
        if (out / f"ep{ep}_meta.npz").exists():
            continue
        t0 = time.time()
        ds = LeRobotDataset(REPO, root=DROOT, episodes=[ep], video_backend="pyav")
        n = len(ds)
        loader = torch.utils.data.DataLoader(ds, batch_size=16, num_workers=args.workers, shuffle=False)
        imgs = {
            c: np.lib.format.open_memmap(out / f"ep{ep}_{c}.npy", mode="w+", dtype=np.uint8, shape=(n, 480, 640, 3))
            for c in CAMS
        }
        states, actions, frame_idx, ep_idx = [], [], [], []
        i, task = 0, None
        for b in loader:
            k = b["action"].shape[0]
            for c in CAMS:
                x = b[f"observation.images.{c}"]  # (k, 3, H, W) float in [0, 1], decoded uint8 / 255
                imgs[c][i : i + k] = (x * 255).round().clamp(0, 255).to(torch.uint8).permute(0, 2, 3, 1).numpy()
            states.append(b["observation.state"].numpy())
            actions.append(b["action"].numpy())
            frame_idx.append(b["frame_index"].numpy())
            ep_idx.append(b["episode_index"].numpy())
            task = b["task"][0]
            i += k
        for c in CAMS:
            imgs[c].flush()
        frame_idx = np.concatenate(frame_idx)
        assert i == n and (frame_idx == np.arange(n)).all() and (np.concatenate(ep_idx) == ep).all()
        np.savez(
            out / f"ep{ep}_meta.npz",
            state=np.concatenate(states),
            action=np.concatenate(actions),
            task=task,
        )
        print(f"episode {ep}: {n} frames, task '{task}', {time.time() - t0:.0f} s", flush=True)


def replay(args):
    import torch
    from lerobot.async_inference.helpers import raw_observation_to_observation
    from lerobot.policies.factory import get_policy_class, make_pre_post_processors

    ptype, path = POLICIES[args.policy]
    if args.ckpt:
        path = Path(args.ckpt)
    torch.manual_seed(args.seed)
    policy = get_policy_class(ptype).from_pretrained(str(path), local_files_only=True)
    policy.to("cuda")
    policy.eval()
    _ah = policy._groot_model.action_head
    _ah.float()
    _orig = _ah.get_action
    def _ga(bo, ai):
        for d in (bo, ai):
            for k in list(d.keys()):
                if torch.is_tensor(d[k]) and torch.is_floating_point(d[k]):
                    d[k] = d[k].float()
        with torch.autocast("cuda", enabled=False):
            return _orig(bo, ai)
    _ah.get_action = _ga
    print("action head dtype", next(_ah.parameters()).dtype, flush=True)
    if args.horizon:
        policy.config.n_action_steps = args.horizon
        policy.reset()
    if args.ode_steps:  # GR00T flow-matching integration steps (checkpoint default 4)
        policy._groot_model.action_head.num_inference_timesteps = args.ode_steps
    if args.denoise_steps:  # Diffusion denoising steps (checkpoint: DDIM 10)
        policy.diffusion.num_inference_steps = args.denoise_steps
    print(f"{args.policy}: {path} n_action_steps={policy.config.n_action_steps} ode={args.ode_steps} denoise={args.denoise_steps}", flush=True)
    pre, post = make_pre_post_processors(
        policy.config,
        pretrained_path=str(path),
        preprocessor_overrides={
            "device_processor": {"device": "cuda"},
            "rename_observations_processor": {"rename_map": {}},
        },
        postprocessor_overrides={"device_processor": {"device": "cuda"}},
    )
    n_act = policy.config.n_action_steps
    features = {
        "observation.state": {"dtype": "float32", "shape": (9,), "names": [f"{j}.pos" for j in JOINTS]}
    }
    for c in CAMS:
        features[f"observation.images.{c}"] = {
            "dtype": "image",
            "shape": (480, 640, 3),
            "names": ["height", "width", "channels"],
        }

    frames = Path(args.frames)
    result = {"n_action_steps": n_act}
    for ep in args.episodes:
        meta = np.load(frames / f"ep{ep}_meta.npz")
        cams = {c: np.load(frames / f"ep{ep}_{c}.npy", mmap_mode="r") for c in CAMS}
        state, task = meta["state"], str(meta["task"])
        n = state.shape[0]
        policy.reset()
        preds = np.zeros((n, 8), np.float32)
        t0 = time.time()
        for t in range(n):
            raw = {c: np.ascontiguousarray(cams[c][t]) for c in CAMS}
            raw["task"] = task
            for j, name in enumerate(JOINTS):
                raw[f"{name}.pos"] = float(state[t, j])
            obs = pre(raw_observation_to_observation(raw, features, policy.config.image_features))
            with torch.inference_mode():
                action = policy.select_action(obs)
            preds[t] = post(action).to("cpu").numpy().reshape(-1)[:8]
        result[f"ep{ep}"] = preds
        print(f"{args.policy} episode {ep}: {n} frames, {time.time() - t0:.0f} s", flush=True)
    np.savez(args.out, **result)


def summary(args):
    frames = Path(args.frames)
    rows = {}
    for name in args.results:
        tag, path = name.split("=")
        path, _, period = path.partition(":")  # optional ":<steps>" = real re-planning period
        r = np.load(path)
        n_act = int(period) if period else int(r["n_action_steps"])
        err, grip, hold, phase_err, per_ep = [], [], [], [], {}
        for ep in args.episodes:
            m = np.load(frames / f"ep{ep}_meta.npz")
            p, a, s = r[f"ep{ep}"], m["action"], m["state"]
            e = np.abs(p[:, :7] - a[:, :7])
            err.append(e)
            grip.append(np.sign(p[:, 7]) == np.sign(a[:, 7]))
            hold.append(np.abs(s[:, :7] - a[:, :7]))
            kk = np.arange(len(p)) % n_act
            t0 = np.arange(len(p)) - kk  # frame where this action's chunk was planned
            hold0 = np.abs(s[t0, :7] - a[:, :7]).mean(1)  # "stay where you were when planning"
            phase_err.append(np.c_[kk, e.mean(1), hold0])
            per_ep[ep] = float(e.mean())
        err, grip, hold, phase = np.concatenate(err), np.concatenate(grip), np.concatenate(hold), np.concatenate(phase_err)
        k = phase[:, 0]
        thirds = [phase[(k >= lo) & (k < hi), 1].mean() for lo, hi in
                  [(0, max(1, n_act // 3)), (n_act // 3, 2 * n_act // 3), (2 * n_act // 3, n_act)]]
        def rel(mask):
            return round(float(phase[mask, 1].mean() / phase[mask, 2].mean()), 3)
        rows[tag] = dict(
            n_action_steps=n_act,
            rel_err_own_chunk=rel(k >= 0),
            rel_err_first8=rel(k < 8),
            rel_err_k8_16=rel((k >= 8) & (k < 16)),
            mae_first8_deg=round(float(np.degrees(phase[k < 8, 1].mean())), 3),
            arm_mae_deg=float(np.degrees(err.mean())),
            arm_p95_deg=float(np.degrees(np.percentile(err.mean(1), 95))),
            per_joint_mae_deg=[round(float(x), 2) for x in np.degrees(err.mean(0))],
            gripper_agree=float(grip.mean()),
            hold_baseline_mae_deg=float(np.degrees(hold.mean())),
            mae_by_chunk_third_deg=[round(float(np.degrees(x)), 2) for x in thirds],
            per_episode_mae_deg={str(k_): round(float(np.degrees(v)), 2) for k_, v in per_ep.items()},
        )
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "replay", "summary"):
        s = sub.add_parser(name)
        s.add_argument("--frames", required=True)
        s.add_argument("--episodes", type=int, nargs="+", required=True)
    sub.choices["extract"].add_argument("--workers", type=int, default=4)
    sub.choices["replay"].add_argument("--policy", choices=list(POLICIES), required=True)
    sub.choices["replay"].add_argument("--out", required=True)
    sub.choices["replay"].add_argument("--horizon", type=int, default=0)
    sub.choices["replay"].add_argument("--ckpt", default="")
    sub.choices["replay"].add_argument("--ode_steps", type=int, default=0)
    sub.choices["replay"].add_argument("--denoise_steps", type=int, default=0)
    sub.choices["replay"].add_argument("--seed", type=int, default=0)
    sub.choices["summary"].add_argument("--results", nargs="+", required=True)
    a = ap.parse_args()
    {"extract": extract, "replay": replay, "summary": summary}[a.cmd](a)
