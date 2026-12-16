# AWStream原生控制器的資料重播規則

2026-11-05，在任何真實影片的原生AWStream測量之前固定。

## 範圍與原始程式

使用AWStream官方commit `c6be66fa176572e19c4be2b252a9bd5d1a3326c6`的Rust runtime。原始控制狀態機、profile索引、探測、queue monitor與TCP編解碼保留。僅將測試server限制到loopback，並在sender／receiver增加資料ID、level與payload大小的log，差異保存在 `awstream_runtime_instrumentation.patch`。官方程式已通過4個原始單元測試；8秒合成fixture另確認client/server收到242個data事件、實際由level0提升到level1。fixture數字不是模型或論文測量。

## 輸入資料

每段影片先由相同FasterRCNN／H.264設定完成24組品質profiling。原作者client.log逐批記錄的MP4 bytes可精確還原；必須驗證逐批bytes加總等於原stats，不以平均大小假造封包。

原生runtime的每個資料datum代表一個原作者15-frame編碼段（最後一段可較短）。來源CSV存實際段bytes；統計CSV存這一段由相同作者匹配規則算出的TP／FP／FN。FasterRCNN無跨段模型狀態，原編碼器每段獨立編碼，因此既有每設定／每影格結果可用於選定配置後的trace重播，無需虛構或重跑辨識。

profile使用同片完整影片的準確度／大小，屬離線full-clip profile，較理想化且可能有利於AWStream；不宣稱等同DDS作者未公開的profiling／選點腳本。保留原AWStream嚴格雙優勢的Pareto規則，按傳輸量排序，不任意挑一個MPEG點代表AWStream。

原VideoSource在最大索引前循環；CSV在實際段ID1..N後另放N+1零大小sentinel，確保所有真實段皆可傳送，不偷偷略掉最後一段。

## 執行條件

- 本機穩定、未限速的loopback連線，沒有外部server或主機全域netem變更。
- 本機Rust1.99.1的預設release原生client在單一合成datum即發生CpuFuture Canceled／queue assertion／double-free；debug對照正常。僅將futures0.1.31套件的release opt-level固定為0，其他程式維持release最佳化，合成重現測試恢復正常；詳見 `AWSTREAM_RUNTIME_DIAGNOSIS.md`。這是已觀察的編譯條件相依相容性處理，不宣稱已證明編譯器或套件內的精確根因。所有正式重播固定使用同一build與hash，不依影片調整。
- 保留原runtime的33ms資料tick，這裡是一個壓縮段的加速重播時基，不是物理相機FPS；profile速率按相同tick換算。不同影片不得另調控制常數以取得有利結果。
- 固定暖機60秒，然後取receiver下一個完整連續段ID1..N週期為測量窗口。暖機不算正式影片內容；正式窗口不可少段或重複段。
- 記錄實際接收的配置軌跡、payload、level切換與原生log；不能只因程式啟動就視為通過。若仍有變動，照實呈現，不事後改暖機時間湊成最高配置。
- 此實驗只比較相同影片的編碼media bytes與F1，不把此加速時基的延遲或kbps說成原始網路性能。

## 共用評估

正式F1由receiver實際配置對應的TP／FP／FN跨完整週期加總後計算，沿用DDS的匹配規則與閾值，不平均每秒F1。原生server自帶的每秒accuracy另存，不能混用。主要bytes為編碼media payload；Rust framing與探測的wire overhead分開記錄，避免和DDS原stats的口徑不同。

所有模型權重、來源影格、壓縮參數、class群組、profile與輸出hash皆保存。資料已獲使用者允許替代，結果必須標為變更資料、離線profile與原生控制器trace重播的復現，不能宣稱原作者精確Figure9／55%已重現。
