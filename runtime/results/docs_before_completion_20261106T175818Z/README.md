# DDS 復現執行區

開始準備：2026-11-03；更新：2026-11-05 UTC（臺灣11/06）。詳細待辦以根目錄 PROGRESS.md 的奇異果區塊為準。最新實測與完整目標符合程度見 [REPRODUCTION_REPORT.md](REPRODUCTION_REPORT.md)。

目前可用的 GPU 環境為 `.venv-tf210`，已通過全部306張作者樣本流程，見 [FULL306_TRIAL.md](FULL306_TRIAL.md)；所有測試集中索引於 [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md)，啟用與15張核對見 [TF210_TRIAL.md](TF210_TRIAL.md)。以下 `.venv`／`activate.sh` 為保留的舊環境診斷紀錄。

最新擴大測試：[Dashcam600張](DASHCAM600_TRIAL.md)、[Drone13段完整品質掃描](DRONE_TRIAL.md)、[Traffic替代輸入](TRAFFIC_REPLACEMENT_INPUTS.md)。AWStream原生runtime已編譯並實際重播，範圍與相容性差異見 [重播規則](AWSTREAM_REPLAY_PROTOCOL.md)、[release診斷](AWSTREAM_RUNTIME_DIAGNOSIS.md)。整體7／9／13段比較仍未完成，不把trace重播當作原Figure9的精確網路條件。

後續序列程序已啟動，狀態在 `full_pipeline_progress.json`：等目前Traffic GPU批次與九段來源取得都驗證完成，才執行Dashcam GPU批次、分析與補充重播；失敗保留原輸出並停止，不自行覆蓋重跑。主比較已由本人確認為全24組曲線＋達到DDS目標F1的最低bytes靜態點（缺值保留），見 [主比較決策](MAIN_COMPARISON_DECISION.md)。[部分預覽](static_comparison_preview.pdf)明列已完成樣本數；`main_static_report_progress.json`記正式主報表等待狀態，全29段及696實測點完成才輸出正式主圖。原生重播仍是補充，不自動等同原版AWStream或55%重現。

2026-11-06 07:11 UTC接續紀錄：原批次第二段完成後，在第三段合法連字號被舊名稱檢查拒絕而停止；已修正、21測試通過，核驗重用前兩段後續跑第三段。失敗與修復見identifier_failure_recovery.json，未覆蓋舊batch。工具連線更換後可在有主機程序可見性的環境執行 `bash reproduction/奇異果_DDS/runtime/run_author.sh data-status`，核對本專案實際程序是否存活；狀態／lock檔本身不能證明仍在執行，勿因舊tool session ID失效就重啟GPU工作。

[Dashcam基本流程快照](DASHCAM_PROTOCOL_PROGRESS.md)列出九段各自的推論／品質掃描狀態、DDS精確F1、傳輸量及有效GT數；可用 `.venv-data/bin/python report_dashcam_protocols.py` 在runtime目錄重建。固定模型與forward-inference查核另存fixed_inference_audit.json；24組掃描只改壓縮參數，不是訓練或微調模型。

2026-11-06更新：全部29段基本GT／MPEG／DDS已驗證；完整24組品質掃描22／29段，第三段Dashcam掃描中。設定／重用來源核驗可在runtime執行 `.venv-tf210/bin/python audit_trial_settings.py`，輸出trial_settings_audit.json；加 `--require-complete` 須全29段通過。該檢查不載入TensorFlow或使用GPU，沿重用來源追查原DDS設定，並核對實際執行檔與log雜湊；不能代替原始輸入／輸出與指標審核。

全部原始基本流程的設定可獨立以 `.venv-tf210/bin/python audit_protocol_settings.py` 核對，命令、時間、Python與來源hash寫入 [protocol_settings_audit.json](protocol_settings_audit.json)；29段皆通過固定DDS／GT設定、模型／類別／精度、依賴、程式／log及四份輸出hash檢查。它不依賴品質掃描完成，涵蓋目前仍在掃描或等待的影片，範圍也不等於完整主比較。

