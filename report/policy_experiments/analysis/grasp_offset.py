#!/usr/bin/env python3
"""Where does each policy close its gripper, compared with E6 (ACT, 98%) in the same episode?

Reads the per-episode npz files written by outputs/rollout_record.py (outputs/videos/<variant>/epXXX_*.npz:
action (T, 8) commanded joints + gripper, joint_pos (T, 9) measured joints). Seed 42 gives every variant the same
cup positions in the same episode, so E6's grasp point stands in for the cup position.

  grasp point  fingertip position (Panda forward kinematics on the measured joints) at the first step whose
               gripper command is < 0 (the simulator closes on < 0)
  offset       grasp point minus E6's grasp point in the same episode (cm): horizontal distance and height
  jitter       mean |second difference| of the commanded arm joints, degrees per step (demos 0.02)

Usage: .venv/bin/python -I outputs/analysis/grasp_offset.py E7_raw E8 [--ref E6]
"""
import argparse
import glob
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root (file in outputs/analysis/)
# Panda, modified DH (Craig): (a_{i-1}, d_i, alpha_{i-1}) per joint
DH = [(0, 0.333, 0), (0, 0, -np.pi / 2), (0, 0.316, np.pi / 2), (0.0825, 0, np.pi / 2),
      (-0.0825, 0.384, -np.pi / 2), (0, 0, np.pi / 2), (0.088, 0, np.pi / 2)]
TIP = 0.107 + 0.1034  # flange + hand to fingertip centre, along the last z axis


def fingertip(q):
    T = np.eye(4)
    for (a, d, al), th in zip(DH, q[:7]):
        ca, sa, ct, st = np.cos(al), np.sin(al), np.cos(th), np.sin(th)
        T = T @ np.array([[ct, -st, 0, a], [st * ca, ct * ca, -sa, -d * sa], [st * sa, ct * sa, ca, d * ca], [0, 0, 0, 1]])
    return (T @ np.array([0, 0, TIP, 1.0]))[:3]


def load(variant):
    out = {}
    for f in sorted(glob.glob(f"{ROOT}/outputs/videos/{variant}/ep*_*.npz")):
        name = os.path.basename(f)
        ep, status = int(name[2:5]), name[6:-4]
        d = np.load(f, allow_pickle=True)
        act, q = d["action"], d["joint_pos"]
        close = np.flatnonzero(act[:, 7] < 0)
        grasp = fingertip(q[close[0]]) if len(close) else None
        jit = np.degrees(np.abs(np.diff(act[:, :7], 2, axis=0))).mean()
        out[ep] = dict(status=status, grasp=grasp, jitter=jit, t_close=close[0] / 60 if len(close) else None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="+")
    ap.add_argument("--ref", default="E6")
    a = ap.parse_args()
    ref = load(a.ref)
    print(f"{a.ref}: success {sum(v['status'] == 'succeeded' for v in ref.values())}/{len(ref)}, "
          f"jitter {np.mean([v['jitter'] for v in ref.values()]):.3f} deg/step")
    for var in a.variants:
        res = load(var)
        print(f"\n{var}: success {sum(v['status'] == 'succeeded' for v in res.values())}/{len(res)}, "
              f"jitter {np.mean([v['jitter'] for v in res.values()]):.3f} deg/step")
        hs, zs = [], []
        for ep, v in sorted(res.items()):
            r = ref.get(ep)
            if v["grasp"] is None or r is None or r["grasp"] is None:
                print(f"  ep{ep}: {v['status']:9s} no gripper close" if v["grasp"] is None else f"  ep{ep}: no reference")
                continue
            dx, dy, dz = (v["grasp"] - r["grasp"]) * 100
            h = np.hypot(dx, dy); hs.append(h); zs.append(dz)
            print(f"  ep{ep}: {v['status']:9s} close at {v['t_close']:4.1f} s (ref {r['t_close']:4.1f} s)  "
                  f"dx {dx:+5.1f} dy {dy:+5.1f} cm  horizontal {h:4.1f} cm  height {dz:+5.1f} cm")
        if hs:
            print(f"  mean horizontal offset {np.mean(hs):.1f} cm (median {np.median(hs):.1f}), mean height {np.mean(zs):+.1f} cm")


if __name__ == "__main__":
    main()
