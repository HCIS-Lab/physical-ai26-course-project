# Group 3 — Cup Stacking 執行流程（組內文件）

> 任務：`HCIS-CupStacking-SingleArm-v0`，用 Franka 手臂把藍杯疊到粉杯上（Entry Level）
> 簡報：2026-12-23 12:20（暫定），英文、最多 15 分鐘
> 報告：英文 PDF、最多 15 頁，章節順序固定（見最後一節）
> 規格全文：課程 PDF `Course_Project_Robot_Learning_from_Evaluation_Feedback.pdf`；repo 內各步驟的細節在 `docs/`

---

## 0. 先讀這段：我們要證明什麼

評分重點不是成功率多高，而是**用證據驅動的改進**：

1. 第 1 輪用課程預設的收集設定 → 評估失敗率高
2. 用 `compare` 證明：失敗集中在「資料沒涵蓋」的杯子位置與燈光
3. 第 2 輪放寬收集範圍、修正存檔條件 → 驗證通過、成功率上升

為什麼第 1 輪一定會有 gap：

| 因子 | 預設收集設定 | 評估設定 `eval/cup_stacking_eval.py` |
|---|---|---|
| 藍杯位置 | (8.95, 6.52) ±5 cm | (8.90, 6.48) ±10 cm |
| 粉杯位置 | (9.07, 6.43) 只在 3×3 cm 內 | (9.10, 6.48) ±10 cm |
| 燈光強度 / 色溫 | 4500–5500 / 5300–5900 K | 2500–8000 / 3000–6500 K |
| 狀態機存檔條件 | xy ±5 cm、不看高度 | xy ±2 cm、高 8–10 cm |

我們已經加好的東西（commit `f3b85d9`）：

| 項目 | 位置 |
|---|---|
| 第 2 輪用的放寬設定，task ID `HCIS-CupStacking-SingleArm-Wide-v0` | `packages/simulator/src/simulator/tasks/cup_stacking/` |
| 只存「符合評估成功條件」示範的狀態機 | `packages/simulator/src/simulator/datagen/state_machine/cup_stacking.py`（`CupStackingStrictStateMachine`） |
| 填好的 spec（物體位置、燈光兩軸）與理由 | `my_specs/` |

原本的 task ID 行為完全沒變，第 1 輪直接用它。

---

## 1. 共用帳號與命名規則（大家都要照做）

### 1.1 GlowsAI（全組共用 50 credits ≈ RTX 4090 約 100 小時）

- 登入：<https://platform.glows.ai/team/login>（網址要有 `/team`）
- **同一時間只開一台**，開機前在群組說一聲，避免重複燒錢
- **用完立刻 Release**。我們的 Storage 是 0 GB，Release 後機器上的東西全部消失
- 開機設定：GPU 選 RTX 4090 → Type 選 Virtual Machine → 映像檔選 **Isaac Sim 5.1.0 Isaac Lab 2.3.2**（`img-nlb95mqg`）
- 開關機請登記在第 7 節的使用紀錄

### 1.2 Hugging Face：各自帳號、一律公開

- 不建組織。每個人用**自己的** token 登入（`hf auth login`），上傳到自己的帳號：
  ```bash
  export HF_USER=<你的 HF 帳號>   # 每開一個新 terminal 都要設定
  ```
- **上傳的資料集與模型一律設成 public**，上傳後到 HF 網頁確認一次（報告第 7 節要求公開連結）
- **每次上傳完，把連結和 commit hash 記到第 7 節的使用紀錄**，不然寫報告時會找不到
- 要用別人收的資料集或模型時，直接寫對方的帳號（公開的 repo 不用權限就能下載）：
  ```bash
  --dataset.repo_id=<對方的 HF 帳號>/cup_stacking_iter1
  hf download <對方的 HF 帳號>/dp_iter1 --repo-type model --local-dir checkpoints/dp_iter1
  ```
- 只有擁有者能更新自己的 repo：要對別人的資料集補資料，就下載後用自己的帳號另存一個新名稱（例如 `cup_stacking_iter2b`）

### 1.3 Weights & Biases：用團隊（Team）

