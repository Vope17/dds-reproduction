# AWStream 線上 profiling 對手：結果

負責人：奇異果。2026-12-02，Claude Code 協助。規則：[AWSTREAM_ONLINE_PROTOCOL.md](AWSTREAM_ONLINE_PROTOCOL.md)（計算前固定，未修改）。程式：[analyze_awstream_online.py](analyze_awstream_online.py)；結果：[awstream_online.csv](awstream_online.csv)（每段 × 每個預算 k）、[awstream_online_per_clip.csv](awstream_online_per_clip.csv)、[awstream_online.json](awstream_online.json)。沒有重跑 GPU；13 段的全片 F1 與 bytes 自我檢查全部一致。

## 做法（一句話）

照 AWStream 官方 `online.rs`：每傳完一段（15 張），就用**最近 3 段**中每種設定的「頻寬、F1」重建對照表，取 Pareto 前緣，挑「頻寬低於預算、最準」的設定用於下一段。只看過去，不看未來；和論文一樣不計入 profiling 成本。

## ⚠️ 預先指定的主設定失效（照實說明）

規則第 5 步照原程式，用 `round(頻寬 × 10)` 合併頻寬相近的設定，並把頻寬換成 Mbps（假設 1 段 = 15 秒）。但這個粒度（0.1 Mbps）是為 AWStream 自己每秒數 Mbps 的影片設計的；在我們的資料上：

| 片段 | 24 種設定的每段頻寬 | 合併後剩下 |
|---|---|---|
| CDnet tunnelExit、tramCrossroad | 0.003–0.044 Mbps | **1 種**（最貴的） |
| trafficcam_1 | 0.019–0.220 Mbps | 3 種 |
| Dashcam 7HaJArMDKgI | 0.18–1.45 Mbps | 12 種 |

結果 CDnet 上的 AWStream 等於被鎖死在最高畫質，預算怎麼調都一樣，這不是 AWStream 的真實行為。**因此以下採用規則中的敏感度設定「不合併」為主要結果**；這是看到結果後才做的選擇，原設定的數字保留在 CSV／JSON（`dedup=True`）。

## 結果（不合併；評估第 5 段以後）

**A. 預算 = DDS 的平均頻寬（k = 1）**

| 類別 | DDS F1 − AWStream F1 | DDS 較準 | AWStream 實際資料量 ÷ DDS |
|---|---|---|---|
| **Dashcam（9）** | **+0.024**（+0.013 ~ +0.032） | **9／9** | 0.80（0.72–0.91） |
| Traffic（4） | −0.053 | 1／4 | 0.84 |

AWStream 為了不超過預算，挑的設定通常比預算再低一點，所以實際用量約為 DDS 的 0.8 倍，並不是完全相同的頻寬。

**B. 同準確度比頻寬（論文 55% 的定義）：把預算加到 DDS 的 4 倍，看 AWStream 何時追上 DDS 的 F1**

| 片段 | AWStream 追上 DDS F1 的最小預算 | DDS 節省 |
|---|---|---|
| Dashcam 7 段 | **預算到 4 倍（實際用量 1.05–1.95 倍）仍追不上** | 無法計算（DDS 一直較準） |
| Dashcam 7o5PYCeEo2I | 2.0 倍 | **+28.7%** |
| Dashcam LF22Ybb_pyQ | 1.5 倍 | **+24.8%** |
| trafficcam_1（作者影格） | 4 倍（實際用量 1.78 倍）仍追不上 | 無法計算（DDS 一直較準） |
| CDnet tramCrossroad | 1.0 倍 | −15.2%（DDS 較貴） |
| CDnet turnpike | 0.7 倍 | −50.5% |
| CDnet tunnelExit | 0.6 倍 | −91.7% |

## 解讀

- **Dashcam 與作者影格**：照 AWStream 自己的線上 profiling 方式動態調整，AWStream 在同樣預算下 9／9 段都比 DDS 不準；把預算加到 4 倍，仍有 7 段追不上 DDS 的準確度。能追上的 2 段，DDS 省 25–29%。
- **CDnet 替代資料**：AWStream 用比 DDS 更少的資料量就能達到 DDS 的準確度，DDS 多用 15–92%。和前面所有分析一致，不利 DDS 的結果集中在 CDnet。
- **和論文 55% 的關係**：在 Dashcam 上 DDS 明顯較好，方向與論文一致；但多數片段 AWStream 根本追不上 DDS 的準確度，所以算不出「同準確度省多少」的平均值，不能說是重現了 55%。

## 限制

- 不計入線上 profiling 的成本：真實系統要額外傳畫面、多做推論才能得到每種設定的 F1，所以這個對手仍偏有利於 AWStream（與論文相同）。
- 只用 24 種靜態設定；AWStream 原本的設定空間還包含跳格（frame skip），這裡沒有。
- 1 段 = 15 張；AWStream 原程式的段長和我們不同。
- 只有 13 段（Traffic 4、Dashcam 9）；太短的片段無法暖機，沒有納入。
- 主設定失效、改用敏感度設定，屬於看到結果後的變更，已在上方說明。
