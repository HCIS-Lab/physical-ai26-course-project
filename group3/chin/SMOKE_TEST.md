# Cup Stacking Smoke Test

2026-12-12 在 GlowsAI RTX 4090 上試跑 Franka 把藍杯疊到粉杯上的狀態機流程，並用 Wide 資料集確認 Ingest、Verify、Findings 和 Coverage Figures 的產出。環境與啟用方式見 [ENV_SETUP.md](ENV_SETUP.md)。

## 收集設定與結果

兩組各嘗試 10 次，使用 `--device cuda --enable_cameras --headless --record --use_lerobot_recorder`，只有通過各自狀態機成功檢查的示範會存為 LeRobot v3 episode。兩組收集指令均未指定 `--seed`。收集介面見 [Data Collection](../../docs/data_collection.md)。

| 設定 | Task ID | 嘗試 | 成功 | 失敗 | 狀態機收集成功率 | LeRobot `total_episodes` | 嘗試明細 |
|---|---|---:|---:|---:|---:|---:|---|
| Default | `HCIS-CupStacking-SingleArm-v0` | 10 | 9 | 1 | 90% | 9 | 第 7 次失敗 |
| Wide + Strict | `HCIS-CupStacking-SingleArm-Wide-v0` | 10 | 4 | 6 | 40% | 4 | 第 5、6、8、10 次成功 |

`smoke_all_final.log` 的 `[Data Usage]` 完整記錄兩組各 10 次結果，Wide 結果也與 `smoke_wide.log` 一致。兩組 Log 的成功筆數均與 Hugging Face 固定版本的 `meta/info.json` 一致，Wide 的 Ingest 和 Verify 也各讀到 4 筆。此處的成功率只衡量 **State Machine Data Collection**。訓練後的 **Policy Rollout Success Rate** 尚未量測。

Default 使用預設場景分布，存檔時要求兩杯 x、y 的偏移各在 5 cm 內。Wide 擴大杯位和燈光的隨機範圍，也調整物件名稱與顏色措辭的取樣權重。Strict 存檔要求 x、y 偏移各在 2 cm 內，且藍杯相對粉杯高度介於 8–10 cm。設定見 [場景配置](../../packages/simulator/src/simulator/tasks/cup_stacking/cup_stacking_env_cfg.py) 和 [State Machine](../../packages/simulator/src/simulator/datagen/state_machine/cup_stacking.py)。

## Hugging Face 上傳確認

2026-12-12 匿名讀取兩個 Hub API 回應，皆為公開且未 gated，檔案清單包含 LeRobot metadata、Parquet 資料和 MP4 影片。固定 commit 的 `meta/info.json` 可匿名讀取。上傳筆數已核對，完整資料與影片的可讀性仍待透過 visualizer 檢查。

