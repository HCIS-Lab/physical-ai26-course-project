"""Stack the same episode of several recorded variants into one portrait video (640 wide, 30 fps) for a phone.

  .venv-sim/bin/python -I outputs/make_phone_video.py --episodes 0 2 4 --variants E6 E7_raw E8 \
      --labels "E6 ACT" "E7 GR00T" "E8 GR00T, vision unfrozen" --name E6_vs_E7_vs_E8

Reads outputs/videos/<variant>/epXXX_<status>.mp4 (from rollout_record.py) and writes
outputs/videos/phone/ep<N>_<name>.mp4. A variant whose episode ended early freezes on its last frame.
"""
import argparse
import glob
from pathlib import Path

import cv2
import imageio.v2 as iio
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--episodes", type=int, nargs="+", required=True)
ap.add_argument("--variants", nargs="+", required=True)
ap.add_argument("--labels", nargs="+", required=True)
ap.add_argument("--name", required=True)
a = ap.parse_args()
assert len(a.variants) == len(a.labels)
out_dir = ROOT / "outputs/videos/phone"
out_dir.mkdir(parents=True, exist_ok=True)
for ep in a.episodes:
    frames, status = [], []
    for d in a.variants:
        f = glob.glob(str(ROOT / f"outputs/videos/{d}/ep{ep:03d}_*.mp4"))[0]
        r = iio.get_reader(f)
        frames.append([x for i, x in enumerate(r) if i % 2 == 0])  # 60 -> 30 fps
        r.close()
        status.append("SUCCEEDED" if "succeeded" in f else "FAILED")
    n = max(len(x) for x in frames)
    path = out_dir / f"ep{ep}_{a.name}.mp4"
    w = iio.get_writer(path, fps=30, codec="libx264", quality=6, macro_block_size=8, pixelformat="yuv420p")
    for i in range(n):
        tiles = []
        for k, label in enumerate(a.labels):
            ended = i >= len(frames[k])
            img = cv2.resize(frames[k][min(i, len(frames[k]) - 1)], (640, 340), interpolation=cv2.INTER_AREA)
            img[:32] = 255
            txt = label + (f"  -> {status[k]}" if ended else "")
            col = (0, 130, 0) if ended and status[k] == "SUCCEEDED" else (190, 0, 0) if ended else (20, 20, 20)
            cv2.putText(img, txt, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.65, col, 2, cv2.LINE_AA)
            tiles += [img, np.full((6, 640, 3), 255, np.uint8)]
        w.append_data(np.vstack(tiles[:-1]))
    w.close()
    print(f"{path}: {status}", flush=True)
