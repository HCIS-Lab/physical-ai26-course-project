"""Run scripts/rollout.py unchanged and save one MP4 per episode (front | wrist camera, side by side).

Usage (from the repo root, same arguments as rollout.py, plus the two below):

    python scripts/record_rollout.py --record_dir outputs/videos/act_v2_base_h20 --record_start 39 \
        --task=eval/toy_blocks_collection_eval.py --policy_type=lerobot-act \
        --policy_checkpoint_path=checkpoints/act_v2_base --policy_action_horizon=20 \
        --device=cuda --enable_cameras --headless --num_envs=1 --eval_rounds=1 --seed=42

--record_dir    where the MP4s go (created if missing; existing files are never overwritten)
--record_start  global episode index of the first episode to run (default 0). Rollout seeds every episode
                from (seed, global episode index), so --record_start 39 --eval_rounds 1 replays exactly
                episode 39 of a normal 50-episode run with the same seed. The JSONL written by rollout.py
                numbers episodes from 0; add --record_start to get the global index.

Only reads the camera observations the policy already receives; it does not change the simulation, the
policy input or the success check. num_envs must be 1.
"""

import os
import sys
import time

import numpy as np


def _pop_arg(name: str, default: str | None) -> str | None:
    for i, a in enumerate(sys.argv):
        if a == name:
            value = sys.argv[i + 1]
            del sys.argv[i : i + 2]
            return value
        if a.startswith(name + "="):
            del sys.argv[i]
            return a.split("=", 1)[1]
    return default


RECORD_DIR = _pop_arg("--record_dir", "outputs/videos")
RECORD_START = int(_pop_arg("--record_start", "0"))
os.makedirs(RECORD_DIR, exist_ok=True)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rollout  # noqa: E402  (starts Isaac Sim and parses the rollout arguments)

import cv2  # noqa: E402
import imageio.v2 as imageio  # noqa: E402

if rollout.args_cli.num_envs != 1:
    raise SystemExit("record_rollout.py supports --num_envs=1 only")

_state = {"writer": None, "path": None, "episode": RECORD_START - 1, "frames": 0, "text": "", "t0": 0.0}
FPS = rollout.args_cli.step_hz if rollout.args_cli.step_hz > 0 else 60


def _frame(policy_obs) -> np.ndarray:
    imgs = []
    for key in ("front", "wrist"):
        if key in policy_obs:
            img = policy_obs[key][0]
            img = img.detach().to("cpu").numpy() if hasattr(img, "detach") else np.asarray(img)
            if img.dtype != np.uint8:
                img = (np.clip(img, 0, 1) * 255).astype(np.uint8) if img.max() <= 1.0 else img.astype(np.uint8)
            imgs.append(img[..., :3])
    frame = np.ascontiguousarray(np.concatenate(imgs, axis=1))
    sec = _state["frames"] / FPS
    cv2.putText(frame, f"episode {_state['episode']}  t={sec:5.1f}s", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(frame, _state["text"][:110], (10, frame.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return frame


def _open(env):
    _state["episode"] += 1
    _state["frames"] = 0
    text = ""
    cfg = getattr(env, "cfg", None)
    if cfg is not None and hasattr(cfg, "task_text"):
        try:
            text = cfg.task_text(env, 0)
        except Exception:
            text = ""
    _state["text"] = text or ""
    base = os.path.join(RECORD_DIR, f"ep{_state['episode']:03d}")
    _state["path"] = base + ".recording.mp4"
    _state["writer"] = imageio.get_writer(_state["path"], fps=FPS, codec="libx264", quality=7, macro_block_size=1)
    _state["t0"] = time.time()


def _close(status: str):
    w = _state["writer"]
    if w is None:
        return
    w.close()
    final = os.path.join(RECORD_DIR, f"ep{_state['episode']:03d}_{status}.mp4")
    n = 1
    while os.path.exists(final):
        final = os.path.join(RECORD_DIR, f"ep{_state['episode']:03d}_{status}_{n}.mp4")
        n += 1
    os.replace(_state["path"], final)
    print(f"[record] episode {_state['episode']} {status}: {final} ({_state['frames']} frames)", flush=True)
    _state["writer"] = None


_orig_reset_round = rollout.reset_rollout_round


def _reset_round(env, episode_start: int):
    _close("aborted")
    obs, info = _orig_reset_round(env, episode_start + RECORD_START)
    _open(env)
    _state["writer"].append_data(_frame(obs["policy"]))
    _state["frames"] += 1
    return obs, info


rollout.reset_rollout_round = _reset_round

_orig_make = rollout.gym.make


def _make(*args, **kwargs):
    wrapped = _orig_make(*args, **kwargs)
    env = wrapped.unwrapped
    orig_step = env.step

    def step(actions):
        out = orig_step(actions)
        obs, _, terminated, truncated, _ = out
        if _state["writer"] is not None:
            if bool(terminated[0]) or bool(truncated[0]):
                # obs is already the auto-reset frame of the next episode: do not record it.
                _close("succeeded" if bool(terminated[0]) else "failed")
            else:
                _state["writer"].append_data(_frame(obs["policy"]))
                _state["frames"] += 1
        return out

    env.step = step
    return wrapped


rollout.gym.make = _make

if __name__ == "__main__":
    try:
        rollout.main()
    except Exception:
        import traceback

        traceback.print_exc()
        os._exit(1)
    finally:
        _close("aborted")
