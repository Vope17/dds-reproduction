# 第一批 DDS 流程驗證

2026-11-04。作者 trafficcam_1 的前 15 張原始影格，同一份官方預訓練權重，CPU／TF 1.14。

| 方法 | 傳輸 bytes | F1（作者 examine.py） |
|---|---:|---:|
| DDS | 146945 | 0.87 |
| MPEG QP 26 | 397116 | 0.906 |
| MPEG QP 36 | 97466 | 0.856 |

已驗證四個輸出檔（含 GT）皆覆蓋 frame 0..14。DDS 第二輪補傳 49,479 bytes，總傳輸 146,945 bytes，確實執行區域補傳。

此為小批功能測試，非完整 Figure 9／AWStream 復現；未拿 CPU 時間當論文 GPU 效能。F1 採作者 examine.py：vehicle、IoU 0.3、GT confidence 0.3、prediction confidence 0.5、最大框面積 0.04；不要混用 play_video.py 即時記錄的不同設定 F1。

原模型 SHA-256：`cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5`。

GPU 診斷：基本矩陣／卷積測試成功，但完整模型一張圖重測回傳全零（0 個有效車輛），另一次 cuDNN initialization error。CPU 同圖有 12 個有效車輛、52 個 RPN 候選、最高分數 0.977；移除診斷額外 Session 後 GPU 全零仍存在。尚未證明 GPU 錯誤的更細根因，不能把輸出全零視為成功。

FFmpeg 相容性：上游解碼用 -vsync 0，FFmpeg 9 已移除；runtime/bin/ffmpeg 僅轉為 -fps_mode passthrough。原命令失敗，轉接後同一 mp4 可完整解碼 15 張，整段小批 GT/MPEG/DDS 重播成功。

後續：使用者已授權並完成 TF2.10 相容環境測試，GPU 前 15 張流程通過，見 [TF210_TRIAL.md](TF210_TRIAL.md)。本頁保留舊 TF1.14 CPU 測試紀錄。所有待辦以根目錄 PROGRESS.md 奇異果區塊為準。
