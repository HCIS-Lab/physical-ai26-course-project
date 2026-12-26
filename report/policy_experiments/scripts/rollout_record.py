"""Run scripts/rollout.py unchanged, but also save one video and one action log per episode.

  source scripts/sim_env.sh
  python outputs/rollout_record.py --record_dir outputs/videos/E7_raw --label "E7 GR00T" [--groot_fix avg8+line] \
      -- --task=eval/cup_stacking_eval.py --policy_type=lerobot-groot --policy_checkpoint_path=... \
         --device=cuda --enable_cameras --headless --eval_rounds=8 --seed=42

Everything after "--" goes to rollout.py as is. The video shows the two policy cameras side by side, a header
(label, episode, sim time, instruction, gripper command) and a "jitter meter": the back-and-forth of the commanded
arm joints (mean |2nd difference| per step, deg), with the demos' and ACT's typical levels as dashed lines. Files are renamed
with the episode result when rollout.py logs it: ep003_failed.mp4 / ep003_failed.npz.
--groot_fix applies outputs/groot_smoothing.py (analysis only; the policy files are not changed).
--gripper_filter "3,30" debounces the gripper command (outputs/gripper_filter.py); the header then also shows the
policy's own command when the two differ, and the .npz keeps it as raw_grip.
--video_eps N writes videos only for the first N episodes; the .npz action log is written for every episode.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--record_dir", required=True)
ap.add_argument("--label", default="")
ap.add_argument("--groot_fix", default="")
ap.add_argument("--gripper_filter", default="")
ap.add_argument("--video_eps", type=int, default=-1)
ap.add_argument("--fps", type=int, default=60)
if "--" not in sys.argv:
    sys.exit("put rollout.py arguments after --")
cut = sys.argv.index("--")
own = ap.parse_args(sys.argv[1:cut])
sys.argv = [str(ROOT / "scripts/rollout.py")] + sys.argv[cut + 1:]

spec = importlib.util.spec_from_file_location("rollout_mod", ROOT / "scripts/rollout.py")
ro = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ro)  # parses args and starts Isaac Sim; main() is not run on import

import cv2  # noqa: E402
import imageio.v2 as imageio  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(ROOT / "outputs"))
import groot_smoothing  # noqa: E402

groot_smoothing.apply(own.groot_fix)
from gripper_filter import GripperFilter  # noqa: E402

gfilter = GripperFilter(own.gripper_filter) if own.gripper_filter else None
if gfilter is not None:
    print(f"[gripper_filter] close after {gfilter.close_n} steps, open after {gfilter.open_n} steps", flush=True)

OUT = Path(own.record_dir)
OUT.mkdir(parents=True, exist_ok=True)
DEMO_D2, ACT_D2, TOP = 0.02, 0.07, 1.5  # mean |2nd difference| of commanded arm joints, deg: demos, ACT; panel top
W, HDR, PLOT = 1280, 64, 136


class Recorder:
    def __init__(self):
        self.ep = 0
        self.writer = None
        self.started = False
        self.video = True
        self.actions, self.joints, self.raw_grip = [], [], []
        self.task = ""
        self.cam_names = ["", ""]

    def start(self):
        self.finish(None)
        self.started = True
        self.video = own.video_eps < 0 or self.ep < own.video_eps
        self.path = OUT / f"ep{self.ep:03d}.mp4"
        self.writer = imageio.get_writer(self.path, fps=own.fps, codec="libx264",
                                         quality=7, macro_block_size=8, pixelformat="yuv420p") if self.video else None
        self.actions, self.joints, self.raw_grip = [], [], []

    def frame(self, cams, joint_pos, action, task, raw_grip=None):
        if not self.started:
            self.start()
        self.actions.append(action)
        self.joints.append(joint_pos)
        self.raw_grip.append(action[7] if raw_grip is None else raw_grip)
        self.task = task
        if not self.video:
            return
        imgs = [cv2.resize(c, (640, 480)) for c in cams[:2]]
        for img, name in zip(imgs, self.cam_names):
            cv2.putText(img, name, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.putText(img, name, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (20, 20, 20), 1, cv2.LINE_AA)
        top = np.hstack(imgs)
        hdr = np.full((HDR, W, 3), 245, np.uint8)
        t = (len(self.actions) - 1) / 60.0
        grip = "CLOSE" if action[7] < 0 else "open"
        if raw_grip is not None and (raw_grip < 0) != (action[7] < 0):
            grip += f" (policy: {'CLOSE' if raw_grip < 0 else 'open'})"
        cv2.putText(hdr, f"{own.label}   episode {self.ep}   t = {t:5.2f} s   gripper cmd: {grip}", (12, 26),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 20, 20), 2, cv2.LINE_AA)
        cv2.putText(hdr, str(task)[:110], (12, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (70, 70, 70), 1, cv2.LINE_AA)
        plot = np.full((PLOT, W, 3), 255, np.uint8)
        a = np.degrees(np.array(self.actions)[:, :7])
        d = np.abs(np.diff(a, 2, axis=0)).mean(1) if len(a) > 2 else np.zeros(1)
        win = d[-360:]  # last 6 s
        y = lambda v: int(PLOT - 14 - min(v, TOP) / TOP * (PLOT - 40))  # noqa: E731
        for ref, col in ((DEMO_D2, (150, 150, 150)), (ACT_D2, (120, 170, 120))):
            for x0 in range(12, W - 12, 24):
                cv2.line(plot, (x0, y(ref)), (x0 + 12, y(ref)), col, 1)
        if len(win) > 1:
            xs = np.linspace(12, W - 12, 360)[-len(win):]
            pts = np.stack([xs, [y(v) for v in win]], 1).astype(np.int32)
            cv2.polylines(plot, [pts], False, (40, 90, 200), 2, cv2.LINE_AA)
        cv2.putText(plot, f"jitter meter (last 6 s): back-and-forth of the commanded arm joints = |2nd difference| per step, "
                    f"now {win[-1]:.2f} deg", (12, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.47, (40, 40, 40), 1, cv2.LINE_AA)
        cv2.putText(plot, f"gray dashed = demos {DEMO_D2} deg   green dashed = ACT ~{ACT_D2} deg   top = {TOP} deg",
                    (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (90, 90, 90), 1, cv2.LINE_AA)
        self.writer.append_data(np.vstack([hdr, top, plot]))

    def finish(self, status):
        if not self.started:
            return
        self.started = False
        tag = f"ep{self.ep:03d}_{status}" if status else f"ep{self.ep:03d}_unfinished"
        if self.writer is not None:
            self.writer.close()
            self.writer = None
            self.path.rename(OUT / f"{tag}.mp4")
        np.savez(OUT / f"{tag}.npz", action=np.array(self.actions, np.float32), joint_pos=np.array(self.joints, np.float32),
                 raw_grip=np.array(self.raw_grip, np.float32), task=str(self.task))
        print(f"[record] saved {OUT / tag} ({len(self.actions)} steps{', with video' if self.video else ''})", flush=True)
        self.ep += 1


rec = Recorder()
Policy = ro.LeRobotSyncPolicy
_orig_get_action = Policy.get_action


def get_action(self, observation_dict):
    raw = _orig_get_action(self, observation_dict)
    actions = gfilter(raw) if gfilter is not None else raw
    cams = [observation_dict[k][0].cpu().numpy().astype(np.uint8) for k in self.camera_keys]
    rec.cam_names = [f"{k} camera" for k in self.camera_keys]
    task = observation_dict["task_description"]
    task = task[0] if isinstance(task, list) else task
    rec.frame(cams, observation_dict["joint_pos"][0].cpu().numpy(), actions[0].cpu().numpy(), task,
              raw_grip=float(raw[0, 7]) if gfilter is not None else None)
    return actions


Policy.get_action = get_action
_orig_write = ro.RolloutLogWriter.write_episode


def write_episode(self, episode_index, status, *args, **kwargs):
    _orig_write(self, episode_index, status, *args, **kwargs)
    rec.finish(status)
    rec.ep = episode_index + 1
    if gfilter is not None:
        gfilter.reset()


ro.RolloutLogWriter.write_episode = write_episode

try:
    ro.main()  # closes Isaac Sim itself at the end; every episode's files are saved before that
except Exception:
    import os
    import traceback

    traceback.print_exc()
    rec.finish(None)
    os._exit(1)
