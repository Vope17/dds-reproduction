# DDS Related Works 查證

查詢日期：2026-10-28。第 5 頁新增第 5–6 列，與其他四篇及三篇主論文不重複；草稿待奇異果本人閱讀核對。

| 論文 | 出處品質 | 方法與資料來源 | 投影片數據及限制 |
|---|---|---|---|
| AWStream [9] | SIGCOMM 2018；CORE2023 A*，見 [官方排名](https://portal.core.edu.au/conf-ranks/11/) | [作者官方 PDF](https://awstream.github.io/paper/awstream.pdf)，§3–4：profiling 學習精度／頻寬配置，再依頻寬調整品質。Table 3（正式 p. 242，PDF 第 7 頁）：MOT16-04 profiling／MOT16-03 測試，自錄 AR 影片 office 24 秒／home 246 秒，SEC.gov logs 訓練 4 天／測試 16 天 | 摘要 p. 236：sub-second latency 與 2–6% accuracy drop，涵蓋多個應用和不同精度指標；不能說 MOT16 F1 固定降 2–6 個百分點。DDS §6 說明其差異為 profile 無法對當前畫面的特定區域做即時回饋 |
| TileClipper [13] | USENIX ATC 2024；CORE2023／ICORE2026 A，見 [官方排名](https://portal.core.edu.au/conf-ranks/1838/) | [USENIX 正式收錄](https://www.usenix.org/conference/atc24/presentation/chaudhary)、[正式 PDF](https://www.usenix.org/system/files/atc24-chaudhary.pdf)，§4、Table 1（pp. 973–974）：AICC21、DETRAC、Others、OurRec；攝影機端 Raspberry Pi 4／Jetson Nano，server RTX 2080 Ti。校準後以 tile 位元率資訊篩選傳送區域 | Table 2（p. 975）：AICC21 mean Accuracy 94.12%、mean Saving 42.23%。§4 p. 974 定義 Accuracy 為 tile 過濾後／未過濾時的偵測物件數比例，以 YOLOv5s 為參考；HEVC、QP 30、30 FPS。§5 p. 976 說明校準漏檢可能導致誤刪 tiles；比較的 DDS 改為 HEVC／YOLOv5s 並調參，不能說是原版 DDS 的原封重測 |

[9] B. Zhang, X. Jin, S. Ratnasamy, J. Wawrzynek, and E. A. Lee, “AWStream: Adaptive Wide-Area Streaming Analytics,” in *Proc. ACM SIGCOMM*, 2018, pp. 236–252, doi: 10.1145/3230543.3230554.

[13] S. Chaudhary et al., “TileClipper: Lightweight Selection of Regions of Interest from Videos for Traffic Surveillance,” in *Proc. USENIX Annual Technical Conf. (ATC)*, 2024, pp. 967–984. [Online]. Available: https://www.usenix.org/conference/atc24/presentation/chaudhary

引用序號沿用主簡報。CloudSeg [10] 仍是 DDS 實驗中的 baseline／修復構想相關引用，本次未用它作兩篇課程 Related Works。

已用 OnlyOffice 輸出第 5、14 頁檢查，完整簡報仍 20 頁。產生腳本 `drafts/奇異果/complete_dds_related.py`，輸入上版 20 頁簡報。
