"""Print matched ACT commands for a v9, v10a, v10b merge, without launching training."""

import argparse
import json
import shlex
from pathlib import Path


def subset(lengths, target):
    """Select whole episodes in source order with an exact frame budget."""
    paths = {0: ()}
    for index, length in enumerate(lengths):
        for count, indices in list(paths.items()):
            if count + length <= target:
                paths.setdefault(count + length, (*indices, index))
        if target in paths:
            return paths[target]
    raise ValueError(
        f"No whole-episode subset with {target} frames. Collect more before training."
    )


def variants(groups, slot=8250):
    """Keep 80% fixed replay and replace independent 10% slots."""
    nominal, diverse, recovery = groups
    if any(length != 825 for length in nominal) or slot % 825 or (10 * slot) % 4:
        raise ValueError("Expected 825-frame v9 and full four-sample batches")
    size = slot // 825
    if len(nominal) < 10 * size:
        raise ValueError("Not enough fixed-timing replay episodes")
    base = tuple(range(8 * size))
    d = tuple(len(nominal) + i for i in subset(diverse, slot))
    r = tuple(len(nominal) + len(diverse) + i for i in subset(recovery, slot))
    for use_d, first in enumerate((tuple(range(8 * size, 9 * size)), d)):
        for use_r, second in enumerate((tuple(range(9 * size, 10 * size)), r)):
            yield f"d{use_d}r{use_r}", sorted(base + first + second)


def main():
    import pyarrow.parquet as pq

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root", type=Path, help="Merge in v9, diverse nominal, corrective order"
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    manifest = json.loads((args.root / "merge_manifest.json").read_text())
    lengths = pq.read_table(
        args.root / "meta/episodes", columns=["episode_index", "length"]
    )
    lengths = lengths.sort_by("episode_index")["length"].to_pylist()
    groups = []
    for source in manifest["sources"]:
        n = source["total_episodes"]
        group, lengths = lengths[:n], lengths[n:]
        if len(group) != n or sum(group) != source["total_frames"]:
            raise ValueError("Merge order or episode counts disagree with manifest")
        groups.append(group)
    if lengths or len(groups) != 3:
        raise ValueError("Expected exactly three sources")
    for variant, episodes in variants(groups):
        name = f"cup-{variant}-s{args.seed}"
        print(
            shlex.join(
                [
                    ".venv/bin/lerobot-train",
                    f"--dataset.repo_id={manifest['output_repo_id']}",
                    f"--dataset.root={args.root}",
                    f"--dataset.episodes={json.dumps(episodes)}",
                    "--policy.path=outputs/train/act_v4/checkpoints/010000/pretrained_model",
                    "--policy.device=cuda",
                    "--policy.push_to_hub=false",
                    "--policy.n_action_steps=100",
                    "--policy.chunk_size=100",
                    "--policy.optimizer_lr=1e-5",
                    "--policy.optimizer_lr_backbone=1e-5",
                    "--batch_size=4",
                    "--num_workers=4",
                    "--steps=20000",
                    "--save_freq=5000",
                    f"--seed={args.seed}",
                    f"--output_dir=outputs/train/{name}",
                    f"--job_name={name}",
                    "--wandb.enable=false",
                ]
            )
        )


if __name__ == "__main__":
    main()
