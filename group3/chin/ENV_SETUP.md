# GlowsAI 環境建置紀錄

2026-12-12 的環境建置與 Smoke Test 由組員在 GlowsAI RTX 4090 主機上手動透過 SSH 完成。SSH 與 VNC 均已連線成功。組內開機與 Release 規則見 [WORKFLOW §1](../WORKFLOW.md#1-共用帳號與命名規則大家都要照做) 和 [WORKFLOW §2](../WORKFLOW.md#2-階段-a開機與環境每次開新機器都要做)，通用環境說明見 [Getting Started §3](../../docs/getting_started.md#3-step-0-set-up-the-machine)。

## 主機與虛擬環境

| 項目 | GlowsAI 當次紀錄 |
|---|---|
| 主機映像 | Isaac Sim 5.1.0 / Isaac Lab 2.3.2（`img-nlb95mqg`） |
| GPU / Driver | NVIDIA RTX 4090，24 GB VRAM / `580.126.09` |
| OS | Ubuntu 24.04.1 LTS |
| 映像預裝套件 | Isaac Sim `5.1.0-rc.19`、Isaac Lab `2.3.2` |
| 工具 | Git `2.43.0`、Make `4.3`、GCC `13.2.0`、CMake `3.28.3`、uv `0.13.14`，FFmpeg 已安裝，tmux 已使用 |
| 遠端 checkout | `/home/glows/projects/physical-ai26-course-project-group3` |

| 環境 | 用途 | 當次基本檢查 |
|---|---|---|
| `.venv`（General） | Ingest、Verify、資料檢視與訓練 | Python `3.11.18`、PyTorch `2.7.0+cu128`、CUDA 可用、GPU 矩陣乘法結果位於 `cuda:0` |
| `.venv-sim`（Simulator） | 狀態機資料收集與 Policy Rollout | Python `3.11.18`、PyTorch `2.7.0+cu128`、CUDA 可用、GPU 矩陣乘法結果位於 `cuda:0` |

## SSH shell 的套件路徑衝突

GlowsAI 登入時會自動啟用 Conda 的 `env_isaaclab`。當次遇到 `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'`，同時觀察到 Conda Base 使用 Python 3.14、預裝 Isaac Sim 使用 CPython 3.11 套件路徑。`PYTHONPATH` 可讓 Python 載入另一套環境的模組，`LD_LIBRARY_PATH` 也會影響原生函式庫的解析。這些路徑混用與錯誤現象一致，當次沒有單獨隔離以確認是哪一條路徑觸發該錯誤。

`make launch-gen` 透過 `scripts/gen_env.sh` 載入 `~/.bashrc`，曾使 Conda 與 `.venv` 同時啟用。`make launch-sim` 也會設定 `SIM_RCFILE=1`，使 `scripts/sim_env.sh` 載入 `~/.bashrc`。當次將清理限制在工作 shell 內，直接啟用所需環境即可。參考 [Makefile](../../Makefile)、[gen_env.sh](../../scripts/gen_env.sh) 和 [sim_env.sh](../../scripts/sim_env.sh)。

在每個用於安裝或實驗的 GlowsAI shell，包括新開的 tmux pane，先執行當次實測有效的清理步驟。

```bash
unset PYTHONPATH
unset LD_LIBRARY_PATH

if [ -n "$CONDA_PREFIX" ]; then
    conda deactivate
fi

unset PYTHONPATH
unset LD_LIBRARY_PATH

export PATH="$HOME/.local/bin:$PATH"
cd /home/glows/projects/physical-ai26-course-project-group3
```

## 安裝與啟用

當次兩項安裝均成功。在新 VM 的專案根目錄，完成上方 shell 清理後，依序執行。

```bash
make install-gen
make install-sim
```

`install-gen` 檢查 `uv` 與 `ffmpeg`，初始化 submodules，再以 `uv sync` 建立 `.venv`。`install-sim` 呼叫 `scripts/install_sim_host.sh`，檢查主機圖形函式庫與建置工具，在 `.venv-sim` 安裝專案指定版本的 simulator wheels、Isaac Lab submodule 和 simulator 套件，最後執行匯入與 CUDA 檢查。映像預裝版本列於上表，`.venv-sim` 的 Isaac Sim 版本由 `requirements-sim.txt` 指定。參考 [安裝腳本](../../scripts/install_sim_host.sh) 與 [Simulator 套件版本](../../requirements-sim.txt)。

General shell 在清理後使用以下指令。

```bash
source .venv/bin/activate
```

Simulator shell 使用另一個清理過的 pane。該腳本也會設定 `HF_LEROBOT_HOME` 指向 checkout 的 `datasets/`，並在有可用設定時指定 NVIDIA Vulkan ICD。

```bash
source scripts/sim_env.sh
```

可在各自的 pane 以 `command -v python`、`python --version` 確認啟用目標，再用 PyTorch 驗證 CUDA 張量。

```bash
python - <<'PY'
import torch

print('PyTorch', torch.__version__)
print('CUDA available', torch.cuda.is_available())
x = torch.ones((2, 2), device='cuda')
print('Matmul device', (x @ x).device)
PY
```

## tmux、Log 與 Windows 備份

1. 在 GlowsAI SSH shell 用 `tmux new -s work` 建立 session，在 pane 內依上方流程清理並啟用環境。`Ctrl+b` 後按 `d` 可 detach，SSH 重連後用 `tmux attach -t work` 接回。
2. 收集、Ingest、Verify 各自使用可辨識的 Log 檔名。後續可以在 Bash 先設 `set -o pipefail`，再於實驗命令後接 `2>&1 | tee "$log_file"`，保留 stdout、stderr 和命令失敗狀態。另記錄含時區的開始、結束與各嘗試耗時，並在寫檔完成後確認 dataset metadata、Findings 和圖檔齊全。
3. 本次以 Windows PowerShell 的 `scp` 備份。下方為後續操作範例，將 `<ssh-port>`、`<ssh-host>` 換成 GlowsAI Access 頁提供的值，將 `<remote-log-dir>` 換成當次 Log 所在的遠端目錄，只挑選要備份的檔案。

   ```powershell
   $backup = 'C:\Users\user\Desktop\PhysicalAI_Backup'
   $sshPort = '<ssh-port>'
   $sshHost = '<ssh-host>'
   $remoteLogDir = '<remote-log-dir>'
   $logs = Join-Path $backup 'logs'
   $remoteStore = '/home/glows/projects/physical-ai26-course-project-group3/stores/cs_smoke_wide'
   New-Item -ItemType Directory -Force -Path $logs | Out-Null
   scp -P $sshPort "glows@${sshHost}:$remoteLogDir/verify_smoke_wide.log" $logs
   scp -P $sshPort -r "glows@${sshHost}:$remoteStore" $backup
   ```

4. 在 Windows 或 WSL 查看備份檔名、大小與內容，再依組內流程處理 VM Release。此次 WSL 檢查的備份清單見 [SMOKE_TEST.md](SMOKE_TEST.md#本機備份)。原始 Log 與完整資料集應保留在備份或指定的資料集倉庫，上傳 Git 前先檢查要分享的檔案。
