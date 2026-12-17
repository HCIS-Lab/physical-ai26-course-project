"""Summarize a single teacher run and audit any successful LeRobot exports."""

import argparse
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path


def summarize(rows):
    """One observation per completed attempt, including all rejected retries."""
    injected = [r for r in rows if r.get("trigger") is not None]
    eligible = [r for r in rows if r.get("failures")]
    effective = [
        r
        for r in injected
        if r["failures"] and r["failures"][0]["kind"] == r["intervention"]["kind"]
    ]
    successes = [r for r in rows if r["strict_success"]]

    def rate(n, group):
        return {"count": n, "of": len(group), "rate": n / len(group) if group else None}

    return {
        "tsr": rate(len(successes), rows),
        "rsr": rate(sum(r["strict_success"] for r in eligible), eligible),
        "effectiveness": rate(len(effective), injected),
        "yield": rate(sum(r["saved"] for r in rows), rows)
        if "buffered_frames" in rows[0]
        else None,
        "terminal": dict(Counter(r["reason"] for r in rows)),
        "retries": [r.get("retries", 0) for r in rows],
        "success_seconds": [r["steps"] / 60 for r in successes],
        "success_steps_sd": statistics.pstdev(r["steps"] for r in successes)
        if successes
        else None,
    }


def summarize_policy(rows):
    """An untriggered teacher success cannot count toward learned recovery."""
    attempts = [r for r in rows if r["policy_steps"]]
    successes = sum(r["strict_success"] for r in attempts)
    return {
        "count": successes,
        "of": len(attempts),
        "rate": successes / len(attempts) if attempts else None,
    }


def audit(run, root, saved):
    """Decode both streams and reconstruct gripper commands from phase boundaries."""
    import av
    import numpy as np
    import pyarrow.parquet as pq

    info = json.loads((root / "meta/info.json").read_text())
    data = pq.read_table(root / "data")
    assert info["fps"] == 60 and len(data) == info["total_frames"]
    assert len(saved) == info["total_episodes"]
    np.testing.assert_array_equal(data["index"].to_numpy(), np.arange(len(data)))
    nominal = "--record-nominal" in json.loads((run / "run.json").read_text())["command"]
    episodes = []
    for i, row in enumerate(saved):
        table = data.filter(data["episode_index"].to_numpy() == i)
        n = len(table)
        start = row.get("record_from", row["skip_frames"])
        assert row["strict_success"] and i == row["dataset_index"]
        assert n == row["buffered_frames"] == row["steps"] - start
        np.testing.assert_array_equal(table["frame_index"].to_numpy(), np.arange(n))
        np.testing.assert_allclose(
            table["timestamp"].to_numpy(), np.arange(n) / 60, atol=1e-6
        )
        action = np.stack(table["action"].to_pylist())
        state = np.stack(table["observation.state"].to_pylist())
        assert action.shape == (n, 8) and state.shape == (n, 9)
        assert np.isfinite(action).all() and np.isfinite(state).all()
        if "history" in row:
            if nominal:
                assert row["intervention"]["kind"] == "none" and not row["retries"]
                assert not row["failures"] and row["trigger"] is None
                assert start == row["skip_frames"]
            else:
                assert start == row["failures"][0]["step"]
                assert row["trigger"] is None or row["trigger"] < start
            expected = np.ones(n)
            for event in row["history"]:
                closed = event["phase"] in ("CLOSE", "LIFT", "TRANSPORT", "PLACE")
                expected[max(0, event["start"] - start) :] = -1 if closed else 1
        else:
            phases = row["phase_steps"]
            expected = np.ones(n)
            expected[
                phases["HOVER"] + phases["APPROACH"] - start : n - phases["RETREAT"]
            ] = -1
        np.testing.assert_array_equal(action[:, -1], expected)
        digest = hashlib.sha256(
            np.concatenate((state, action), axis=1).astype("<f4").tobytes()
        ).hexdigest()
        if "pair_sha256" in row:
            assert digest == row["pair_sha256"]
        offset = np.stack(table["object_position.blue_cup"].to_pylist()) - np.stack(
            table["object_position.pink_cup"].to_pylist()
        )
        tail = offset[-row["sample"]["dwell"] :]
        assert (abs(tail[:, :2]) <= 0.02).all() and (
            (tail[:, 2] >= 0.08) & (tail[:, 2] <= 0.10)
        ).all()
        episodes.append(
            {
                "frames": n,
                "switches": (np.flatnonzero(np.diff(expected)) + 1).tolist(),
                "pair_sha256": digest,
                "final_offset": offset[-1].tolist(),
            }
        )
    for camera in ("front", "wrist"):
        count = 0
        for path in sorted(
            (root / "videos" / f"observation.images.{camera}").rglob("*.mp4")
        ):
            with av.open(str(path)) as video:
                for j, frame in enumerate(video.decode(video=0)):
                    assert abs(frame.time - j / 60) < 0.001
                    count += 1
        assert count == len(data)
    with (run / "dataset.sha256").open("w") as output:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                with path.open("rb") as stream:
                    print(
                        hashlib.file_digest(stream, "sha256").hexdigest(),
                        " ",
                        path,
                        file=output,
                        sep="",
                    )
    return episodes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run
    manifest = json.loads((run / "run.json").read_text())
    rows = [
        json.loads(line) for line in (run / "attempts.jsonl").read_text().splitlines()
    ]
    if not rows:
        raise ValueError("No completed attempts")
    if not __debug__:
        raise RuntimeError(
            "Run the audit without Python optimization so checks are enabled"
        )
    expected = manifest.get("attempts")
    if expected is None and "--num_demos" in manifest["command"]:
        expected = int(
            manifest["command"][manifest["command"].index("--num_demos") + 1]
        )
    if expected is None and "--suite" in manifest["command"]:
        expected = len(manifest["schedule"])
    if expected is not None and len(rows) != expected:
        raise ValueError(f"Incomplete run: {len(rows)} of {expected} attempts")
    assert [r["attempt"] for r in rows] == list(range(1, len(rows) + 1))
    result = summarize(rows)
    result["run"] = str(run)
    result["command"] = manifest["command"]
    result["revision"] = manifest["revision"]
    result["scenarios"] = [
        {
            "attempt": r["attempt"],
            "kind": r.get("intervention", {}).get("kind", "nominal"),
            "trigger": r.get("trigger"),
            "failure": r["failures"][0]["kind"] if r.get("failures") else None,
            "success": r["strict_success"],
            "terminal": r["reason"],
            "steps": r["steps"],
            "correction_steps": r["steps"] - r["record_from"]
            if r.get("record_from") is not None and r.get("failures")
            else None,
        }
        for r in rows
    ]
    if "policy" in manifest:
        result["policy"] = manifest["policy"]
        result["handoffs"] = sum(bool(r["policy_steps"]) for r in rows)
        result["policy_rsr"] = summarize_policy(rows)
    saved = [r for r in rows if r["saved"]]
    if "buffered_frames" in rows[0]:
        for row in rows:
            eligible = "record_from" not in row or row["record_from"] is not None
            eligible = eligible and row.get("matched_scenario", True)
            assert row["saved"] == int(row["strict_success"] and eligible)
            if not row["saved"]:
                assert row["dataset_index"] is None
        if not saved:
            root = Path("datasets") / manifest["dataset"]
            assert root.is_dir() and not list(root.glob("data/**/*.parquet"))
            assert not list(root.rglob("*.mp4")) and not list(root.rglob("*.png"))
    if saved:
        result["episodes"] = audit(run, Path("datasets") / manifest["dataset"], saved)
    report = json.dumps(result, indent=2)
    (run / "audit.json").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
