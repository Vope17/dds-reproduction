# 原版 GPU 推論診斷

已建立可重播的最小失敗路徑：`bash reproduction/奇異果_DDS/runtime/run_author.sh probe`。檢查已知有車的原始影格，至少須有一個 score >=0.3 的非零車輛框；不能以程式 exit 或輸出陣列長度判成功。此模型最小路徑首次 GPU 載入需數十秒至數分鐘，CPU 迴圈約 5 秒；啟動成本不可跳過，否則不會觸及故障。

觀察：最初 GPU 回傳零分數；第二次實際 cuDNN handle initialization error；移除診斷額外裝置查詢／Session 後仍回全零，exit 1。CPU 使用相同模型／影格／作者 Detector，exit 0，12 車輛、52 RPN，max score 0.977。

假設與結果：

1. 舊 GPU runtime 相容性：預測 CPU 正常、GPU 異常；對照支持此方向，但尚未定位到某個 kernel 或 library 的精確缺陷。
2. 額外 GPU Session／記憶體初始化：移除前置 device_lib.list_local_devices，改用作者 Session.list_devices 後仍全零，這個改動未解決問題。
3. 模型權重或輸入無效：同權重／影格 CPU 正常，未支持此假設。

GPU 簡單 matmul／conv2d 成功不等於完整 FasterRCNN 正確。保留失敗記錄與 CPU 成功對照；未改模型、原作者推論程式或評估算法。使用者其後已同意新環境測試。

## 新環境對照（2026-11-04）

使用同一 frozen graph、影格及未修改的 Detector，改為 Python3.10／TF2.10.1／CUDA11.2.2／cuDNN8.1 後，GPU 正常輸出 12 個有效車輛與 52 個 RPN；profiler 確認 Conv2D 在 GPU。TF32 預設下數值核對未達預設 1e-4 門檻，設定 NVIDIA_TF32_OVERRIDE=0 後最大框差 3.58e-7、最大分數差 1.85e-6，通過。新 GPU 前 15 張 GT／MPEG／DDS 的 bytes 與 F1 和舊 CPU 測試一致，見 [TF210_TRIAL.md](TF210_TRIAL.md)。

此對照支持舊環境 GPU 執行路徑相容性問題，但同時變更了 Python、TF、CUDA 與 cuDNN，不能單憑此實驗定位到其中某個版本或特定 kernel。沒有修改主機驅動，也沒有調整核對門檻來讓結果過關。
