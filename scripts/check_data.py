from pathlib import Path
import pandas as pd
import numpy as np

root = Path("datasets/DanielDo211/cup-stacking-master-v1")

df = pd.concat([
    pd.read_parquet(p, columns=[
        "episode_index",
        "frame_index",
        "object_position.blue_cup",
        "object_position.pink_cup"
    ])
    for p in root.glob("data/**/*.parquet")
])

last = df.sort_values("frame_index").groupby(
    "episode_index"
).tail(1)

blue = np.stack(last["object_position.blue_cup"])
pink = np.stack(last["object_position.pink_cup"])

dx, dy, dz = (blue - pink).T

success = (
    (np.abs(dx) <= 0.02)
    & (np.abs(dy) <= 0.02)
    & (dz >= 0.08)
    & (dz <= 0.10)
)

print(f"Valid demonstrations: {success.sum()}/{len(success)}")
print(f"Success rate: {success.mean():.2%}")