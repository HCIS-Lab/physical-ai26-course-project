#!/usr/bin/env python3
"""Merge explicitly selected, complete local LeRobot v3 datasets (LeRobot 0.4.4)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from importlib.metadata import version
from pathlib import Path


SUPPORTED_VERSION = "0.4.4"
REPO_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*")


def repo_id(value: str) -> str:
    if not REPO_ID.fullmatch(value) or ".." in value or "--" in value:
        raise argparse.ArgumentTypeError("Expected a Hugging Face repo ID: owner/dataset")
    return value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    candidates = parser.add_mutually_exclusive_group(required=True)
    candidates.add_argument("--candidates", nargs="+", action="extend", type=repo_id,
                            help="Local dataset repo IDs under --data-root.")
    candidates.add_argument("--candidate-paths", nargs="+", action="extend", type=Path,
                            help="Explicit local dataset directories (relative or absolute).")
    parser.add_argument("--output-repo-id", required=True, type=repo_id,
                        help="New dataset ID, e.g. DanielDo211/cup-stacking-master-v1.")
    parser.add_argument("--data-root", type=Path, default=Path("datasets"),
                        help="Parent directory containing owner/dataset folders (default: datasets).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate local files and metadata without writing a dataset.")
    return parser.parse_args()


def require_files(root: Path, pattern: str) -> None:
    if not any(p.is_file() and p.stat().st_size > 0 for p in root.glob(pattern)):
        raise ValueError(f"{root}: missing or empty {pattern}")


def read_info(root: Path) -> dict:
    path = root / "meta/info.json"
    info = json.loads(path.read_text(encoding="utf-8"))
    if info.get("codebase_version") != "v3.0":
        raise ValueError(f"{root}: expected LeRobot v3.0")
    for key in ("total_episodes", "total_frames", "fps"):
        if type(info.get(key)) is not int or info[key] <= 0:
            raise ValueError(f"{root}: invalid or empty {key}")
    features = info.get("features")
    if not isinstance(features, dict) or not features:
        raise ValueError(f"{root}: missing feature schema")
    for key in ("observation.state", "observation.images.front",
                "observation.images.wrist", "action", "episode_index",
                "frame_index", "task_index"):
        if key not in features:
            raise ValueError(f"{root}: missing required feature {key}")
    for pattern in ("meta/stats.json", "meta/tasks.parquet",
                    "meta/episodes/**/*.parquet", "data/**/*.parquet"):
        require_files(root, pattern)
    for key, feature in features.items():
        if feature.get("dtype") == "video":
            require_files(root, f"videos/{key}/**/*.mp4")
    return info


def check_compatibility(reference: dict, candidate: dict, name: str) -> None:
    for key in ("codebase_version", "fps", "robot_type"):
        if reference.get(key) != candidate.get(key):
            raise ValueError(f"{name}: incompatible {key}: "
                             f"{candidate.get(key)!r} != {reference.get(key)!r}")
    first, other = reference["features"], candidate["features"]
    missing = sorted(first.keys() - other.keys())
    extra = sorted(other.keys() - first.keys())
    changed = sorted(k for k in first.keys() & other.keys() if first[k] != other[k])
    if missing or extra or changed:
        raise ValueError(f"{name}: incompatible feature schema; "
                         f"missing={missing}, extra={extra}, changed={changed}")


def main() -> int:
    args = parse_args()
    data_root = args.data_root.expanduser().resolve()
    if args.candidate_paths is not None:
        selections = []
        for index, candidate in enumerate(args.candidate_paths, 1):
            path = candidate.expanduser().resolve()
            try:
                name = repo_id(path.relative_to(data_root).as_posix())
            except (ValueError, argparse.ArgumentTypeError):
                name = f"local/candidate-{index:03d}"
            selections.append((name, path))
    else:
        selections = [(name, (data_root / name).resolve()) for name in args.candidates]
    if len(selections) < 2:
        raise ValueError("Select at least two candidates.")
    if len({name for name, _ in selections}) != len(selections):
        raise ValueError("Duplicate candidate repo IDs.")
    output_path = (data_root / args.output_repo_id).resolve()
    if output_path.exists() or (data_root / args.output_repo_id).is_symlink():
        raise ValueError(f"Output already exists: {output_path}. Choose a new version.")

    sources = []
    seen_paths = set()
    for name, path in selections:
        if path in seen_paths:
            raise ValueError(f"Duplicate candidate directory: {path}")
        if path == output_path or path in output_path.parents or output_path in path.parents:
            raise ValueError(f"Source and output overlap: {path}")
        seen_paths.add(path)
        info = read_info(path)
        if sources:
            check_compatibility(sources[0][2], info, name)
        sources.append((name, path, info))
        print(f"{name}: {info['total_episodes']} episodes, {info['total_frames']} frames ({path})")

    expected_episodes = sum(info["total_episodes"] for _, _, info in sources)
    expected_frames = sum(info["total_frames"] for _, _, info in sources)
    print(f"Expected total: {expected_episodes} episodes, {expected_frames} frames")
    print(f"Output: {output_path}")
    if args.dry_run:
        print("Dry run passed (file presence and metadata only; no files written).")
        return 0

    # Prevent LeRobot from trying to fetch missing source files from the Hub.
    # Set before importing any Hugging Face / LeRobot modules.
    os.environ["HF_HUB_OFFLINE"] = "1"
    installed = version("lerobot")
    if installed != SUPPORTED_VERSION:
        raise ValueError(f"Expected lerobot=={SUPPORTED_VERSION}, found {installed}. "
                         "Use the project's general environment.")

    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    from lerobot.datasets.dataset_tools import merge_datasets

    datasets = [LeRobotDataset(repo_id=name, root=path)
                for name, path, _ in sources]
    # Compare counts from the actual LeRobot loaders before writing anything.
    for dataset, (name, _, info) in zip(datasets, sources):
        if (dataset.meta.total_episodes != info["total_episodes"]
                or dataset.meta.total_frames != info["total_frames"]
                or len(dataset) != info["total_frames"]):
            raise ValueError(f"{name}: metadata and loaded data counts disagree")

    # The library handles episode/frame indices, task IDs, video timestamps,
    # Parquet files and aggregate normalization statistics.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        merged = merge_datasets(datasets, output_repo_id=args.output_repo_id,
                                output_dir=output_path)
        if (merged.meta.total_episodes != expected_episodes
                or merged.meta.total_frames != expected_frames
                or len(merged) != expected_frames):
            raise RuntimeError("Merged dataset counts do not match expected totals.")
        # Record provenance without changing the LeRobot metadata.
        manifest = {
            "output_repo_id": args.output_repo_id,
            "lerobot_version": installed,
            "sources": [{"repo_id": name,
                         "folder_name": path.name,
                         "total_episodes": info["total_episodes"],
                         "total_frames": info["total_frames"]}
                        for name, path, info in sources],
            "total_episodes": expected_episodes,
            "total_frames": expected_frames,
        }
        (output_path / "merge_manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except Exception:
        if output_path.exists():
            print(f"Merge did not complete: {output_path} may be partial. "
                  "Do not train on it; inspect it before removing it or choose a new output ID.",
                  file=sys.stderr)
        raise
    print(f"Merge complete: {expected_episodes} episodes, {expected_frames} frames")
    print(f"Manifest: {output_path / 'merge_manifest.json'}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