繪圖留白修正後，已啟動 `revise_static_report.py` 接續現有主報表等待程序。狀態在 [final_report_revision_progress.json](final_report_revision_progress.json)，`data-status` 亦核對其實際程序；勿重複啟動。它等原程序正式匯出並釋放鎖後，封存首次產物與原載入源碼，再以修正版完整匯出，檢查兩份數值CSV、所有rows／summary完全一致，並跑全29段設定核驗。成功只表示修正版已可供視覺檢查，仍需最後人工核對圖表；目前只通過語法與真實等待路徑核驗，見report_revision_validation.json。

## 已取得與環境

- 官方程式：`upstream/`，clean commit `1bf6dae64f65b91606321ae7b60c1ce7abb849a1`，sparse checkout 保留程式及 `dataset/trafficcam_1/src`。上游工作樹未修改。
- 原作者樣本：306 張連續 PNG，1280×720，530,666,005 bytes。已逐檔比對 Git blob SHA-1，另記 SHA-256，見 `data_manifest.json`。
- uv `.venv`：Python 3.7.7、TensorFlow GPU 1.14.0、OpenCV 4.5.5 等 37 個鎖定套件。`requirements.in` 是輔助套件相容性約束，`requirements.lock` 含完整版本與雜湊；不是作者原始環境的逐套件鎖定副本。
- Python 來源：python-build-standalone 20200408 歷史發行。主機所缺 libcrypt.so.1 從 Arch libxcrypt-compat 官方套件解到 `compat/usr/lib/`，不安裝系統套件。
- CUDA toolkit 10.0.130、cuDNN 7.6.5（CUDA10 build）共享函式庫來自 Anaconda 套件，僅解到 `compat/cuda10/lib/`；沒有安裝 Conda，Python 套件仍由 uv 管理。注意 TF 官方測試組態列 cuDNN 7.4，本次為可取得的 7.6.5，版本差異需保留。
- 主機端已確認 RTX 3080 10 GiB、driver 615.78.08，見 `host_gpu.txt`。隔離工具看不到 GPU 不代表主機故障。

## 啟用與檢查

在專案根目錄、Bash 或 Zsh：

```sh
source reproduction/奇異果_DDS/runtime/activate.sh
python --version
uv pip sync --python "$VIRTUAL_ENV/bin/python" --require-hashes reproduction/奇異果_DDS/runtime/requirements.lock
python reproduction/奇異果_DDS/runtime/preflight.py
python reproduction/奇異果_DDS/runtime/gpu_smoke.py
```

`activate.sh` 只在目前 shell 設定 Python 與局部函式庫路徑。初次啟動虛擬環境需保留 Python standalone 路徑；此 runtime 不能僅搬移 .venv，需依 bootstrap_manifest 重新準備。

`preflight.json` 是實際模組 import 檢查；`gpu_smoke.json`／`.log` 是主機端實際運算檢查。2026-11-04 已確認 `ok: true`，RTX 3080 的矩陣乘法及卷積皆成功；cuBLAS 首次載入至下一步約等候 4 分鐘，先前疑似卡住的判讀已更正。GPU 測試禁止靜默回退 CPU，矩陣乘法與卷積成功仍不等於完整 frozen graph 推論成功。

## 固定的預訓練模型

依使用者澄清，復現目標為「使用預訓練模型，執行作者實驗步驟」，不以取得與作者檔案逐位元相同的權重為前置條件。已採 TensorFlow 官方 FasterRCNN-ResNet101 COCO 2018-01-28；保留確切版本，不宣稱已證明與作者的檔案相同。

- 模型 archive：593,445,323 bytes，MD5 `16d426747bbd9d6a7d658a3460ac6935`，符合官方儲存桶標頭。
- frozen graph SHA-256：`cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5`。
- `check_model.py`／`model_check.json`：所有 DDS 需要的辨識與 RPN tensor 名稱存在，無需改模型節點對應。
- `probe_inference.py`：用未修改的 upstream Detector 在主機 GPU 推論原作者首張影格；結果見 `inference_probe.json`。
- `run_author.sh probe|experiment`：舊 TF1.14 環境入口，有時間上限；舊 GPU 完整圖未通過，不作為目前正常復現入口。新 GPU 小批入口為 `protocol-gpu-tf210`。

## 後續執行入口

