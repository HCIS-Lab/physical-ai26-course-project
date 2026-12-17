"""Compare paired cup stage traces. Pass the two official rollout JSONL paths."""

import argparse
import collections
import json
from pathlib import Path

import numpy as np

STAGES = ("approach", "grasp", "lift", "transport", "placement", "release")


def read_run(path):
    """Require complete, ordered episodes matched to their own official outcomes."""
    header, *episodes = map(json.loads, path.read_text().splitlines())
    folder = path.with_suffix(".stages")
    rows = list(map(json.loads, (folder / "stages.jsonl").read_text().splitlines()))
    if len(rows) != len(episodes) or len(rows) != header["eval_rounds"]:
        raise ValueError(f"Incomplete rollout: {path}")
    for i, (episode, row) in enumerate(zip(episodes, rows)):
        if not (
            episode["episode"] == row["episode"] == i
            and episode["status"] == row["status"] != "aborted"
            and Path(row["rollout"]).resolve() == path.resolve()
        ):
            raise ValueError(f"Mismatched episode {i} in {path}")
        trace = np.load(folder / row["trace"])
        if trace.shape != (row["steps"], 11) or not len(trace):
            raise ValueError(f"Bad trace for episode {i} in {path}")
    workload = [
        header[k]
        for k in (
            "seed",
            "num_envs",
            "eval_sha256",
            "action_horizon",
            "episode_length_s",
        )
    ]
    workload.extend((e["episode"], e["factors"], e["instruction"]) for e in episodes)
    return workload, rows


def summarize(rows):
    """Count failures once. Official success can terminate before observable release."""
    failed = [r for r in rows if r["status"] == "failed"]
    counts = collections.Counter(r["failure_stage"] for r in failed)
    return {
        "episodes": len(rows),
        "successes": len(rows) - len(failed),
        "failures": len(failed),
        "first_unmet_among_failures": {k: counts[k] for k in (*STAGES, "unknown")},
        "milestone_observed": {
            s: sum(s in r["milestones"] for r in rows) for s in STAGES
        },
        "failed_with_drop_signal": sum(bool(r["drop_steps"]) for r in failed),
        "multiple_close_commands": sum(len(r["close_steps"]) > 1 for r in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs=2, type=Path)
    paths = parser.parse_args().logs
    (left, a), (right, b) = map(read_run, paths)
    if left != right:
        raise ValueError("Different evaluation conditions")
    result = {str(paths[0]): summarize(a), str(paths[1]): summarize(b)}
    result["both_failed"] = [
        x["episode"] for x, y in zip(a, b) if x["status"] == y["status"] == "failed"
    ]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
