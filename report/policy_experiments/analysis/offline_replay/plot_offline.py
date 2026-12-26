#!/usr/bin/env python3
"""Demo action vs each policy's offline-replayed action for one episode: one panel per joint shown."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

S = Path("/tmp/claude-1003/s/567300045361/scratchpad")
ep = int(sys.argv[1]) if len(sys.argv) > 1 else 5
out = Path(sys.argv[2]) if len(sys.argv) > 2 else S / f"offline_ep{ep}.png"
COLORS = {"E1": "#257de0", "E2": "#f47230", "E3": "#00b894"}
NAMES = {"E1": "ACT", "E2": "Diffusion", "E3": "GR00T N1.5"}
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
PANELS = [(1, "joint 2 (shoulder)"), (3, "joint 4 (elbow)"), (5, "joint 6 (wrist)"), (7, "gripper command")]

m = np.load(S / "frames" / f"ep{ep}_meta.npz")
demo, fps = m["action"], 60.0
t = np.arange(len(demo)) / fps
preds = {e: np.load(S / "analysis" / f"offline_{e}.npz")[f"ep{ep}"] for e in COLORS
         if (S / "analysis" / f"offline_{e}.npz").exists()}

fig, axes = plt.subplots(len(PANELS), 1, figsize=(9, 8.2), sharex=True)
for ax, (j, title) in zip(axes, PANELS):
    scale = 1.0 if j == 7 else 180 / np.pi
    ax.plot(t, demo[:, j] * scale, color=INK, lw=3.2, alpha=0.25, label="demo (dataset action)", solid_capstyle="round")
    for e, p in preds.items():
        ax.plot(t, p[:, j] * scale, color=COLORS[e], lw=1.6, label=f"{e} {NAMES[e]}")
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    ax.set_ylabel("command" if j == 7 else "degrees", fontsize=9, color=MUTED)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
axes[-1].set_xlabel("time in episode (s)", fontsize=9, color=MUTED)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.995))
fig.suptitle(f"Offline replay on demo episode {ep}: predicted vs recorded action", fontsize=11.5,
             color=INK, fontweight="bold", x=0.02, ha="left", y=1.035)
fig.tight_layout(rect=(0, 0, 1, 0.965))
fig.savefig(out, dpi=150, bbox_inches="tight")
print(out)
