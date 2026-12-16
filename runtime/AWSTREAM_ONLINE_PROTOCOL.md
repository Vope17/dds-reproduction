# AWStream 線上 profiling 對手：規則

2026-12-02 固定，在計算任何結果之前寫下。奇異果同意；Claude Code 設計與執行。

## 依據

照 AWStream 官方原始碼（commit `c6be66fa176572e19c4be2b252a9bd5d1a3326c6`）中作者自己的線上 profiling 評估程式：
- `profiling/evaluation/src/bin/online.rs` 的 `Online::online()`：`train_duration = 3`、`update_interval = 1`、`trigger = false`。
- `profiling/evaluation/src/profile.rs` 的 `Profile::pareto()` 與 `Pareto::find_param()`。

AWStream 公開的 runtime 沒有啟用線上 profiling（`runtime/src/lib.rs` 中 `// mod online;`），作者也是用事先存好的「每種設定 × 每段」資料離線模擬。這裡用同樣的方式，在我們已存好的資料上模擬。

## 資料

- **段（chunk）**：DDS 的 15 張批次。
- **每種設定 × 每段**：24 種靜態設定（解析度 0.8／0.7／0.5 × QP26–40）的資料量（作者 client log 逐批 bytes）與準確度（該段 F1，作者 examine.py 規則：GT conf .3、預測 conf .5、IoU .3、max area .04、vehicle）。
- **範圍**：需要至少 10 段（≥ 136 張），才能在暖機後留下評估段。納入 13 段：Traffic 4（trafficcam_1、tramCrossroad、tunnelExit、turnpike）、Dashcam 9。highway、traffic（5 段）、trafficcam_2、Drone 太短，排除。

## 模擬步驟（逐行對應 online.rs）

1. **初始設定**：0.8／QP26，也就是 24 種中畫質最高者；對應 online.rs 從最高品質 `VideoConfig::new(1280, 0, 20)` 開始。
2. 第 `c` 段傳完後，若 `c > 3`：取第 `c−2`、`c−1`、`c` 三段，對每種設定把頻寬和該段 F1 各自取平均，建立對照表。下一段（`c+1`）改用新設定。只用已經發生的段落。
3. **Pareto**：保留「沒有其他設定頻寬嚴格更低且準確度嚴格更高」的設定；依頻寬由高到低排序；以 `round(頻寬 × 10)` 去除相鄰重複，保留先出現者。
4. **挑選**：在排序後的 Pareto 集合中，取第一個「頻寬 < 目標頻寬」的設定，也就是預算內頻寬最高、最準者。
5. **單位**：頻寬換成 Mbps，假設 1 段 = 15 秒（論文評估用 1 FPS），讓 0.1 Mbps 的去重粒度與原程式一致。敏感度分析：不做去重。
6. **未涵蓋情況（保守處理，並在結果中標記）**：
   - 某段 F1 無法計算（沒有 GT 也沒有預測）：不納入該設定的平均；某設定三段都無法計算，就不放進對照表；全部都無法計算時，維持目前設定。
   - 沒有任何設定低於目標頻寬（原程式會直接中止）：改選 Pareto 中頻寬最低的設定。

## 評估

- **評估段**：第 5 段（第一次更新後生效的段）到最後一段。DDS 和 AWStream 都只在這些段比較，F1 用各段 TP／FP／FN 加總後計算。另列全片數字作參考。
- **目標頻寬**：`k ×`（DDS 在評估段的平均每段資料量），`k` = 0.5、0.6、…、4.0。由實驗者設定預算，這與論文 Fig. 14「不同頻寬預算下比較準確度」的做法相同。
- **主結果 A（同頻寬比準確度）**：`k = 1.0` 時，AWStream 與 DDS 的 F1 和實際資料量。
- **主結果 B（同準確度比頻寬，對應論文 55% 與 Fig. 12 的定義）**：找出最小的 `k`，使 AWStream 在評估段的 F1 ≥ DDS F1；節省 = 1 − DDS bytes ÷ 該 k 下 AWStream 的實際 bytes。`k ≤ 4.0` 都達不到時，記為「未達到」，不外插。
- **成本**：和論文一樣不計入線上 profiling 的成本（真實系統需額外傳送與推論），所以這個對手仍偏有利於 AWStream。
- 結果不好也照實呈現，不因結果而修改規則或挑選影片。
