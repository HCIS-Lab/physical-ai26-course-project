"""Turn lerobot-train console logs into CSV files for the report's loss-curve figures.

Group 10 (G10) helper script, added 2026-12-12. We trained with --wandb.enable=false, so the only
record of the loss is the console log (logs/<run>.log), which prints a line like
    step:400 smpl:3K ep:1 epch:0.02 loss:2.997 grdn:... lr:...
every 200 steps. This script extracts (step, epoch, loss) from every such line.

Usage (from the repo root):
    .venv/bin/python tools/parse_train_logs.py logs/act_toy_after.log logs/diff_toy_long.log ...
Writes outputs/loss_curves/<run>.csv (one per log).
"""

import re
import sys
from pathlib import Path

LINE = re.compile(r"step:([0-9.]+)([KM]?) smpl:\S+ ep:\S+ epch:([0-9.]+) loss:([0-9.]+)")
SCALE = {"": 1, "K": 1_000, "M": 1_000_000}


def main() -> None:
    out_dir = Path("outputs/loss_curves")
    out_dir.mkdir(parents=True, exist_ok=True)
    for log in map(Path, sys.argv[1:]):
        rows = []
        for m in LINE.finditer(log.read_text(errors="ignore")):
            # The step is printed rounded ("86K"); rounding is fine for a curve with 200-step spacing.
            step = int(round(float(m.group(1)) * SCALE[m.group(2)]))
            rows.append((step, float(m.group(3)), float(m.group(4))))
        out = out_dir / f"{log.stem}.csv"
        out.write_text("step,epoch,loss\n" + "".join(f"{s},{e},{l}\n" for s, e, l in rows))
        print(f"{log.stem}: {len(rows)} points, last step {rows[-1][0] if rows else None} -> {out}")


if __name__ == "__main__":
    main()
