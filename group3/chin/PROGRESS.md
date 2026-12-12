# Chin 的 Group 3 專案進度

## 目前階段

| 階段 | 狀態 | 證據 |
|---|---|---|
| Phase A 環境建置 | 已完成 | GlowsAI 的 General、Simulator 環境均通過 Python、PyTorch 和 CUDA 基本檢查。見 [ENV_SETUP.md](ENV_SETUP.md)。 |
| Phase B Smoke Test | 已完成 | Default 和 Wide + Strict 各完成 10 次嘗試。Wide 已產出 Ingest、Verify、Findings 與 Coverage Figures。見 [SMOKE_TEST.md](SMOKE_TEST.md)。 |
| Phase C Baseline Data Collection | 下一個正式實驗階段 | 規劃使用 Default Task 收集 `cup_stacking_iter1`，再核對資料筆數、示範品質與覆蓋率。見 [WORKFLOW §4](../WORKFLOW.md#4-階段-c第-1-輪-baseline預設設定)。 |

## 使用紀錄

欄位沿用 [WORKFLOW §7](../WORKFLOW.md#7-每次收工前的檢查清單)。

| 日期 | 誰 | 開機 → Release 時間 | 做了什麼 | 產出（HF 連結 + commit hash / 成功率） |
|---|---|---|---|---|
| 2026-12-12 | 張晉嘉（HF `Olaf12321`） | 約 11:50（台北時間）開機，操作者回報尚未 Release | 手動透過 SSH 完成 GlowsAI 環境建置、Default 與 Wide + Strict Smoke Test、Wide Ingest / Verify，再以 PowerShell `scp` 備份。 | Default 9/10（90%），[cs_smoke_default](https://huggingface.co/datasets/Olaf12321/cs_smoke_default) `be845ca4156086f47dafb6de94d696c51ae05fac`。Wide + Strict 4/10（40%），[cs_smoke_wide](https://huggingface.co/datasets/Olaf12321/cs_smoke_wide) `cc2ba41ec9d560799bfd0bcc737ab129fc74c509`。Wide 另產出兩份 Findings、三張 Coverage Figures。 |

### 實測數據（第 0 輪後填）

| 項目 | 數值 |
|---|---|
| 每次收集嘗試秒數 | 未另行記錄 |
| Default Smoke Test 總耗時 | 未另行記錄 |
| Wide + Strict Smoke Test 總耗時 | 未另行記錄 |
| 預設設定成功率（狀態機） | 9/10（90%），存檔 9 筆 |
| Wide 設定成功率（嚴格存檔） | 4/10（40%），存檔 4 筆 |
| 訓練 1k steps 秒數 | 尚未量測 |
| rollout 50 回合總時間 | 尚未量測 |

## 待確認事項

- GlowsAI Release 完成後補記時間。
- Baseline 收集後，記錄實際嘗試與存檔筆數，檢視示範、上傳公開 HF dataset 並保存 commit SHA。保留 Baseline 的 Ingest、Verify 輸出和 Coverage Figures。
- W&B 目標團隊為 `pai-group3`，專案為 `cup-stacking`。帳號遇到 `Account Disabled`，暫緩處理。模擬器、資料收集及資料品質驗證已可使用。
