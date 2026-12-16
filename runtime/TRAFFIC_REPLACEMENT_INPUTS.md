# Traffic替代輸入：CDnet2014

2026-11-05 UTC，在推論前固定於 `traffic_replacement_plan.json` 的五段來源已全部下載、ZIP CRC檢查與抽幀。官方來源：[CDnet2014](https://changedetection.vitalab.usherbrooke.ca/dataset2014/)。使用公開input影格，**不把motion segmentation mask當作物件偵測GT**。

| 官方類別／序列 | 取樣 | PNG數 | 原始尺寸 |
|---|---|---:|---|
| baseline/highway | 全序列，每24索引一張 | 71 | 320×240 |
| cameraJitter/traffic | 全序列，每24索引一張 | 66 | 320×240 |
| lowFramerate/tramCrossroad_1fps | 前600張、stride1 | 600 | 640×350 |
| lowFramerate/tunnelExit_0_35fps | 前210張、stride1 | 210 | 700×440 |
| lowFramerate/turnpike_0_5fps | 前300張、stride1 | 300 | 320×240 |

stride24並未驗證物理FPS；後三段依官方序列名的nominal FPS決定600秒上限，保留時間基準限制。共1247張，五ZIP共237,680,702 bytes。逐檔影格hash、原JPEG來源hash、ZIP hash、官方URL見 `derived_cdnet_manifest.json` 及各dataset source_manifest。

已視覺確認各序列第一張為固定視角道路交通，聯絡表 `cdnet_input_preview.png`；這是推論前的題材檢查，不依DDS結果篩選。五段加兩段canonical作者PNG構成預定7段Traffic，所有來源清楚分組，並不宣稱是原論文的7段。

目標vehicle，沿用模型與作者評估設定，空目標零分母使用已測試的guard並明列null。GPU批次 `cdnet_batch_progress.json` 與對應results批次保存執行狀態；資料備妥本身不代表模型測量完成。

## cameraJitter/traffic的有效參考數量

66張中，模型GT在同一vehicle／confidence≥.3條件下共有37個框；作者max area .04再排除97.2973%，只剩1張中的1個有效GT。DDS及初始.8／QP26、QP36的F1為0，但24組掃描中有些配置可達1，反映這1個參考框是否成功配對，不能解讀為大規模穩定改善。此段保持原先固定清單，未依成效替換或從平均排除。

`cdnet_quality_traffic_analysis.json` 的reference_diagnostics與完整CSV／PDF保存所有點。各影片分析已加入有效GT框數、有GT影格數、面積過濾前GT數及排除比例；圖表標出GT數量。這些是資料診斷，不變更主評估門檻或DDS方法。
