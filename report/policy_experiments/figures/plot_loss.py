"""Plot training loss from lerobot-train logs (logs/train_<ID>.log), one panel per experiment.

Usage: python outputs/figures/plot_loss.py E1 E2 [E3 ...]
Loss definitions differ between policies, so each policy gets its own panel and y-axis.
"""
import re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAMES = {"E1": "E1  ACT", "E2": "E2  Diffusion Policy", "E3": "E3  GR00T N1.5", "E4": "E4  ACT (before gap-fill)"}
# Categorical slots in fixed order (default validated palette, light mode): one hue per policy.
COLORS = {"E1": "#257de0", "E2": "#f47230", "E3": "#00b894", "E4": "#6a4ce2"}
LOSS_NOTE = {"E1": "L1 + KL", "E2": "noise MSE", "E3": "flow-matching MSE", "E4": "L1 + KL"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
PAT = re.compile(r"step:(\S+) smpl:\S+ ep:\S+ epch:\S+ loss:(\S+)")

def read(exp, log_freq=200):
    txt = open(f"logs/train_{exp}.log", encoding="utf-8", errors="replace").read().replace("\r", "\n")
    loss = np.array([float(m[2]) for m in PAT.finditer(txt)])
    # Step labels in the log are rounded ("1K" for 1,200); rows are exactly log_freq steps apart.
    steps = log_freq * np.arange(1, len(loss) + 1)
    return steps, loss

exps = sys.argv[1:] or ["E1", "E2"]
fig, axes = plt.subplots(1, len(exps), figsize=(4.6 * len(exps), 3.6), dpi=200)
axes = np.atleast_1d(axes)
for ax, exp in zip(axes, exps):
    steps, loss = read(exp)
    smooth = np.convolve(loss, np.ones(5) / 5, mode="valid")   # 1,000-step moving average
    c = COLORS[exp]
    ax.plot(steps / 1000, loss, color=c, alpha=0.25, lw=1)
    ax.plot(steps[4:] / 1000, smooth, color=c, lw=2)
    ax.set_yscale("log")
    ax.set_title(NAMES[exp], loc="left", fontsize=11, color=TEXT, fontweight="bold")
    ax.set_xlabel("training step (thousands)", fontsize=9, color=TEXT2)
    ax.set_ylabel(f"training loss ({LOSS_NOTE[exp]}, log scale)", fontsize=9, color=TEXT2)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT2, labelsize=8)
    ax.set_xlim(0, steps[-1] / 1000 * 1.02)
    ax.annotate(f"{smooth[-1]:.4f}", (steps[-1] / 1000, smooth[-1]), xytext=(-4, 8),
                textcoords="offset points", ha="right", fontsize=8, color=TEXT)
fig.text(0.01, 0.005, "Light line: logged every 200 steps. Dark line: 1,000-step moving average. "
         "Loss is computed on training batches; scales differ between policies.", fontsize=7, color=TEXT2)
fig.tight_layout(rect=(0, 0.04, 1, 1))
out = f"outputs/figures/loss_{'_'.join(exps)}.png"
fig.savefig(out, facecolor="white")
print(out)
