# 改善實驗結果：依影片挑 DDS 第一輪 QP

負責人：奇異果。2026-12-02，Claude Code 協助執行。規則在推論前固定：[IMPROVEMENT_LOWQP_PROTOCOL.md](IMPROVEMENT_LOWQP_PROTOCOL.md)。
執行：[run_lowqp_improvement.py](run_lowqp_improvement.py)（15 段 × QP38／40，全部 exit 0，紀錄在 `results/improve_lowqp_*/run_record.json` 與 [lowqp_improvement_progress.json](lowqp_improvement_progress.json)）。
分析：[analyze_lowqp_improvement.py](analyze_lowqp_improvement.py) → [lowqp_improvement.csv](lowqp_improvement.csv)、[lowqp_improvement.json](lowqp_improvement.json)。

## 一句話

**只改第一輪 QP 一件事：在 Dashcam 上，平均少用 18% 資料量、F1 幾乎不變（−0.004），對「只偷看開頭」對手的領先也從省 30% 擴大到省 42%；在 Traffic 上幾乎沒有幫助，其中 1 段反而變差。**

## 檢查

- trafficcam_1 在新的執行環境重跑 QP36：輸出檔與逐批資料量和原本**逐位元相同**，推論是確定性的。
- 每段 QP38／40 的逐批資料量加總，都等於作者程式 `stats` 記錄的總量；QP36 的全片 F1 與原 CSV 一致。
- 規則補充：CDnet `traffic` 在開頭沒有任何 GT 和預測，F1 無法計算，依保守原則維持 QP36（規則原文沒有涵蓋這種情況，已在程式中標記 `chosen_rule`）。

## 主結果（開頭 20%，容許開頭 F1 下降 ε = 0.01）

只在後 80% 的測試段評估。

| 類別 | 挑到的 QP（36／38／40） | 相對固定 QP36 的節省（平均 ± 1σ） | F1 變化（平均） | 達到「有幫助」判定 |
|---|---|---|---|---|
| **Dashcam（9）** | 3／1／5 | **+17.8% ± 13.4%** | **−0.004** | 4／9 |
| Traffic（6） | 4／2／0 | +3.8% ± 5.6% | −0.015 | 1／6 |

「有幫助」= 資料量下降，且 F1 下降不超過 0.01。Dashcam 有兩段（y1OCipyZefA、2LXwr2bRNic）省了 16–28%，F1 下降 0.011，剛好超過門檻；另外 3 段在開頭就判斷不能降，維持 QP36。

### 對同一個「只偷看開頭」靜態對手（改善前 → 改善後）

| 類別 | DDS 平均節省 | DDS 較省片數 | DDS F1 ≥ 對手 |
|---|---|---|---|
| **Dashcam** | **+30.3% → +41.8%** | 9／9 → 9／9 | 9／9 → 7／9 |
| Traffic | −27.7% → −24.6% | 2／6 → 3／6 | 2／6 → 2／6 |

### 逐段（ε = 0.01）

| 片段 | 挑到 | 相對 QP36 節省 | F1 變化 |
|---|---|---|---|
| trafficcam_1（作者影格） | 38 | +13.9% | −0.001 ✅ |
| highway（CDnet） | 38 | +8.9% | **−0.086** ❌ |
| traffic／tramCrossroad／tunnelExit／turnpike（CDnet） | 36 | 0 | 0 |
| 7HaJArMDKgI | 40 | +27.3% | −0.006 ✅ |
| kOMWAnxKq58 | 40 | +26.5% | +0.002 ✅ |
| fkps18H3SXY | 40 | +35.5% | −0.007 ✅ |
| 6tyFAtgy4JA | 40 | +26.7% | −0.004 ✅ |
| y1OCipyZefA | 40 | +27.6% | −0.011 |
| 2LXwr2bRNic | 38 | +16.3% | −0.011 |
| Cw0d-nqSNE8／7o5PYCeEo2I／LF22Ybb_pyQ | 36 | 0 | 0 |

## 敏感度

| ε | Dashcam 平均節省／F1 變化 | Traffic 平均節省／F1 變化 |
|---|---|---|
| 0（不容許任何下降） | 0%／0（全部維持 QP36） | 0%／0 |
| **0.01（主分析）** | **+17.8%／−0.004** | +3.8%／−0.015 |
| 0.02 | +22.4%／−0.005 | +3.8%／−0.015 |

ε = 0 時，所有片段在開頭都是 QP38／40 的 F1 稍低，所以永遠不會換。要省資料，就必須接受一點點準確度下降。

## 為什麼有效、為什麼沒效（分析）

- **原本的假設只對了一半。** 原本以為簡單的 Traffic 影片最能受益，結果剛好相反：受益的是 Dashcam。在 Dashcam 上，全片固定 QP40 比 QP36 少用約 26–36%，F1 變化只在 +0.002 到 −0.029 之間。
- **Traffic（CDnet）在高 QP 下掉得很快**：例如 tunnelExit 的 F1 從 0.586 掉到 0.465，turnpike 從 0.711 掉到 0.530。推測（未逐一驗證）：這些畫面的車很小，第一輪畫質一降，物件就完全從候選區域消失，伺服器根本不會要求補傳，第二輪也救不回來。
- **highway 是失敗案例**：只有 5 批，開頭只看 1 批（15 張），開頭判斷可以換 QP38，但後段 F1 下降了 0.086。開頭太短時，對影片的判斷不可靠。這和靜態對手猜錯的原因相同。

## 限制

- 挑 QP 需要開頭的 GT，代表離線 profiling，和對手一樣沒有計入這部分成本。
- 只有 15 段；Drone 和 trafficcam_2 太短，沒有納入。
- 推論是確定性的，同一設定重跑結果相同，所以沒有多個 seed。這裡的 ± 是跨影片的母體標準差。
- 只試了 {36, 38, 40}，沒有試更低的 QP，也沒有同時調整第二輪。

## 視覺化範例

[visual_example_trafficcam1_frame83.png](visual_example_trafficcam1_frame83.png)（由 [make_visual_example.py](make_visual_example.py) 產生）：trafficcam_1 第 83 張，固定 QP36 只傳一輪時抓到 6／10 台；DDS 第二輪補傳後抓到 10／10 台，沒有誤報。橘框是只有 DDS 抓到的 4 台。
