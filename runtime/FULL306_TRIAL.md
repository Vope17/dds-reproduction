# 全部306張作者樣本測試

2026-11-04：TF2.10 GPU 的 GT → MPEG → DDS 全部完成，四個輸出均覆蓋 frame 0..305，四個作者程序皆建立RTX3080裝置。完整自動紀錄見 [full306_run_record.json](full306_run_record.json)。

| 方法 | 傳輸bytes | 相對GT傳輸量 | F1（clean examine.py） | 作者README範例F1 |
|---|---:|---:|---:|---:|
| MPEG QP36 | 2,370,388 | 0.13942 | 0.876 | 0.876 |
| MPEG QP26 | 8,653,069 | 0.50895 | 0.904 | 0.904 |
| DDS | 3,475,616 | 0.20443 | 0.901 | 0.901 |

GT參考傳輸量17,001,767 bytes；DDS第一輪2,370,388 bytes，第二輪1,105,228 bytes。此處正規化分母取上游GT流程的QP24／resolution1.0編碼量，不是原始PNG總量，也不是網路Mbps。

DDS比此固定MPEG QP26設定少用59.83%的bytes，但F1為.901對.904，不能據此宣稱「相同或更高F1」或已復現論文55%跨影片平均節省。原作者README顯示的傳輸量為3474、8652、2369 KB，本機為3475、8653、2370 KB（相同顯示方式）；不同FFmpeg／平台仍有細微編碼差異。

模型、環境與參數沿用 [TF210_TRIAL.md](TF210_TRIAL.md)。F1採clean examine.py：vehicle、IoU.3、GT confidence.3、prediction confidence.5、max area.04。作者baselines分支的examine.py使用prediction confidence.3，new_examine.py則為.5；後續比較會保留兩者的獨立標籤，不能混合結果。

實際主機時間：2026-11-04T14:50:37.853709+00:00 至 2026-11-04T14:54:04.724516+00:00。此時間包含資料準備、程序與模型載入、編解碼及評估，非GPU推論latency benchmark。

原始記錄：`results/tf210_gpu_all306/run_record.json`、`protocol.log`、`evaluation.txt`、`workspace/stats`、`workspace/configuration.yml`、`workspace/results/`。原始輸出與log依.gitignore保留於本機，可版本控制摘要為本頁及full306_run_record.json。

目前證明作者單片clean範例可重現；Figure9(a–c)的三類完整影片、AWStream設定選擇及1σ跨影片分布仍未完成。原始來源：[DDS官方README](https://github.com/KuntaiDu/dds)、[官方baselines說明](https://github.com/KuntaiDu/dds/tree/baselines)。
