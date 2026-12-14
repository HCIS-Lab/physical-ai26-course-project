# G10 public resources (report section 7)

Spec section 4.5 asks us to record the commit hash of every dataset and checkpoint we report.
Uploaded with `tools/upload_hf.py`; each dataset also carries the `v3.0` tag LeRobot needs.

## Datasets (Hugging Face, public)

| Dataset | Link | Commit (= `v3.0` tag) | Episodes / frames | Collected with |
|---|---|---|---|---|
| toy_v1 | https://huggingface.co/datasets/ethan0912/G10_toy_v1 | `50b2d4a90c88` | 54 / 130,950 | `HCIS-ToyBlocksCollection-SingleArm-v0` (course default randomization), state machine |
| toy_aligned_v1 | https://huggingface.co/datasets/ethan0912/G10_toy_aligned_v1 | `f4d1ac1f6ec5` | 60 / 145,500 | `HCIS-ToyBlocksCollection-SingleArm-EvalAligned-v0` (randomization copied from the graded eval), state machine |
| toy_merged_v2 | https://huggingface.co/datasets/ethan0912/G10_toy_merged_v2 | `077d8ea226b8` | 114 / 276,450 | toy_v1 (episodes 0-53) + toy_aligned_v1 (54-113), merged with `tools/merge_toy_datasets.py`, checked with `tools/verify_merged_dataset.py` |

Verified 2026-12-12: all three are public and `LeRobotDatasetMetadata("ethan0912/<name>")` loads them
from the Hub with the episode/frame counts above and both cameras (wrist, front).

## Checkpoint (best final performance)

To be uploaded once the remaining evaluations finish.

## Code

GitHub fork: https://github.com/godfathern/physical-ai26-course-project
