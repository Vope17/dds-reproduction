# 第二段作者樣本測試

整理日期：2026-11-05。作者trafficcam_2全部60張原始PNG（94,063,868 bytes），已比對固定clean commit的Git blob SHA-1，另存SHA-256，見 [資料manifest](trafficcam2_data_manifest.json)。沒有以其他影片替換。此組PNG來源FPS仍未查證。

使用相同官方預訓練權重、TF2.10 GPU環境與作者GT／MPEG／DDS設定，四個輸出皆完整涵蓋frame0..59，四個作者程序皆建立GPU裝置，整段命令正常exit0。完整命令、時間、hash與設定見 [trafficcam2_run_record.json](trafficcam2_run_record.json)。

| 方法 | 精確傳輸bytes | F1（作者examine.py） |
|---|---:|---:|
| DDS | 576,249 | .859 |
| MPEG resolution .8／QP26 | 1,064,277 | .858 |
| MPEG resolution .8／QP36 | 329,849 | .830 |

GT編碼量1,569,466 bytes。DDS第一輪329,849 bytes、第二輪246,400 bytes，確實完成區域補傳。評估沿用clean程式：vehicle、IoU .3、GT confidence .3、prediction confidence .5、max area .04；GT是模型參考，不是人工標註。

此固定QP26比較下，DDS傳輸量較低且F1略高；仍不把MPEG單點稱為完整AWStream，不與不同設定的作者baselines歷史數字直接排名。這是第二段作者樣本的功能與結果驗證，尚不足以代表Figure9的七段Traffic、九段Dashcam與十三段Drone。

原始資料與執行記錄：`results/tf210_gpu_trafficcam2_all60/`，含 `run_record.json`、`trial_manifest.json`、`protocol.log`、`evaluation.txt` 與 `workspace/`。

## 完整品質掃描的反例

第二段24組品質設定亦已完成，見 [run record](quality_profile_trafficcam2_run_record.json)、[CSV](quality_profile_trafficcam2_60.csv)、[分析JSON](quality_profile_trafficcam2_60_analysis.json)、[PDF圖](quality_profile_trafficcam2_60.pdf)。

![第二段影片品質曲線](quality_profile_trafficcam2_60.png)

| 方法／設定 | bytes | TP | FP | FN | 未四捨五入F1 |
|---|---:|---:|---:|---:|---:|
| DDS預設 | 576,249 | 1109 | 28 | 335 | .859356838 |
| 全畫面resolution .7／QP34 | 341,012 | 1110 | 26 | 332 | .861132661 |
| 全畫面resolution .8／QP32 | 521,103 | 1113 | 15 | 343 | .861455108 |

完整掃描後，確實存在傳輸更少且F1略高的靜態設定。不能只挑QP26單點而宣稱DDS在此片優於整條品質前緣，也不能因為此結果不利於DDS就改設定或刪除。這與第一段結果不同，說明目前兩段樣本不足以重現或否定論文跨影片平均55%的結論。
