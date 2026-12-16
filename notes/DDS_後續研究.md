# DDS 後續研究查詢

目前狀態：2026-10-26 奇異果已選定 DDS；以下保留為 Related Works 候選及研究脈絡，文中的「未定案」為當時記錄。最新個人進度以 PROGRESS.md 為準。

查詢日期：2026-10-26；工具：Codex 網路查詢。主論文仍未選定，未執行程式或保存正式查證截圖。

DDS 出處品質欄位：SIGCOMM 2020 為會議論文，Journal Impact Factor／JCR 分區不適用；SIGCOMM 為 CORE2023 A*、ICORE2026 A*（2026-10-26 再次查詢 [官方排名條目](https://portal.core.edu.au/conf-ranks/11/)）。依目前作業規格符合會議出處門檻，主題適配與選題尚待確認。

## 關係判斷

直接修改 DDS、引用 DDS、以 DDS 作實驗基準是不同的關係。以下依實際來源分類，不將比較基準說成方法直接繼承，也不將他人的 DDS 實作稱為原作者正式續作。

### DDS 是否為研究起點

- 不能稱 DDS 為整個邊緣視覺分析／節省影像傳輸領域的第一篇。AWStream 與 Chameleon 已發表於 SIGCOMM 2018；DDS 為 SIGCOMM 2020。
- 本次直接讀取的作者 PDF §6 Related Work 明確討論 AWStream，也提及自己的初步設計 [63] 及較早的部分 server-driven 方案。先前搜尋擷取曾將 Related Work 顯示為 §7；引用章節時應以實際採用的 PDF 版本為準。
- 可採用的描述：DDS 是利用伺服器端 DNN 即時回饋引導影像區域補傳的代表性研究；較新方法可引用並將其作為比較基準。以上「代表性」為依後續比較研究所作的概括。
- [DDS 作者 PDF](https://kuntaidu.github.io/assets/doc/DDS.pdf)、[SIGCOMM 2018 官方錄取名單](https://conferences.sigcomm.org/sigcomm/2018/accepted-papers.html)。

### 使用者澄清：問的是 DDS 這套具體方法

- 若要引用完整 DDS 系統與具體方法，主要原始來源是 SIGCOMM 2020 的 Server-Driven Video Streaming for Deep Learning Inference。
- 若追溯其早期構想，該篇 Related Work 的 [63] 是 Chrisma Pakha、Aakanksha Chowdhery、Junchen Jiang 的 Reinventing Video Streaming for Distributed Vision Analytics（HotCloud 2018）。作者將它稱為自己的 preliminary design。
- 已核對 [USENIX 官方頁](https://www.usenix.org/conference/hotcloud18/presentation/pakha)，該研究提出讓分析伺服器決定攝影機何時及傳什麼的框架，屬 DDS 的概念前身。不要因此將 2020 的完整 DDS 具體設計與 2018 初步設計當成相同版本。
- 本輪澄清只涉及方法來源，並非改選主論文。

## DiVE（ICDCS 2025）

- 正式題目：DiVE: Differential Video Encoding for Online Edge-assisted Video Analytics on Mobile Agents。
- 正式收錄：[ICDCS 2025 官方錄取名單](https://icdcs2025.icdcs.org/accepted-papers/)；作者及研究說明見 [上海交通大學作者實驗室](https://lion.sjtu.edu.cn/lionweb/publication/publicationDetail?id=139)。
- [作者提供 PDF](https://cis.temple.edu/~jiewu/research/publications/Publication_files/DiVE.pdf)
- 方法：利用視訊編碼器動作向量辨識前景，考慮攝影機自身移動，以差異化編碼及頻寬配置支援邊緣協作偵測。
- 與 DDS 的關係：DDS 為實驗基準。作者 PDF 的 baseline 段明確說明其 DDS 版本改用逐影格傳送，與原始片段級傳送不同；因此結果不能視為原版 DDS 的原封不動重測。
- [ICORE 官方 ICDCS 條目](https://portal.core.edu.au/conf-ranks/1002/)：CORE2023／ICORE2026 均為 A，符合會議出處門檻。
- 程式碼：尚未確認官方公開程式庫；PDF 未搜尋到 GitHub 連結，不據此斷言沒有公開。

## Crucio（INFOCOM 2024）

- 正式題目：Crucio: End-to-End Coordinated Spatio-Temporal Redundancy Elimination for Fast Video Analytics。
- [IEEE 官方論文頁與摘要](https://ieeexplore.ieee.org/document/10621116/)，DOI 10.1109/INFOCOM52122.2024.10621116。
- 方法：以非對稱自動編碼器協調時間上的影格過濾及影格內／影格間壓縮，降低視覺分析的端到端延遲。
- 與 DDS 的關係：官方摘要明列 DDS 為比較方法；目前依據支持同研究問題的後續設計與實驗比較，未證實直接修改 DDS 程式或沿用其核心架構。
- [ICORE 官方 INFOCOM 條目](https://portal.core.edu.au/conf-ranks/2074/)：CORE2023／ICORE2026 均為 A*。
- 查證限制：官方搜尋擷取可取得正式摘要；直接開啟 IEEE 頁面遇到驗證頁，未取得會議版全文。搜尋另出現 2025 TMC 擴充版，本次不混用該版本內容與數字。
- 程式碼：尚未確認官方公開連結。

## TileClipper（USENIX ATC 2024）

- 正式題目：TileClipper: Lightweight Selection of Regions of Interest from Videos for Traffic Surveillance。
- [USENIX 官方頁](https://www.usenix.org/conference/atc24/presentation/chaudhary)、[正式 PDF](https://www.usenix.org/system/files/atc24-chaudhary.pdf)。
- 方法：依影像區塊位元率等資訊選擇要傳送的 tiles，降低傳輸及處理成本；含 Jetson Nano、Raspberry Pi 4B 等實測。
- 與 DDS 的關係：以 DDS 為比較基準。正式論文 p. 974 的 baseline 描述說明重新實作 DDS，改用 HEVC 與 YOLOv5s 並調整參數；§5、Fig. 11 提供直接比較。這不是 DDS 本身的新版。
- [作者程式庫](https://github.com/shubhamchdhary/TileClipper)、[資料與 artifact DOI](https://doi.org/10.5281/zenodo.11179900)。正式論文 Appendix B 提供複現資源說明。
- [ICORE 官方 ATC 條目](https://portal.core.edu.au/conf-ranks/1838/)：ICORE2026 A。
- 推薦判斷：在目前候選中，同時具備較新年份、DDS 對照、邊緣裝置與公開複現資源，值得優先讀；實際可執行性仍未驗證。

## 直接延伸 DDS 的例子：2023 年碩論

- 題目：Adaptive server-driven video streaming for real-time suspicious activity detection。
- [University of Moratuwa 官方典藏](https://dl.lib.uom.lk/items/80b9e434-5bfa-4f63-864e-5d501466fbe8/full)：標示為 S. B. Thennakoon 的 2023 年 MSc thesis。典藏於 2025 年入庫，不能當成 2025 年發表。
- 摘要明確描述延伸 server-driven streaming 至可疑活動辨識，並列出 `sampaththennakoon/dds-v2` 程式庫。
- 此為碩論，未確認符合本課程要求的期刊／頂尖會議出處，不列為可直接採用的主論文。

待辦以 PROGRESS.md 奇異果區塊為準。