- Team 已建立：**`pai-group3`**（<https://wandb.ai/pai-group3>）
- 加入方式：先到 wandb.ai 註冊帳號（建議用學校信箱），把 W&B username 或註冊 email 給 Raymond，收到邀請信後按接受
- 每個人用**自己的** API key 登入（`wandb login`），訓練時指定團隊與專案，所有 run 都會集中在同一個專案頁：
  ```bash
  --wandb.enable=true --wandb.entity=pai-group3 --wandb.project=cup-stacking
  ```
- 還沒加入 team 的人用上面的參數會上傳失敗；可以先拿掉 `--wandb.entity=pai-group3`，run 會傳到自己的個人帳號
- **不要把任何 token 或 API key 寫進 repo 或貼在群組公開處**

### 1.4 命名規則

| 東西 | 格式 | 例子 |
|---|---|---|
| 資料集 | `cup_stacking_iter<N>` | `cup_stacking_iter1` |
| 訓練 job / 模型 | `<policy>_iter<N>[_備註]` | `dp_iter1`、`dp_iter2_bs16` |
| 驗證庫 | 自動產生為 `stores/<資料集名>` | `stores/cup_stacking_iter1` |
| W&B run | 與 job 同名 | `dp_iter2` |

---

## 2. 階段 A：開機與環境（每次開新機器都要做）

### A1. 連線

GlowsAI → Instances → 狀態 Running → Access 分頁複製 SSH 指令，在自己電腦的 PowerShell 執行：

```powershell
ssh -p <port> glows@tw-0X.access.glows.ai
```

### A2. 安裝

```bash
conda deactivate          # 機器預設啟用 env_isaaclab，一定要先關掉
git clone https://github.com/Ksara9889/physical-ai26-course-project-group3.git
cd physical-ai26-course-project-group3
make install-gen          # 訓練 / 驗證環境 .venv
make install-sim          # 模擬器環境 .venv-sim（下載約 20GB，會很久）
```

### A3. 登入

```bash
make launch-gen           # 進入 (general) 環境
hf auth login
wandb login
export HF_USER=<你的 HF 帳號>
```

### A4. 一律在 tmux 裡工作

```bash
tmux new -s work          # SSH 斷線後重連：tmux attach -t work
```

訓練、收資料都很久，沒用 tmux 的話 SSH 一斷就白跑了。

### 兩個環境

| 環境 | 進入指令 | 用來做 |
|---|---|---|
| `(simulator)` | `make launch-sim` | 收資料、rollout 評估 |
| `(general)` | `make launch-gen` | 訓練、資料驗證 |

---

## 3. 階段 B：第 0 輪冒煙測試（約 2 小時，只做一次）

目的：確認整條流程能跑，並**實測速度**，用來修正後面的筆數與時程。

```bash
make launch-sim
python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-v0 --num_demos 10 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id ${HF_USER}/cs_smoke_default

python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-Wide-v0 --num_demos 10 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id ${HF_USER}/cs_smoke_wide
```

在第 7 節記下：

- 每次嘗試花幾秒
- 兩種設定各成功幾次（10 次中）
- Wide 版成功率如果很低，開 VNC、拿掉 `--headless` 看狀態機在哪個階段失敗

試跑驗證（只有 10 筆，出現一堆 VIOLATION 是正常的）：

```bash
make launch-gen
uv run python scripts/store.py ingest --dataset datasets/${HF_USER}/cs_smoke_wide
uv run python scripts/store.py verify --store stores/cs_smoke_wide \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl
```

---

## 4. 階段 C：第 1 輪 Baseline（預設設定）

### C1. 收資料

```bash
make launch-sim
python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-v0 --num_demos 150 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id ${HF_USER}/cup_stacking_iter1
```

- `--num_demos` 是**嘗試次數**，只有成功的才會存，實際筆數會比較少
- 停止一律用 **Ctrl+C**，**不要 `kill -9`**，會讓資料集壞掉
- 中斷後要接著收：同一個指令加 `--resume`

### C2. 檢查並上傳

```bash
hf upload ${HF_USER}/cup_stacking_iter1 datasets/${HF_USER}/cup_stacking_iter1 --repo-type dataset
```