舊 TF1.14 的基本 GPU 運算通過，但完整模型 GPU 推論異常；CPU 前 15 張測試見 [FIRST_TRIAL.md](FIRST_TRIAL.md)。使用者已授權並完成 TF2.10 新環境的 GPU 小批流程，詳 [TF210_TRIAL.md](TF210_TRIAL.md)。全部306張已完成，結果見 [FULL306_TRIAL.md](FULL306_TRIAL.md)；其他影片與Figure9整體對照仍待驗證。在上游 `workspace` 依序執行 GT／MPEG／DDS；官方 configuration 已提供這個順序。GT 輸出及低品質 MPEG 結果是 DDS 的前置輸入。不要直接將 MPEG 結果稱為 AWStream。

```sh
# 全部306張的正式執行入口；保留每輪記錄，已有同名記錄時拒絕覆蓋
bash reproduction/奇異果_DDS/runtime/run_author.sh protocol-full-tf210
```

第一階段依上游樣本與預設組態驗證功能；上游預設結果不自動等同論文 Figure 9 的固定配置或完整資料集。依賴 TensorFlow 的棄用警告、舊 Python SSL 與 urllib3 警告均保留於記錄，HTTP implementation mode 尚未驗證。

`upstream/`、下載包、.venv 與函式庫依 .gitignore 排除；上游版本、資料與 bootstrap 雜湊仍記錄於 JSON。2026-11-03 的個人 ZIP／MANIFEST 為資料抽取快照，不含後來建立的 runtime。

## 最新診斷與小批結果

見 [DIAGNOSIS.md](DIAGNOSIS.md)、[FIRST_TRIAL.md](FIRST_TRIAL.md) 及 first_trial_summary.json。`run_author.sh protocol-cpu` 可重播第一批 CPU 流程；原作者數值演算法未修改，FFmpeg 命令使用專案相容層。TF1.14 完整 GPU 圖仍異常；TF2.10 新環境已通過固定影格及前 15 張 GPU 流程，詳 [TF210_TRIAL.md](TF210_TRIAL.md)。

## TensorFlow 2.10 GPU 相容環境（2026-11-04）

使用者已同意新環境測試，另建 `.venv-tf210`（uv／Python 3.10.21），以 `requirements-tf210.in`／`.lock` 固定 TensorFlow 2.10.1 及相依。局部執行庫採 CUDA 11.2.2、cuDNN 8.1.0.77，來源與校驗見 bootstrap_tf210.json。原 TF1.14 環境保持獨立，使用同一個 frozen graph，不重新訓練。

`source reproduction/奇異果_DDS/runtime/activate-tf210.sh` 啟用新環境；`run_author.sh probe-cpu-tf210`／`probe-tf210` 產生同圖 CPU／GPU 結果，GPU probe 另記錄 profiler 中實際 GPU Conv2D；`compare_probes.py` 對 score>=0.3 的有效車輛做與排序無關的框與分數對照，預先設定容差 1e-4。其後以 `protocol-gpu-tf210` 跑相同作者前 15 張原影格。測試已通過，詳 [TF210_TRIAL.md](TF210_TRIAL.md) 與 `tf210_trial_summary.json`。啟用腳本另設定 `NVIDIA_TF32_OVERRIDE=0`，關閉 TF32 後同圖框與分數差均低於 1e-4；新 GPU 流程的傳輸 bytes 與 F1 皆與舊 CPU 小批一致。

## 全部樣本與品質profile

[EXPERIMENT_LOG.md](EXPERIMENT_LOG.md) 是實驗索引；`run_recorded_trial.py` 保存完整run record、命令、時間、環境、hash與原始log，完成後才驗證狀態為validated。`protocol-full-tf210` 已跑完306張；`quality-profile-tf210` 以已校驗結果為參考，測量作者稿§5.1列出的3個resolution × 8個QP，這是穩定網路的品質profile，不自動代表完整AWStream動態控制或作者最終選擇策略。已取得另一段原作者trafficcam_2的60張，校驗見trafficcam2_data_manifest.json。

2026-11-05更新：兩段作者PNG資料各24組品質profile已完成；第二段存在靜態設定優於DDS預設的反例，完整記錄於TRAFFICCAM2_TRIAL.md。第一段獨立重跑四個輸出hash完全相同。另已取得一段作者原始dashcam前10分鐘並抽成600張1FPS影格，以明確來源名和manifest另行測試，不覆蓋canonical作者PNG。原始來源失效與現行直播的缺口見SOURCE_DATA_AUDIT.md。