| Dataset Repo ID | 可見性 | Commit SHA | 固定版本 metadata |
|---|---|---|---|
| [Olaf12321/cs_smoke_default](https://huggingface.co/datasets/Olaf12321/cs_smoke_default) | Public | `be845ca4156086f47dafb6de94d696c51ae05fac` | [Default `meta/info.json`](https://huggingface.co/datasets/Olaf12321/cs_smoke_default/resolve/be845ca4156086f47dafb6de94d696c51ae05fac/meta/info.json) |
| [Olaf12321/cs_smoke_wide](https://huggingface.co/datasets/Olaf12321/cs_smoke_wide) | Public | `cc2ba41ec9d560799bfd0bcc737ab129fc74c509` | [Wide `meta/info.json`](https://huggingface.co/datasets/Olaf12321/cs_smoke_wide/resolve/cc2ba41ec9d560799bfd0bcc737ab129fc74c509/meta/info.json) |

## Wide 資料驗證

當次在 General 環境用以下流程將 Wide 資料集匯入 `stores/cs_smoke_wide`，並檢查杯位與燈光兩個面向。

```bash
uv run python scripts/store.py ingest --dataset datasets/Olaf12321/cs_smoke_wide
uv run python scripts/store.py verify --store stores/cs_smoke_wide \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl
```

備份 store 內記錄的 Spec 來源 SHA-256 與目前 checkout 的 [Object Pose Spec](../../my_specs/cup_stacking/object_pose.ttl) 和 [Image Augmentation Spec](../../my_specs/cup_stacking/image_augmentation.ttl) 相符。Ingest 讀到 4 筆示範。Verify 產出兩份 Findings 與三張圖，兩個 Spec 的結果均為 `coverage spec NOT met`。

| 驗證對象 | 範圍 | 達到每格 4 筆門檻 | 網格 `VIOLATION` | 超出範圍 `WARNING` |
|---|---|---:|---:|---:|
| `blue_cup` 初始位置 | x 8.800–9.000 m、y 6.380–6.580 m | 0/9 格 | 9 | 1 |
| `pink_cup` 初始位置 | x 9.000–9.200 m、y 6.380–6.580 m | 0/9 格 | 9 | 2 |
| `rect_light` 燈光 | 強度 2500–8000、色溫 3000–6500 K | 0/9 格 | 9 | 2 |

每個驗證對象有 3×3 格，每格至少需 4 筆，因此每個對象至少需要 36 筆有效且適當分布的示範。超出該對象範圍的示範不計入其網格。Wide 只有 4 筆，樣本量已低於最低需求，應保留原有 Spec 門檻。這次只有對 `cs_smoke_wide` 執行 Ingest 和 Verify。

## Coverage Figures

以下為從 Windows 備份複製的原始 Wide Verify 輸出。

### 藍杯初始位置

![Wide 藍杯初始位置覆蓋率](smoke_test_results/object_pose__blue_cup.png)

### 粉杯初始位置

![Wide 粉杯初始位置覆蓋率](smoke_test_results/object_pose__pink_cup.png)

### 矩形燈強度與色溫

![Wide 矩形燈強度與色溫覆蓋率](smoke_test_results/image_augmentation__rect_light.png)

## 本機備份

WSL 中已確認 `/mnt/c/Users/user/Desktop/PhysicalAI_Backup/` 有以下 14 個檔案。此份紀錄引用 Log 和 Findings 的摘要，三張 PNG 放在本目錄的 `smoke_test_results/`。

| 備份子目錄 | 檔案 |
|---|---|
| `logs/` | `smoke_all_final.log`、`smoke_recovered.log`、`smoke_wide.log`、`smoke_wide_live.log`、`ingest_smoke_wide.log`、`verify_smoke_wide.log` |
| `cs_smoke_wide/` | `dataset.ttl` |
| `cs_smoke_wide/findings/` | `object_pose.ttl`、`image_augmentation.ttl` |
| `cs_smoke_wide/specs/` | `object_pose.ttl`、`image_augmentation.ttl` |
| `cs_smoke_wide/figures/` | `object_pose__blue_cup.png`、`object_pose__pink_cup.png`、`image_augmentation__rect_light.png` |

## 限制與後續實驗

- 每組只有 10 次嘗試。Wide 同時使用更廣的場景分布和更嚴格的存檔條件。杯位範圍、Strict 判定及其交互作用都可能影響結果，現有紀錄無法區分其影響。後續診斷可用同一組 seed 與起始場景搭配兩種判定，記錄失敗階段與最終杯位偏移和高度，並以較多嘗試比較預設與放寬分布。
- 兩組的總 wall-clock 耗時與逐次耗時均未另行記錄。VM 用量估算待 Baseline 取得實際計時後再更新。
- 下一個正式階段為 Phase C，先按組內流程以 Default Task 收集 `cup_stacking_iter1`，以 150 次嘗試作為規劃值。記錄嘗試數、成功數、`total_episodes` 和實際耗時，再用 LeRobot visualizer 檢查起訖畫面及兩台相機。接著保留相同 Spec 執行 Baseline Ingest 與 Verify，備份報告、Coverage Figures 和公開資料集 commit。參考 [WORKFLOW §4](../WORKFLOW.md#4-階段-c第-1-輪-baseline預設設定)。
