#!/usr/bin/env python3
"""Offline replay metrics for any result file.  Usage: metrics.py EPISODES -- LABEL=FILE:PERIOD ...

PERIOD is how many actions run before the policy re-plans (ACT 100, Diffusion n_action_steps, GR00T 16).
"""
import sys

import numpy as np

S = "/tmp/claude-1003/s/567300045361/scratchpad"
sep = sys.argv.index("--")
EPS = [int(x) for x in sys.argv[1:sep]]


def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0])
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0] - np.where(d == 1)[0]))


print(f"{'variant':34s} {'MAE 1-8':>8s} {'rel err':>8s} {'path/net':>9s} {'jump':>6s} {'opens':>6s} {'closes':>7s}")
for spec in sys.argv[sep + 1:]:
    label, rest = spec.split("=")
    path, period = rest.rsplit(":", 1)
    period = int(period)
    r = np.load(path)
    e8, rel_num, rel_den, pth, net, jump, opens, closes = [], [], [], [], [], [], 0, 0
    for ep in EPS:
        m = np.load(f"{S}/frames/ep{ep}_meta.npz")
        p, a, s = r[f"ep{ep}"], m["action"], m["state"]
        n = len(p)
        k = np.arange(n) % period
        t0 = np.arange(n) - k
        err = np.abs(p[:, :7] - a[:, :7]).mean(1)
        e8.append(err[k < 8])
        rel_num.append(err)
        rel_den.append(np.abs(s[t0, :7] - a[:, :7]).mean(1))
        for c in range(0, n - period, period):
            seg = p[c:c + period, :7]
            pth.append(np.abs(np.diff(seg, axis=0)).sum(0).mean())
            net.append(np.abs(seg[-1] - seg[0]).mean())
        step = np.abs(np.diff(p[:, :7], axis=0)).mean(1)
        jump.append(step[(np.arange(1, n) % period) == 0])
        dc, pc = a[:, 7] < 0, p[:, 7] < 0  # sim: gripper command < 0 closes, >= 0 opens fully
        near = np.zeros(n, bool)
        for t in np.where(np.diff(dc.astype(int)) != 0)[0]:
            near[max(0, t - 15): t + 16] = True
        opens += len(runs(dc & ~pc & ~near))
        closes += len(runs(~dc & pc & ~near))
    d = np.degrees
    rel = np.concatenate(rel_num).mean() / np.concatenate(rel_den).mean()
    print(f"{label:34s} {d(np.concatenate(e8).mean()):7.3f}° {rel:8.3f} {np.mean(pth) / np.mean(net):9.1f} "
          f"{d(np.concatenate(jump).mean()):5.2f}° {opens:6d} {closes:7d}")
