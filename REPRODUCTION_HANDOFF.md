# DDS 復現交接

負責人：奇異果／許智棟。整理日期：2026-11-03；2026-11-04 執行進度見 [runtime/README.md](runtime/README.md)。已固定官方預訓練模型與原作者樣本，uv／TF2.10 GPU已跑通trafficcam_1全部306張，見 [實測紀錄](runtime/FULL306_TRIAL.md) 與 [實驗索引](runtime/EXPERIMENT_LOG.md)；現有簡報數據仍為作者論文值，未以本機結果替換。

## 復現對象

K. Du et al., “Server-Driven Video Streaming for Deep Learning Inference,” SIGCOMM 2020, pp. 557–570, doi: 10.1145/3387514.3405887。

- 官方程式：[KuntaiDu/dds](https://github.com/KuntaiDu/dds)。2026-11-03 重新讀取 README；已取得 clean commit `1bf6dae64f65b91606321ae7b60c1ce7abb849a1`，位於 runtime/upstream；該目錄為本地下載，不含於初始 ZIP。
- 閱讀版本：[本地作者稿](paper/DDS_author_2026-10-26.pdf)，表號／頁次依這份 14 頁 PDF。
- 先以原版 DDS 為復現對象；「client 先做畫質修復」是你的延伸構想，應在原版結果可重複後另做消融。

## 由小到大的執行路徑

1. 確認實際執行主機的 OS、GPU／VRAM、driver、可用磁碟；記錄相容的 Python／CUDA／cuDNN 版本，避免直接假設當代套件可執行舊程式。
2. 取得官方 repo 並記錄 `git rev-parse HEAD`。以隔離環境建立作者相依套件；不修改原始設定前先保存副本。
3. 確認 FasterRCNN-ResNet101 權重及一段短影片可取得，記錄來源、雜湊、解析度、FPS、片長；目前已取得官方固定模型、作者trafficcam_1共306張與trafficcam_2共60張；來源與校驗見runtime內manifest，其他資料仍須另查。
4. 先跑官方預設模式，檢查偵測輸出與計算出的傳輸量／F1；再用同一影片、同一偵測器比較 DDS 與串流基準。預設結果不自動等同完整 AWStream baseline。
5. 再擴大到 Traffic／Dashcam／Drone，針對作者 Figure 9(a–c) 的條件做重複測試。若改模型、影片、codec、硬體或參數，結果需標示為變更設定下的復現。
6. 需要真實網路時才啟用 implementation mode，控制頻寬／RTT並量測端到端延遲；離線模擬的傳輸量結果不能當作實際網路延遲。

上述是交接流程；具體待辦與阻礙記錄在 PROGRESS.md。

## 官方 README 的原始執行入口（歷史交接；本機改用uv）

作者 README 使用 Conda 與 `conda_environment_configuration.yml`，GPU 相依含 TensorFlow GPU 1.14。CPU 替代設定可測功能，但不代表原 GPU 效能條件。權重放在 `workspace`，檔名 `frozen_inference_graph.pb`。

```sh
# 原作者Conda說明；本機實際uv命令與結果見runtime/EXPERIMENT_LOG.md
conda env create -f conda_environment_configuration.yml
conda activate dds
cd workspace
python entrance.py
python examine.py trafficcam_1 results stats
```

真實網路模式：README 說明以 Flask backend、HTTP post 連線，另需調整模式與 server 位址。詳細步驟依固定 commit 的 README／設定註解核對。來源：[官方安裝與執行說明](https://github.com/KuntaiDu/dds#2-install-instructions)。

## 論文對照條件

| 項目 | 論文條件／解讀 | 來源 |
|---|---|---|
| 主比較 | DDS vs AWStream；同一 server DNN，預訓練、未對測試資料微調 | 作者稿 pp. 8–9 §5.1 |
| 模型／硬體 | FasterRCNN-ResNet101；RTX 2080 Super；其他運算 Xeon Silver 4100 | p. 8 §5.1 |
| 品質設定 | DDS 低／高 QP 36／26，物件偵測解析度倍率 0.8 | p. 8 §5.1 |
| Figure 9 條件 | 固定 DDS 設定、穩定網路，1 FPS 用於加速實驗 | p. 9 §5.2 |
| 頻寬指標 | 相對各原始最高畫質影片的傳輸量正規化；不是 Mbps | pp. 8–9 §5.1–5.2 |
| 準確度 | F1 相對同一 DNN 在原始影片的輸出，confidence >30%；不是人工標註 | p. 8 §5.1 |
| 目標結果 | 物件偵測相較 AWStream 節省 55% 頻寬且 F1 相當或更高；不是單段影片的保證 | p. 9 §5.2、Fig. 9(a–c) |
| 比較邊界 | 論文未計入 AWStream profiling 網路成本；額外 DNN 呼叫是 DDS 的代價 | pp. 8–9 §5.1；p. 12 §7 |

最小成功條件是：同一段影片可重複執行、DDS 兩輪流程有輸出、同設定 baseline 可比較，並保存設定與原始結果。只有正式跑完並比對多組資料，才能評估是否重現 Figure 9 的趨勢；不能要求短片恰好得到 55%。

每次執行應保存 commit、環境、資料來源及 hash、模型 hash、完整設定、指令、random seed（如適用）、log、傳輸 byte 數及 F1；測效能時另存硬體與網路條件。來源與參數有變更時寫清楚，將測量值和論文值分欄。
