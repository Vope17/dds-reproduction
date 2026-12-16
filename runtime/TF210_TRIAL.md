# 新環境 GPU 測試結果

2026-11-04：新環境已通過固定影格 CPU／GPU 核對，並在 RTX 3080 跑通作者 trafficcam_1 前 15 張的 GT → MPEG → DDS。三種方法的傳輸 bytes 與作者評估程式輸出的 F1，皆與先前 TF1.14 CPU 小批測試一致。

## 固定條件

- uv、Python 3.10.21、TensorFlow 2.10.1、CUDA 11.2.2、cuDNN 8.1.0.77；Python 套件見 `requirements-tf210.lock`，執行庫來源／校驗見 `bootstrap_tf210.json`。
- RTX 3080 10 GiB，driver 615.78.08；主機端執行，無系統驅動變更。舊 `.venv` 另行保留。
- 作者 clean commit `1bf6dae64f65b91606321ae7b60c1ce7abb849a1`，原資料 frame 0..14；`trial_manifest.json` 記錄影格 SHA-256。只調整資料位置、影片名稱與關閉 debug 圖片。
- 同一份官方 FasterRCNN-ResNet101 COCO 2018-01-28 frozen graph，SHA-256 `cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5`，無重新訓練、無修改作者 Detector 或 DDS 數值演算法。
- 仍使用 FFmpeg 9 相容轉接（`-vsync 0` → `-fps_mode passthrough`），見 [FIRST_TRIAL.md](FIRST_TRIAL.md)。

## 單張 CPU／GPU 核對

固定作者首張影格，使用相同 TensorFlow 2.10.1、權重與 upstream Detector，對 confidence ≥0.3 的有效車輛框做空間配對，不依賴輸出排序。預設門檻為分數與正規化框座標的絕對差皆 ≤`1e-4`。

最初 TF32 預設執行：同為 12 個車輛、52 個 RPN，但最大分數差 `0.00189346`，未通過門檻。保留於 `diagnostics/tf32_*`。新環境啟用腳本設定 `NVIDIA_TF32_OVERRIDE=0` 後重測：

| 項目 | 結果 |
|---|---:|
| CPU／GPU 有效車輛 | 12／12 |
| CPU／GPU RPN 候選數 | 52／52 |
| 最大框座標絕對差 | 3.5763e-7 |
| 最大分數絕對差 | 1.8477e-6 |
| 核對 | 通過 |

GPU profiler 實際觀察到 Conv2D 執行事件。這是單張有效車輛框與分數的核對；RPN 此處僅核對數量，並未聲稱所有影格、所有候選或所有輸出逐位元一致。`gpu_conv_ops_observed` 是 trace 事件數，非模型層數。

精度設定依據：[NVIDIA cuBLAS 文件](https://docs.nvidia.com/cuda/archive/12.5.0/cublas/index.html) 說明 `NVIDIA_TF32_OVERRIDE=0` 可停用 cuBLAS 的 TF32；[cuDNN API 文件](https://docs.nvidia.com/deeplearning/cudnn/archives/cudnn-895/pdf/cuDNN-API.pdf) 亦列此環境變數。TensorFlow 日誌仍可能列出 TF32 訊息，因此本次以環境設定與實測數值差異共同記錄，未僅憑該訊息判定實際精度。

## 15 張原影格流程

| 方法 | 總傳輸 bytes | F1（作者 examine.py） | 舊 CPU 結果 |
|---|---:|---:|---|
| DDS | 146,945 | 0.870 | 相同 |
| MPEG QP 26 | 397,116 | 0.906 | 相同 |
| MPEG QP 36 | 97,466 | 0.856 | 相同 |

DDS：第一輪 97,466 bytes，第二輪請求 744 個區域、補傳 49,479 bytes，並實際執行第二次辨識。GT、兩個 MPEG、DDS 四個輸出皆完整涵蓋 frame 0..14；四個執行程序皆建立 RTX 3080 裝置。入口與評估程序 exit 0，未發現 Python traceback 或先前的 cuDNN internal error。

設定沿用作者 configuration：GT resolution 1.0／QP24，MPEG resolution 0.8／QP36、26；DDS resolution 0.8／0.8、QP36／26、batch15、prune_score0.5、objfilter_iou0.3、size_obj0.01。此處 GT 是作者流程產生的高品質模型參考輸出，並非人工標註。

F1 採作者 `examine.py`：vehicle、IoU0.3、GT confidence0.3、prediction confidence0.5、最大框面積0.04。作者 `stats` 內即時 F1 使用不同條件，勿與此表混用。傳輸量取 `stats` 的精確 bytes，未採 `examine.py` 向下取整的 KB 顯示值。

## 重播與證據

從專案根目錄、可見 GPU 的主機 shell：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh probe-cpu-tf210
bash reproduction/奇異果_DDS/runtime/run_author.sh probe-tf210
source reproduction/奇異果_DDS/runtime/activate-tf210.sh
python reproduction/奇異果_DDS/runtime/compare_probes.py
bash reproduction/奇異果_DDS/runtime/run_author.sh protocol-gpu-tf210
```

已有結果時，作者 `overwrite: False` 會跳過對應項目；如需重新計算，啟用新環境後，在該 trial 的 `workspace/configuration.yml` 將 `default.overwrite` 設為 `True`，於該 workspace 直接執行 `python entrance.py`、`python examine.py trafficcam_1_first15 results stats`；再次呼叫準備腳本會重建設定。不要把沿用快取視為重新推論。

- 整理結果：[tf210_trial_summary.json](tf210_trial_summary.json)、[CPU／GPU 核對](tf210_cpu_gpu_comparison.json)。
- 推論：`inference_tf210_cpu.json`／`inference_tf210_gpu.json` 與同名 `.log`。
- 流程：`protocol_tf210_gpu.log`、`protocol_tf210_gpu_evaluation.txt`；完整原始輸出在 `results/tf210_gpu_first15/workspace/`。

結論範圍：新版環境可執行此模型與 DDS 小批流程，尚非完整 Figure 9 復現。MPEG 不等於 AWStream；本次未量測可靠 GPU latency，未測 HTTP 真實網路傳輸，亦未宣稱權重與作者失效下載連結的檔案逐位元相同。後續項目記於根目錄 PROGRESS.md。
