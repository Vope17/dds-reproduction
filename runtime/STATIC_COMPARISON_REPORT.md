# 變更資料DDS主比較實測

此為本人確認的替代比較：全部24組品質曲線，加上達到每片DDS目標F1時bytes最少的靜態點。不是原版AWStream Figure9，未要求或宣稱重現55%。

同一固定官方預訓練模型，未微調；vehicle／persons群組及IoU .3、GT conf .3、prediction conf .5、max area .04沿用已記錄設定。GT為原畫質模型參考，不是人工標註。所有來源差異、FPS未知與有效GT數量保留。

| 類別 | 完成片數 | 有靜態點達標 | 未達標 | DDS F1未定義 | DDS全體F1平均 |
|---|---:|---:|---:|---:|---:|
| Traffic | 7/7 | 7 | 0 | 0 | 0.641255 |
| Dashcam | 9/9 | 1 | 8 | 0 | 0.860026 |
| Drone | 13/13 | 13 | 0 | 0 | 0.540148 |

靜態選擇看得到同片完整結果，對基準有利。只在實測24點中選取，精確F1比較不使用三位小數近似。缺值保留，不以0或無限大代入；零F1目標另有標記。圖中兩方法均值及1σ只用同一批達標配對，未達標DDS仍顯示，所有影片與696品質點均在CSV／JSON。

[主比較圖PDF](static_comparison.pdf)、[逐片CSV](static_comparison.csv)、[全部696品質點](static_comparison_quality_points.csv)、[完整JSON含mean／1σ與hash](static_comparison.json)。

逐片品質圖及原始命令、來源、模型、環境、輸出hash與log見EXPERIMENT_LOG.md及各trial。AWStream原生segment replay另存補充圖，不能和本表靜態基準混稱。
