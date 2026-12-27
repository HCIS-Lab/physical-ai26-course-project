"""Success-rate figure for report §4 from logs/rollout_E*.jsonl (50 episodes each, seed 42).

Usage: python outputs/figures/plot_success.py E1 E2 E3
Left: overall success rate with 95% Wilson interval. Right: success rate by the blue cup's y offset from its nominal position.
"""
import json, sys
from math import sqrt
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAMES = {"E1": "ACT", "E2": "Diffusion Policy", "E3": "GR00T N1.5", "E4": "ACT (before gap-fill)"}
COLORS = {"E1": "#257de0", "E2": "#f47230", "E3": "#00b894", "E4": "#6a4ce2"}   # fixed categorical slots per policy
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
NOMINAL_BLUE_Y = 6.48
BINS = ((-10, -5), (-5, 0), (0, 5), (5, 10))

def load(exp):
    return [d for d in map(json.loads, open(f"logs/rollout_{exp}.jsonl")) if d["type"] == "episode"]

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def style(ax):
    ax.grid(True, axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT2, labelsize=8)
    ax.set_ylim(0, 105); ax.set_yticks(range(0, 101, 20)); ax.set_yticklabels([f"{t}%" for t in range(0, 101, 20)])

exps = sys.argv[1:] or ["E1", "E2", "E3"]
data = {e: load(e) for e in exps}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9), dpi=200, gridspec_kw={"width_ratios": [1, 1.9]})

# Left: overall
for i, e in enumerate(exps):
    r = data[e]; k = sum(x["status"] == "succeeded" for x in r); n = len(r); lo, hi = wilson(k, n)
    a1.bar(i, 100 * k / n, width=0.6, color=COLORS[e])
    a1.errorbar(i, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], color=TEXT2, capsize=4, lw=1)
    a1.text(i, 100 * hi + 2, f"{100 * k / n:.0f}%\n({k}/{n})", ha="center", va="bottom", fontsize=8, color=TEXT)
a1.set_xticks(range(len(exps))); a1.set_xticklabels([f"{e}\n{NAMES[e]}" for e in exps], fontsize=8, color=TEXT)
style(a1); a1.set_ylim(0, 115)
a1.set_title("Overall success rate", loc="left", fontsize=11, fontweight="bold", color=TEXT)
a1.set_ylabel("success rate (50 episodes)", fontsize=9, color=TEXT2)

# Right: by blue cup y offset
w = 0.8 / len(exps)
counts = []
for j, e in enumerate(exps):
    rates = []
    for lo, hi in BINS:
        s = [x for x in data[e] if lo <= (x["factors"]["object_position"]["blue_cup"][1] - NOMINAL_BLUE_Y) * 100 < hi]
        rates.append(100 * sum(x["status"] == "succeeded" for x in s) / len(s))
        if j == 0: counts.append(len(s))
    x = np.arange(len(BINS)) + (j - (len(exps) - 1) / 2) * w
    a2.bar(x, rates, width=w - 0.02, color=COLORS[e], label=f"{e} {NAMES[e]}")
a2.set_xticks(range(len(BINS)))
a2.set_xticklabels([f"{lo:+d} to {hi:+d} cm\n(n={n})" for (lo, hi), n in zip(BINS, counts)], fontsize=8, color=TEXT)
style(a2)
a2.set_title("Success rate by blue cup y offset", loc="left", fontsize=11, fontweight="bold", color=TEXT)
a2.set_xlabel("blue cup y offset from nominal (negative = closer to the robot base)", fontsize=9, color=TEXT2)
a2.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT)

fig.text(0.01, 0.005, "Public eval (eval/cup_stacking_eval.py), seed 42: every policy sees the same 50 episodes. "
         "Error bars: 95% Wilson interval.", fontsize=7, color=TEXT2)
fig.tight_layout(rect=(0, 0.04, 1, 1))
out = f"outputs/figures/success_{'_'.join(exps)}.png"
fig.savefig(out, facecolor="white"); print(out)
