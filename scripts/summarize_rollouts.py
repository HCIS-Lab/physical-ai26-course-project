"""Summarize rollout JSONL logs and compare paired runs (same seed, same episodes).

Usage:
    python scripts/summarize_rollouts.py outputs/rollout/*.jsonl
    python scripts/summarize_rollouts.py --markdown outputs/rollout/*.jsonl > results.md

Pairs: two logs with the same seed, num_envs, eval file and episode count see identical
episodes (per-episode seeding since upstream PR #4), so their outcomes are compared
episode by episode with an exact McNemar test.
"""

import argparse
import itertools
import json
import math
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval; stays inside [0, 1] for rates near 0 or 1."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value on the discordant pairs b, c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n
    return min(1.0, 2 * tail)


def read_log(path: Path) -> dict:
    header, *rows = (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    episodes = {r["episode"]: r for r in rows if r.get("type") == "episode"}
    done = {i: r for i, r in episodes.items() if r["status"] != "aborted"}
    checkpoint = Path(header.get("checkpoint_folder") or header["checkpoint"]).name
    return {
        "path": path,
        "model": checkpoint,
        "horizon": header.get("action_horizon"),
        "te": header.get("action_horizon") == 1,
        "seed": header.get("seed"),
        "num_envs": header.get("num_envs"),
        "eval_sha": header.get("eval_sha256"),
        "rounds": header.get("eval_rounds"),
        "episodes": done,
        "aborted": len(episodes) - len(done),
        "success": sum(r["status"] == "succeeded" for r in done.values()),
    }


def same_workload(a: dict, b: dict) -> bool:
    """Identical seed/settings and identical start factors in every shared episode."""
    keys = ("seed", "num_envs", "eval_sha", "rounds")
    if any(a[k] != b[k] for k in keys) or a["episodes"].keys() != b["episodes"].keys():
        return False
    return all(a["episodes"][i]["factors"] == b["episodes"][i]["factors"] for i in a["episodes"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--markdown", action="store_true", help="Print Markdown tables for the tracker.")
    args = parser.parse_args()
    runs = sorted((read_log(p) for p in args.logs), key=lambda r: (r["model"], r["seed"] or 0, r["horizon"] or 0))

    sep = " | " if args.markdown else "  "
    head = ["model", "TE", "horizon", "seed", "envs", "success/done", "rate", "95% CI", "aborted", "log"]
    print(("| " if args.markdown else "") + sep.join(head) + (" |" if args.markdown else ""))
    if args.markdown:
        print("|" + "---|" * len(head))
    for r in runs:
        n = len(r["episodes"])
        lo, hi = wilson(r["success"], n)
        cells = [r["model"], "yes" if r["te"] else "no", str(r["horizon"]), str(r["seed"]), str(r["num_envs"]),
                 f"{r['success']}/{n}", f"{r['success'] / max(n, 1):.1%}", f"{lo:.1%}-{hi:.1%}",
                 str(r["aborted"]), r["path"].name]
        print(("| " if args.markdown else "") + sep.join(cells) + (" |" if args.markdown else ""))

    print("\nPaired comparisons (same episodes):")
    found = False
    for a, b in itertools.combinations(runs, 2):
        if not same_workload(a, b):
            continue
        found = True
        both = a["episodes"].keys()
        only_a = sum(a["episodes"][i]["status"] == "succeeded" and b["episodes"][i]["status"] != "succeeded" for i in both)
        only_b = sum(b["episodes"][i]["status"] == "succeeded" and a["episodes"][i]["status"] != "succeeded" for i in both)
        print(f"  seed {a['seed']}: {a['model']} (h{a['horizon']}) {a['success']}/{len(both)} vs "
              f"{b['model']} (h{b['horizon']}) {b['success']}/{len(both)}; "
              f"only-first {only_a}, only-second {only_b}, McNemar p = {mcnemar_exact(only_a, only_b):.3f}")
    if not found:
        print("  none (pairs need the same seed, num_envs, eval file and episode count)")


if __name__ == "__main__":
    main()
