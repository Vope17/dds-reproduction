# DDS 出處查證（奇異果）

查詢日期：2026-10-26；工具：Codex 網路查詢。奇異果已明確選定 DDS 作為自己的主論文；小組主題範圍與三篇不重複的會議確認仍以 PROGRESS.md 為準。

## 基本資訊與來源

| 項目 | 內容 | 來源 |
|---|---|---|
| 正式題目 | Server-Driven Video Streaming for Deep Learning Inference | [SIGCOMM 2020 官方議程](https://conferences.sigcomm.org/sigcomm/2020/program.html) |
| 作者 | Kuntai Du, Ahsan Pervaiz, Xin Yuan, Aakanksha Chowdhery, Qizheng Zhang, Henry Hoffmann, Junchen Jiang | 官方議程、[作者論文 PDF](https://kuntaidu.github.io/assets/doc/DDS.pdf) |
| 正式出處 | Proceedings of the Annual Conference of the ACM Special Interest Group on Data Communication on the Applications, Technologies, Architectures, and Protocols for Computer Communication（SIGCOMM 2020），pp. 557–570 | [DOI／ACM 出版入口](https://doi.org/10.1145/3387514.3405887)；頁碼亦見前次查證的正式書目記錄 |
| DOI | 10.1145/3387514.3405887 | ACM 出版入口；直接載入曾受存取限制，未以作者稿的章節編號替代 ACM 最終版頁碼 |
| 出處品質 | CORE2023 A*、ICORE2026 A*；會議論文，IF／JCR 分區不適用 | [ICORE 官方 SIGCOMM 條目](https://portal.core.edu.au/conf-ranks/11/) |
| 創新性 | 方法（系統／串流協定設計）：以伺服器端 DNN 即時回饋引導低品質初傳與重要區域高品質補傳 | 官方摘要、作者 PDF |
| 主題連結 | 邊緣攝影機與伺服器協作時，降低視覺辨識的通訊成本；此為研究內容判斷，需在小組中確認主題範圍 | 官方摘要、作者 PDF |

## 公開實作與資料

- [作者 GitHub：KuntaiDu/dds](https://github.com/KuntaiDu/dds)。README 明列與本論文的對應，提供安裝、執行、結果檢查及真實網路 implementation mode 的說明。
- README 提供資料來源資訊；實際影片及模型下載連結的可用性尚未測試。
- 目前 README 的安裝環境包含 TensorFlow GPU 1.14，可改 CPU 設定；尚未安裝相依套件、下載模型、執行評估或確認當前硬體的相容性。
- 不以 README 範例輸出當成本組已重現的結果；論文中的數字留待逐圖表整理。

## 查證界線

- 2026-10-26 閱讀①–④：保存 [作者 PDF 副本](../paper/DDS_author_2026-10-26.pdf)，共 14 頁，SHA-256 `9d8d6d0ba6dc4b5db44413dd30eab55de4ec78ffcaf61a4e3cfa1f8eaccf50a5`。已讀 Abstract、Introduction、§3.1–§3.2，並視覺檢查 PDF 第 5 頁 Figure 6；卡片採 PDF 實際頁次，不冒充 ACM 最終版印刷頁碼。
- 作者口頭說明可交叉參考 [DDS 報告逐字稿](https://kuntaidu.github.io/2020/07/30/Video,-slides,-and-scripts-for-DDS.html)；此為補充理解資料，卡片主要依據仍為作者 PDF。
- 已核對官方會議收錄、作者提供的論文、作者實作與官方會議排名。
- 2026-10-28 已補官方證據截圖 01–02，詳下表；兩頁已加入主簡報。
- 作者 PDF 與其他公開版本的章節編號曾出現差異。卡片與簡報的表號、頁碼須對照實際使用的版本，最終引用以 SIGCOMM 正式出版版本為準。
- 所有待辦集中記錄於 PROGRESS.md 的奇異果區塊。

## 2026-10-28 官方證據與引用更新

| 檔案 | 官方來源 | 證明內容 |
|---|---|---|
| [01_sigcomm2020_DDS_venue.png](01_sigcomm2020_DDS_venue.png) | https://conferences.sigcomm.org/sigcomm/2020/program.html | DDS 正式收錄於 SIGCOMM 2020 議程；題名及作者。使用 Chromium 展開 DDS 項目後截取真實頁面，非重製網頁 |
| [02_core_SIGCOMM_quality.png](02_core_SIGCOMM_quality.png) | https://portal.core.edu.au/conf-ranks/11/ | SIGCOMM 的 CORE2023 與 ICORE2026 皆 A*；保留 ICORE 頁面標題、會議名稱、年份與排名 |

同名 `.html` 保存讀取時的網頁 DOM。主簡報第 19 頁使用 01 的論文區塊裁切（`drafts/奇異果/DDS_venue_crop.png`），第 20 頁使用 02；清楚標示來源、查詢日及引用編號。頁碼與 DOI 依 [8] 書目，不宣稱出現在議程截圖。此次 ACM DOI 入口回傳 403，會議收錄採可正常讀取的官方議程佐證。摘要的「up to 59%」和作者稿 §5.2 物件偵測「55%」報告範圍不同，不互相替代。

補充引用已核對：

- [9] B. Zhang, X. Jin, S. Ratnasamy, J. Wawrzynek, and E. A. Lee, “AWStream: Adaptive Wide-Area Streaming Analytics,” in *Proc. ACM SIGCOMM*, 2018, pp. 236–252, doi: 10.1145/3230543.3230554. [作者官方 PDF](https://awstream.github.io/paper/awstream.pdf) 核對題名、作者、DOI；頁碼亦見 DDS 參考文獻 [78]。
- [10] Y. Wang, W. Wang, J. Zhang, J. Jiang, and K. Chen, “Bridging the Edge-Cloud Barrier for Real-time Advanced Vision Analytics,” in *11th USENIX Workshop on Hot Topics in Cloud Computing (HotCloud 19)*, 2019. [USENIX 官方頁](https://www.usenix.org/conference/hotcloud19/presentation/wang) 提供正式書目；CloudSeg 為此文系統名。未把 workshop 視為已符合主會議品質門檻。
- [11] ACM SIGCOMM, “ACM SIGCOMM 2020 Program.” Accessed: Oct. 28, 2026. https://conferences.sigcomm.org/sigcomm/2020/program.html
- [12] K. Du et al., “dds: Server-driven Video Streaming for Deep Learning Inference,” GitHub repository. Accessed: Oct. 28, 2026. https://github.com/KuntaiDu/dds

以上補充引用用於實驗比較、討論與證據；不等同課程 Related Works 頁面的選定、查證及整合已完成。
