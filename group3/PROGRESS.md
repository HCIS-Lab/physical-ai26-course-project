# Group 3 進度總表

全組共用。每做完一件事就加一行，記得附上連結、程式版本和用掉的點數。操作步驟看 [WORKFLOW.md](WORKFLOW.md)。

標示「待補」的欄位請負責的人填上。整理日期：2026-12-19。

## 目前狀態

| 輪次 | 錄資料 | 驗證 | 訓練 | 評估 | 比較 |
|---|---|---|---|---|---|
| 第 1 輪（預設設定） | 完成，112 筆 | 完成，未達標（7/27 格） | 完成，40k 步 | 完成，最高 8%，**需用新版程式重跑** | 完成，重跑評估後要更新 |
| 第 2 輪（Wide + 嚴格存檔 + 動作修正） | 完成，A+B 批合併共 402 筆 | 完成，達標（27/27 格） | 完成，100k 步（Diffusion Policy） | 完成（`num_envs=1`），最高 **70.0%（35/50，`080000`）** | 完成（`080000` 50/50 覆蓋內，35/50 成功） |

## 工作紀錄

| 日期 | 誰 | 做了什麼 | 結果與連結 | 程式版本 | 點數 |
|---|---|---|---|---|---|
| 12/11 | Raymond | 新增 Wide 收集設定、嚴格存檔條件、涵蓋率標準、組內流程文件 | [WORKFLOW.md](WORKFLOW.md)、[my_specs](../my_specs) | `f3b85d9`–`1cb33ba` | 0 |
| 12/12 | Chin | 環境建置、小測試 | 預設 9/10、Wide + 嚴格 4/10 | 待補 | 與下一行合計 3.02 |
| 12/12 | Chin | 第 1 輪錄資料、上傳、驗證 | 150 次存下 112 筆：[cup_stacking_iter1](https://huggingface.co/datasets/Olaf12321/cup_stacking_iter1/tree/5a45622ac80d8185df197bc1499776ea9dde9eca) | `1cb33ba` | 見上一行 |
| 12/14 上傳 | 梁宛琪 | 第 1 輪訓練（Diffusion Policy，40k 步，batch 32） | [4 個 checkpoint](https://huggingface.co/Liang0126/cup-stacking-dp-iter1/tree/ba11d6ea63f9b3b1869df5d945f6ce331de3b880)、[W&B](https://wandb.ai/pai-group3/physical-ai26-course-project-group3/runs/hafx4drq) | `1cb33ba` | 待補 |
| 12/15 | Ksara9889（GitHub 帳號） | 把課程的修正合併進 `main` | 見下方「待處理」第 1 點 | `b91afbe` | 0 |
| 12/15 | 梁宛琪 | 第 1 輪評估，4 個 checkpoint 各 50 回合，seed 42 | [評估紀錄](https://huggingface.co/Liang0126/cup-stacking-dp-iter1/tree/8eaafdd9839b1bd135684eb0182d4aacc2c36c0f/documentation/rollout)、[說明](https://huggingface.co/Liang0126/cup-stacking-dp-iter1/blob/main/documentation/C5_Stage1_Validation_Results.md) | 修正前的舊版（本人已確認） | 0（本機 RTX 4090，待本人確認） |
| 12/16 | 陳世諺 | 第 1 輪驗證整理與比較分析 | [分析報告](https://huggingface.co/datasets/stevenchen0405/cup-stacking-c6-iter1) | 待補 | 0（本機執行） |
| 12/16 | Raymond | 修正嚴格版狀態機的動作時間和放下高度 | 同一批 96 個起始位置，成功 49 → 91 | `a68e8fb` | 與下一行合計約 3.3（依時間估算，待確認） |
| 12/16 | Raymond | 第 2 輪 A 批錄資料、合併、驗證、上傳 | 225 次存下 195 筆：[cup_stacking_iter2a](https://huggingface.co/datasets/Raymond0330/cup_stacking_iter2a/tree/e94c68b6646e26c0692e094e789a263d1bcb1e87) | `a68e8fb` | 見上一行 |
| 12/17–12/18 | 劉哲立 | 第 2 輪合併資料集（402 筆）驗證與訓練（Diffusion Policy，100k 步，batch 32，seed 42） | [verify 27/27 達標](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/logs/verify_iter2.log)、[5 個 checkpoint 與報告](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/tree/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8)、[W&B（`6y87r9bc`，11h 23m 39s，loss 0.001）](https://wandb.ai/pai-group3/physical-ai26-course-project-group3/runs/6y87r9bc) | `c8dd99a` | 0 |
| 12/18–12/19 | 劉哲立 | 第 2 輪評估（5 個 checkpoint 各 50 回合，seed 42；發現 `num_envs=4` 集中 `env_0` 偏差後改以 `num_envs=1` 完整重跑）與最佳組 `store.py compare` | 最高 **70.0%（35/50，`080000`）**，覆蓋內 50/50；[完整報告與紀錄](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/README.md) | `c8dd99a` | 0 |

Chin 的詳細紀錄目前在 [`chin-experiments` 分支](https://github.com/Ksara9889/physical-ai26-course-project-group3/tree/chin-experiments/group3/chin)，還沒合併進 `main`。

## 第 1 輪數據

### 資料涵蓋率（每格至少 4 筆）

| 項目 | 達標格數 |
|---|---|
| 藍杯位置 | 4/9 |
| 粉杯位置 | 1/9 |
| 燈光 | 2/9 |
| 合計 | 7/27（25.93%） |

### 成功率（舊版程式，重跑後更新）

| Checkpoint | 舊版程式 | 新版程式重跑 |
|---|---|---|
| 010000 | 1/50（2%） | 待補 |
| 020000 | 4/50（8%） | 待補 |
| 030000 | 2/50（4%） | 待補 |
| 040000 | 2/50（4%） | 待補 |

四組合計，藍杯在涵蓋範圍內成功 9/85，範圍外 0/115。

### 實測時間（RTX 4090）

| 工作 | 時間 | 約用點數（每小時 0.49） |
|---|---|---|
| 錄資料，每次嘗試 | 約 46 秒（150 次共 115 分 38 秒） | 150 次約 0.9 |
| 訓練 40k 步 | 約 4.3 小時（由 W&B 每步時間推算） | 約 2.1 |
| 評估 50 回合 | 約 1.5 小時（由紀錄檔時間推算） | 約 0.7 |

## 第 2 輪數據（A 批）

資料集：[Raymond0330/cup_stacking_iter2a](https://huggingface.co/datasets/Raymond0330/cup_stacking_iter2a)

### 基本資訊

| 項目 | 內容 |
|---|---|
| 筆數 | 195 筆（嘗試 225 次，成功率 86.7%） |
| 長度 | 每筆 775 格（約 12.9 秒），共 151,125 格（約 42 分鐘） |
| 大小與格式 | 約 1.67 GB，LeRobot v3.0 |
| 畫面 | 前方與手腕相機，640×480，60 FPS |
| 收集方式 | 狀態機自動錄製 100%，沒有遙控操作 |
| 任務 | `HCIS-CupStacking-SingleArm-Wide-v0` |
| 指令文字 | 「blue cup」103 筆、「blue object」92 筆 |
| 機器與時間 | L40S（TW-04），三個程式同時錄，約 1 小時 17 分 |

| Seed | 嘗試 | 存下 |
|---|---|---|
| 101 | 75 | 62 |
| 102 | 75 | 66 |
| 103 | 75 | 67 |

### 起始條件的範圍

| 項目 | 實際錄到 | 評估範圍 |
|---|---|---|
| 藍杯 x / y（m） | 8.785–9.024 / 6.364–6.603 | 8.80–9.00 / 6.38–6.58 |
| 粉杯 x / y（m） | 8.985–9.223 / 6.367–6.603 | 9.00–9.20 / 6.38–6.58 |
| 燈光亮度 | 2025–8433 | 2500–8000 |
| 色溫（K） | 2810–6796 | 3000–6500 |

### 資料涵蓋率（每格至少 4 筆）

| 項目 | 第 1 輪 | 第 2 輪 A 批 | A 批最少的一格 |
|---|---|---|---|
| 藍杯位置 | 4/9 | 9/9 | 11 筆 |
| 粉杯位置 | 1/9 | 9/9 | 6 筆 |
| 燈光 | 2/9 | 9/9 | 10 筆 |
| 合計 | 7/27（25.93%） | 27/27（100%） | |

品質檢查：195 筆最後都疊好，x、y 誤差都在 1.3 cm 以內（標準 2 cm）；起始位置沒有重複；合併後抽查 180 個時間點，影像和動作都與原檔一致。

### 動作修正（`a68e8fb`）

原本的動作時間太短，杯子放遠時手臂還沒到位就夾取或放下；放下的目標高度也太低，時間拉長後會把藍杯擠掉。只改了第 2 輪用的嚴格版狀態機，第 1 輪的預設任務不變。

| 同一批 96 個起始位置（seed 7，模擬測試） | 修正前 | 修正後 |
|---|---|---|
| 成功 | 49/96（51%） | 91/96（95%） |
| 藍杯左上角那格 | 0/8 | 8/8 |

### 與第 1 輪的差異

起始位置和燈光範圍變大、存檔標準變嚴、動作修正、筆數變多。四項同時改變，所以報告只能說明整體效果，不能把進步歸因於其中一項。

### B 批要用的設定

| 項目 | 設定 |
|---|---|
| 要跟 A 批一樣 | `main` 包含 `a68e8fb`、任務 `HCIS-CupStacking-SingleArm-Wide-v0`、其他設定不改 |
| 要跟 A 批不同 | `--seed` 201、202、203，各 `--num_demos 75`；資料集名稱 `cup_stacking_iter2b_p1`、`_p2`、`_p3` |

## 第 2 輪合併訓練與評估結果（完整版 402 筆）

- **資料集**：[Raymond0330/cup_stacking_iter2](https://huggingface.co/datasets/Raymond0330/cup_stacking_iter2/tree/807daaba2547110d732870ba279e9cc955392179)（402 筆 / 311,550 格）
- **模型與報告倉庫（Public）**：[ksaraaaaa/cup-stacking-dp-iter2](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/tree/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8)（Commit `8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8`，含 5 組 `pretrained_model/`、`logs/`、`outputs/rollout/`、`stores/cup_stacking_iter2/` 與完整 [README.md](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/README.md)）
- **W&B 訓練紀錄**：[`pai-group3/physical-ai26-course-project-group3/runs/6y87r9bc`](https://wandb.ai/pai-group3/physical-ai26-course-project-group3/runs/6y87r9bc)

### 驗證與訓練摘要

| 項目 | 結果 |
|---|---|
| `store.py verify` | `blue_cup` 9/9、`pink_cup` 9/9、`rect_light` 9/9 → **27/27（100% spec met）** |
| 訓練設定 | `diffusion`、`batch_size=32`、`steps=100000`、`save_freq=20000`、`seed=42`、`use_amp=false` |
| 總訓練時間 | **11h 23m 39s** |
| Loss 趨勢 | step 200 `0.638` → 1k `0.035` → 10k `0.010` → 20k `0.006` → 40k `0.004` → 60k `0.002` → 80k `0.001` → 100k `0.001`（epoch 10.27） |

### Rollout 成功率（50 回合，seed 42）

初版使用 `--num_envs=4` 評估時，發現成功案例高度集中在 `env_0`（`episode % 4 == 0`），其餘 `env_1–env_3` 異常偏低（例如 `040000` 的 `env_0` 為 10/13、`env_1–3` 合計僅 1/37），因此改以 `--num_envs=1` 完整重跑 5 組作為正式基準：

| Checkpoint | `num_envs=1`（正式基準） | `num_envs=4`（舊對照） | `num_envs=1` 紀錄檔 |
|---|---|---|---|
| `020000` | 0/50（0.0%） | 2/50（4.0%） | [20261218-232920.jsonl](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/outputs/rollout/20261218-232920.jsonl) |
| `040000` | 24/50（48.0%） | 11/50（22.0%） | [20261218-194926.jsonl](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/outputs/rollout/20261218-194926.jsonl) |
| `060000` | 25/50（50.0%） | 6/50（12.0%） | [20261219-005822.jsonl](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/outputs/rollout/20261219-005822.jsonl) |
| **`080000`** | **35/50（70.0%）** | 11/50（22.0%） | [20261218-210227.jsonl](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/outputs/rollout/20261218-210227.jsonl) |
| `100000` | 29/50（58.0%） | 9/50（18.0%） | [20261218-220722.jsonl](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/outputs/rollout/20261218-220722.jsonl) |

### 最佳組（`080000`，`num_envs=1`）`store.py compare` 結果

- 覆蓋內（In-Distribution，同時滿足 `object_pose` 與 `image_augmentation`）：**50/50（100%）**，成功 **35/50（70.0%）**
- 覆蓋外（Outside）：**0/0**
- 結論：`RESULT: the dataset covers every rollout run on every axis`（[compare log](https://huggingface.co/ksaraaaaa/cup-stacking-dp-iter2/blob/8867d5a6dd51dbc4a2eeea5e8ce4c393424216c8/logs/compare_dp_iter2_best_env1.log)）

## 待處理

1. **用最新的 `main`（並使用 `--num_envs=1`）重跑第 1 輪評估**。四組都用 seed 42，起始條件卻從第一次成功之後開始不同，符合修正前程式的行為。舊版評估時的手臂阻尼是 4、夾爪是 100，錄資料時都是 10，所以目前的成功率可能不準。資料和模型不用重做。
2. **補齊第 2 輪 B 批錄製細節紀錄**（B 批已合併進 `Raymond0330/cup_stacking_iter2` 並完成訓練與評估，相關錄製點數與基本資訊待負責組員補上）。
3. **補上完整的評估 log**。報告提到的 `C4_local_artifacts/` 和 `robot-inference-src/` 還在組員電腦裡。
4. **補上訓練的點數**，並確認 GlowsAI 目前餘額。
