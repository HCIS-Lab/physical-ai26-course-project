"""DIAGNOSTIC -- NOT the graded evaluation. G10, 2026-12-13: development set (choose method/checkpoint here).

All definitions (positions, light bands, why) are in diag/_heldout_common.py.
"""

import sys
from pathlib import Path

import gymnasium as gym

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _heldout_common import DevWideEnvCfg  # noqa: E402

TASK_ID = "Diag-ToyBlocks-DevWide-v0"
gym.register(
    id=TASK_ID,
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={"env_cfg_entry_point": f"{__name__}:DevWideEnvCfg"},
)
