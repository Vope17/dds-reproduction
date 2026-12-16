# Dashcam基本流程進度

使用固定預訓練模型做推論，未訓練／微調。九段來源全部保留；以下僅基本GT／MPEG／DDS流程，主比較仍需各24組品質設定。

| 來源ID | 基本流程 | 24組掃描 | DDS bytes | DDS精確F1 | 有效GT框 |
|---|---|---|---:|---:|---:|
| 7HaJArMDKgI | validated | validated | 49185562 | 0.875243 | 4300 |
| kOMWAnxKq58 | validated | validated | 44987223 | 0.873497 | 5457 |
| Cw0d-nqSNE8 | validated | validated | 45196270 | 0.857693 | 4996 |
| fkps18H3SXY | validated | validated | 27371215 | 0.866573 | 4424 |
| 7o5PYCeEo2I | validated | validated | 13952738 | 0.791173 | 3630 |
| 6tyFAtgy4JA | validated | validated | 48236796 | 0.881489 | 2822 |
| LF22Ybb_pyQ | validated | validated | 8406362 | 0.827417 | 2756 |
| y1OCipyZefA | validated | validated | 53260555 | 0.888637 | 2450 |
| 2LXwr2bRNic | validated | validated | 16781997 | 0.878513 | 3657 |

F1沿用作者examine：vehicle、IoU .3、GT confidence .3、prediction confidence .5、max area .04，不混用protocol.log的inline F1。bytes是編碼媒體大小，不是實體Mbps。

[CSV](dashcam_protocol_summary.csv)／[JSON含來源、模型及輸出紀錄hash](dashcam_protocol_summary.json)。此快照的running只代表run record狀態；實際程序存活另由runtime_status.py核對。