用 LeRobot dataset visualizer 開這個資料集，確認：第一幀是剛 reset 的場景、最後一幀杯子已經疊好、兩台相機畫面正確。**截圖存起來（報告第 2 節）**。

### C3. 驗證資料

```bash
make launch-gen
uv run python scripts/store.py ingest --dataset datasets/${HF_USER}/cup_stacking_iter1
uv run python scripts/store.py verify --store stores/cup_stacking_iter1 \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl
```

預期粉杯位置與燈光大量 VIOLATION。**把 `stores/cup_stacking_iter1/figures/` 的覆蓋率圖存起來（報告第 4 節）**。

### C4. 訓練（tmux 裡跑）

```bash
lerobot-train \
  --dataset.repo_id=${HF_USER}/cup_stacking_iter1 \
  --dataset.root=datasets/${HF_USER}/cup_stacking_iter1 \
  --policy.type=diffusion --policy.device=cuda \
  --batch_size=32 --steps=40000 --save_freq=10000 \
  --output_dir=outputs/train/dp_iter1 --job_name=dp_iter1 \
  --wandb.enable=true --wandb.entity=pai-group3 --wandb.project=cup-stacking \
  --policy.repo_id=${HF_USER}/dp_iter1
```

- 在 W&B 看 loss 是否下降，**截圖（報告第 3、4 節）**
- 顯示記憶體不足（OOM）就把 `--batch_size` 改成 16
- 每 10k 步存一次 checkpoint，時間不夠可以先用中間的 checkpoint 評估
- `--output_dir` 不能已經存在，重訓要換名字

### C5. 評估

```bash
make launch-sim
python scripts/rollout.py --task=eval/cup_stacking_eval.py --policy_type=lerobot-diffusion \
  --policy_checkpoint_path=outputs/train/dp_iter1/checkpoints/last/pretrained_model \
  --device=cuda --enable_cameras --headless --eval_rounds=50 --seed=42
```

- **每一輪都固定 `--seed=42` 和 `--eval_rounds=50`**，才是在同樣的 50 回合上比較
- 會印出成功率，並寫出 `outputs/rollout/<時間>.jsonl`
- 另外拿掉 `--headless`、開 VNC 看幾個回合，**截圖成功與失敗的例子（報告第 4 節）**

### C6. Compare

```bash
make launch-gen
uv run python scripts/store.py compare --store stores/cup_stacking_iter1 \
  --spec my_specs/cup_stacking/object_pose.ttl my_specs/cup_stacking/image_augmentation.ttl \
  --rollout-log outputs/rollout/<時間>.jsonl
```

預期：資料有涵蓋的回合成功率高，沒涵蓋的大多失敗；報告會提示該補收的格子。**這是第 2 輪改什麼的證據，整份輸出要存起來。**

---

## 5. 階段 D：第 2 輪（放寬設定 + 嚴格存檔）

```bash
make launch-sim
python scripts/datagen/generate.py --task HCIS-CupStacking-SingleArm-Wide-v0 --num_demos 400 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id ${HF_USER}/cup_stacking_iter2
```

- 目標存下 200 筆以上。嚴格條件會淘汰較多嘗試，`--num_demos` 依第 0 輪實測的成功率調整
- 之後重複 C2–C6，把 `iter1` 全換成 `iter2`
- verify 應全部是 **RESULT: met**；還有 VIOLATION 就用 `--resume` 補收，再重新 ingest + verify
- 預期成功率明顯高於第 1 輪

## 6. 階段 E：第 3 輪（選做，看時間與 credit）

二選一：

- 針對第 2 輪 compare 仍失敗的格子再補收一批（第二次證據驅動改進）
- 用第 2 輪資料訓練 ACT 對照：`--policy.type=act --policy.chunk_size=100 --policy.n_action_steps=100`，rollout 時用 `--policy_type=lerobot-act`

---

## 7. 每次收工前的檢查清單

```bash
git pull origin main && git add <改過的檔案> && git commit -m "..." && git push origin main
hf upload ${HF_USER}/<資料集或模型> <本機路徑> --repo-type dataset   # 模型用 --repo-type model
```

