# Drone替代資料：13段完整流程及品質掃描

2026-11-05 UTC：13段GT／MPEG／DDS與13段各24組品質profile皆驗證完成，批次正常exit0。來源為官方VisDrone VID test-dev公開ZIP，依使用者允許替代資料的決策，標為變更資料復現；原DDS使用哪13段、哪版VisDrone與精確影格映射仍未查明。

ZIP為2,293,482,321 bytes，SHA-256 `5026e6b7565557d9479d890f20a8e34b9c936a80fa8075f345f3df2c8ef6e64a`，全部CRC通過。官方17序列中，先篩有human annotation且至少24張者，再以序列名排序固定前13段；這項選擇在模型推論前完成。每24個影格索引取一張，共219張；**不能把這個索引stride直接宣稱為已驗證1FPS或每段600秒**。

## 共同方法與必要差異

保留同一官方預訓練FasterRCNN-ResNet101與DDS核心。原公開clean程式硬編碼vehicle，為Drone建立trial-local class adapter，將server輸出及評估目標改成作者Detector現成的 `persons` 群組；原始upstream不變。此群組為COCO IDs **1、2、4**，包含person／bicycle／motorcycle，不是只有COCO person。VisDrone人工annotation僅用於事前挑選來源，正式GT仍是原畫質模型輸出。

adapter、diff與hash見各trial的 `task_adapter.json`。另處理零分母：GT／預測皆空的F1為null，不當作1；有GT而無預測時F1為0。7個adapter測試通過，正常非零案例與原作者計算一致。主評估IoU .3、GT confidence .3、prediction confidence .5、max area .04。DDS可有零補傳的合法段；有要求區域卻零補傳才判失敗。

## 實測彙整

13段DDS F1平均 **.540148**，跨影片population 1σ **.228571**；相對各自GT編碼bytes的正規化傳輸量平均 **.291921**、1σ **.049141**。N=13，沒有undefined F1。這些數字只描述此替代資料與設定，不能代替原Figure9(c)。所有13段都至少存在一個所測靜態設定的F1不低於DDS；完整品質曲線與不利結果保留，不挑有利影片。

每段精確bytes／F1、同準確度靜態點、DDS預算內最佳靜態F1及逐片分析hash見 [CSV](drone_quality_summary.csv)、[JSON](drone_quality_summary.json)。每片另有PNG／PDF／SVG／CSV，檔名前綴 `drone_quality_<sequence_id>`。

來源與批次：`visdrone_download.json`、`visdrone_selection.json`、`derived_visdrone_manifest.json`、`drone_batch_progress.json`（status=validated，26 steps）、`results/drone_batch_20261105T145249Z/run_record.json`。各profile完整測量在 `results/tf210_drone_profile_<sequence_id>/run_record.json`，含模型、資料、環境、命令、輸出與log hash。

## 原生AWStream補充重播

13段皆已完成固定 [重播規則](AWSTREAM_REPLAY_PROTOCOL.md) 的原生receiver週期，另存 [配對CSV](drone_native_comparison.csv)、[完整配對JSON](drone_native_comparison.json)。每段均由原始receiver log重建完整週期，重新核對實際level、payload、編碼段與共同TP／FP／FN，不只相信run record狀態。

| 此替代Drone集合，N=13 | DDS | 原生AWStream segment replay |
|---|---:|---:|
| F1跨片平均 | .540148 | .291302 |
| F1 population 1σ | .228571 | .245409 |
| 編碼bytes／各片GT bytes，跨片平均 | .291921 | .058596 |
| 正規化bytes population 1σ | .049141 | .017126 |

AWStream重播正式窗口多停留低level；低傳輸量伴隨低F1，不能據此填寫同準確度頻寬節省。原生controller在loopback仍可能因資料生成／socket消耗時序回報queue congestion，log有實際升級與降級，未事後調整暖機取最好結果。這是離線full-clip profile、33ms整段加速trace的**補充實驗**，不等同DDS論文公平emulator的穩定網路選點，也不作論文55%已驗證的證據。完整靜態品質前緣仍分開保留，亦不冒稱原生動態控制結果。