- [ ] 程式碼已 push
- [ ] 資料集 / checkpoint 已上傳 HF
- [ ] rollout log、compare 輸出、截圖已存到組內雲端
- [ ] **GlowsAI 已 Release**
- [ ] 已在下表登記

### 使用紀錄（請大家自己填）

| 日期 | 誰 | 開機 → Release 時間 | 做了什麼 | 產出（HF 連結 + commit hash / 成功率） |
|---|---|---|---|---|
| | | | | |

### 實測數據（第 0 輪後填）

| 項目 | 數值 |
|---|---|
| 每次收集嘗試秒數 | |
| 預設設定成功率（狀態機） | |
| Wide 設定成功率（嚴格存檔） | |
| 訓練 1k steps 秒數 | |
| rollout 50 回合總時間 | |

---

## 8. 分工（6 人，請在群組確認後填名字）

| 角色 | 負責 | 報告章節 | 成員 |
|---|---|---|---|
| ① GlowsAI 與環境 | 開關機、安裝、控管 credit、使用紀錄 | — | |
| ② 資料收集 | 跑狀態機、調整收集設定、上傳 HF、visualizer 截圖 | 2 | |
| ③ 資料驗證 | spec、verify、compare、覆蓋率圖 | 4（資料品質分析） | |
| ④ 訓練 | lerobot-train、調參、W&B loss 曲線 | 3 | |
| ⑤ 評估與失敗分析 | rollout、成功率、截圖、失敗原因 | 4（成功率與失敗分析） | |
| ⑥ 報告與簡報整合 | 排版、統整、時程、貢獻紀錄 | 1、5、6、7 | |

報告第 6 節要列出每人工作與**貢獻百分比（合計 100%）**，請從現在就把自己做的事寫進第 7 節的使用紀錄。

## 9. 時程

| 日期 | 工作 |
|---|---|
| 12/11–12/12 | A 環境準備、B 冒煙測試 |
| 12/12–12/14 | C 第 1 輪 |
| 12/15–12/17 | D 第 2 輪（**12/17 前一定要有成功率**） |
| 12/18–12/19 | E 第 3 輪（選做） |
| 12/19–12/22 | 報告、簡報、彩排 |
| 12/23 | 簡報 |

筆數（150 / 400）、訓練步數（40k）與時程都是估計值，第 0 輪實測後再調整。

## 10. 報告結構（必須照這個順序）

| 章節 | 素材 |
|---|---|
| 1. Task Description | 任務、成功條件、評估設定 |
| 2. Data Collection | 各輪筆數（100% 狀態機）、visualizer 截圖、Wide 設定的修改與理由 |
| 3. Policy Training | Diffusion Policy 架構、超參數表 |
| 4. Experimental Results | spec 值與理由、verify 結果、覆蓋率圖、覆蓋內外成功率、loss 曲線、兩輪成功率對比、rollout 截圖 |
| 5. Discussion | 收集與評估分佈的落差、存檔條件不一致、覆蓋率只是診斷不是因果 |
| 6. Work Distribution | 分工 + 百分比 |
| 7. Resources | HF 資料集與最佳模型連結（附 commit hash）、GitHub repo |

簡報三大主題：任務描述 → pipeline 的修改 → 學到的事。

## 11. 常見問題

| 狀況 | 處理 |
|---|---|
| prompt 出現 `(env_isaaclab)(general)` 兩個環境 | `conda deactivate` |
| 收資料時出現 `FileExistsError` | 資料集名稱重複；換名字或加 `--resume` |
| `datasets/` 出現 `PermissionError` | `make fix-perms` |
| 訓練 OOM | 先加 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`；仍不夠再改 `--batch_size=16` 或 `8` |
| rollout 一直跑不停 | 忘了加 `--eval_rounds=50` |
| rollout 用 `--num_envs=4` 時成功率偏低且集中在 `env_0` | 正式評估一律改用 `--num_envs=1` |
| 大部分收集嘗試都失敗 | 拿掉 `--headless` 和 `--record`，開 VNC 看狀態機卡在哪 |
| 奇怪的上傳 / 下載錯誤 | 確認 `hf auth whoami` 和 `wandb login` 都登入了 |
