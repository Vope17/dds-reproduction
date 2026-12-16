# DDS 復現實驗紀錄

負責人：奇異果。2026-11-04 起集中索引；待辦統一放在根目錄 `PROGRESS.md` 奇異果區塊。此檔記錄實際執行與查證結果，不把論文數字當作本機實測。

## 實驗索引

| 編號 | 日期 | 實際執行 | 結果與原始紀錄 |
|---|---|---|---|
| E01 | 2026-11-04 | TF1.14／CUDA10／cuDNN7，RTX3080 完整模型 | 失敗：全零輸出，另一次 cuDNN error；基本 matmul／conv 成功不足以證明完整模型正確。見 [診斷](DIAGNOSIS.md)、`inference_probe.json`／`.log` |
| E02 | 2026-11-04 | TF1.14 CPU，作者前15張，GT／MPEG／DDS | 通過：DDS 146945 bytes／F1 .870。見 [第一批紀錄](FIRST_TRIAL.md)、[整理資料](first_trial_summary.json)、`results/cpu_first15/` |
| E03 | 2026-11-04 | TF2.10 同圖 CPU／GPU 精度對照 | 預設 TF32 差異未過1e-4；停用後通過，最大框差3.58e-7、分數差1.85e-6。見 [核對](tf210_cpu_gpu_comparison.json)、`diagnostics/tf32_*`、CPU／GPU推論JSON與log |
| E04 | 2026-11-04 | TF2.10 GPU，作者前15張，GT／MPEG／DDS | 通過：三方法 bytes／F1 與E02相同，DDS補傳49479 bytes。見 [GPU紀錄](TF210_TRIAL.md)、[整理資料](tf210_trial_summary.json)、`results/tf210_gpu_first15/` |
| E05 | 2026-11-04 | TF2.10 GPU，作者全部306張，GT／MPEG／DDS | 通過：DDS 3475616 bytes／F1 .901；MPEG QP26 8653069／.904、QP36 2370388／.876。見 [306張報告](FULL306_TRIAL.md)、[完整run record](full306_run_record.json) |
| E06 | 2026-11-04 | TF2.10 GPU，306張，24組品質profile | 測量／輸出驗證完成；外層launcher因執行中編輯而exit2另記。見 [完整比較](QUALITY_PROFILE_TRIAL.md)、CSV／PDF及run record；未宣稱完整AWStream |
| E07 | 2026-11-04 | 作者trafficcam_2全部60張，GT／MPEG／DDS | 正常exit0；DDS576249 bytes／F1 .859，見 [第二段報告](TRAFFICCAM2_TRIAL.md)、trafficcam2_run_record.json |
| E08 | 2026-11-04 | 306張新目錄完整獨立重跑 | 正常exit0；四份輸出的SHA-256與第一次全相同，見 [重跑核對](REPEATABILITY_TRIAL.md)、repeatability306.json |
| E09 | 2026-11-05 | 作者原始影片URL查核 | 已檢查19列未標排除候選，記錄失效、靜態影片及目前直播；見 [原始資料查核](SOURCE_DATA_AUDIT.md)、author_video_catalog.json |
| E10 | 2026-11-05 | 原始dashcam 7HaJArMDKgI前10分鐘下載及1FPS抽幀 | 取得4K原片978014371 bytes、600張原尺寸PNG並逐檔hash，與canonical PNG分開保存；見source_download_7HaJArMDKgI.json、derived_7HaJArMDKgI_manifest.json |
| E11 | 2026-11-05 | trafficcam_2的24組品質profile | 正常exit0；發現靜態.7／QP34為341012 bytes／F1 .861，優於DDS預設的576249／.859；反例與全體CSV／PDF已保存 |
| E12 | 2026-11-05 UTC | 重新取得原始dashcam，600張／1FPS／4K，GT／MPEG／DDS及24組profile | 全部驗證完成；DDS49,185,562 bytes／F1 .875，24靜態點皆未達DDS F1。見 [行車報告](DASHCAM600_TRIAL.md) |
| E13 | 2026-11-05 UTC | VisDrone ZIP／CRC／來源取樣、13段完整流程與各24組profile | 全26步正常exit0；固定13序列共219張，DDS F1跨片mean .540148／1σ .228571。person群組、adapter與空值限制見 [Drone報告](DRONE_TRIAL.md)、[逐片CSV](drone_quality_summary.csv) |
| E14 | 2026-11-05 UTC | 五段CDnet Traffic替代輸入與GPU批次 | 1247張完成CRC／逐張hash與題材視覺檢查，推論／profile批次已啟動；見 [輸入說明](TRAFFIC_REPLACEMENT_INPUTS.md)、cdnet_batch_progress.json，不將資料備妥當作測量完成 |
| E15 | 2026-11-05 UTC | AWStream局部Rust工具鏈、原始單元測試、原生合成fixture | 原始4個測試通過，debug合成fixture242事件、level0→1；release初版真實重播失敗另記E16。見awstream_build.json／awstream_fixture.json |
| E16 | 2026-11-05 UTC | AWStream release崩潰重現與單變數診斷 | 同一真實重播連續失敗兩次，最小1000-byte合成也失敗；debug對照及僅futures opt-level=0的release通過，原始核心檔不變；完整失敗二進位／backtrace見 [診斷](AWSTREAM_RUNTIME_DIAGNOSIS.md) |
| E17 | 2026-11-05 UTC | 固定規則的真實原生AWStream trace重播 | 第一批16段全數完成exit0，另完成CDnet highway；兩段canonical Traffic分別2,370,388 bytes／F1 .875773及119,075／.799509。從實際receiver log重算配對，Drone13段native F1 mean .291302；低bytes伴低F1，作補充而非同準確度55%結論。規則與差異見 [重播規則](AWSTREAM_REPLAY_PROTOCOL.md)、[Drone配對](drone_native_comparison.csv) |
| E18 | 2026-11-05 UTC | 九段作者city-drive來源固定清單與取得 | 前4段各600張已驗證，其餘依清單序列下載／抽幀中。原始plan快照及時間欄訂正保留，詳dashcam_acquisition_plan.json、dashcam_acquisition_progress.json與results批次，未依模型結果選片 |
| E19 | 2026-11-06臺灣 | 已完成profile的有效GT診斷與圖表 | 不變更主指標；加入eligible GT框／影格數與面積排除比例。CDnet traffic的37個參考框僅1個通過面積門檻，F1在設定間0..1波動；保留全曲線與該片，見TRAFFIC_REPLACEMENT_INPUTS.md。Drone13段診斷與報表已重建 |
| E20 | 2026-11-06臺灣 | 完整後續序列程序 | 已啟動，等現有Traffic GPU批次及九段Dashcam來源完成才接續；full_pipeline_progress.json及results/full_pipeline_*保存每步狀態／命令／PID／log hash。不重啟前置工作、不併跑GPU，不自動宣告原論文或55%復現完成 |
| E21 | 2026-11-06臺灣 | 第二段Dashcam及第三段名稱檢查故障 | kOMWAnxKq58全部600張完成，DDS44,987,223 bytes／作者F1 .873、GPU4程序；原批次第三段Cw0d-nqSNE8在17:22 UTC名稱檢查exit2，未建立推論trial。原始batch、log、監控失敗及修復證據見identifier_failure_recovery.json |
| E22 | 2026-11-06 07:11 UTC起 | 統一名稱規則後接續 | 真實CLI失敗→通過、全九段trial／報表名稱與拒絕危險路徑字元的21測試通過；不改模型或方法。前兩段hash核驗重用，第三段07:32 UTC完整流程／4 GPU程序驗證，DDS45,196,270 bytes／正式F1 .858，後續接續。監控與主報表等待已恢復；runtime_status.json由實際/proc命令／狀態確認存活，不憑舊session ID或狀態檔判斷 |
| E23 | 2026-11-06 | Dashcam七段基本流程及固定推論模型查核 | 七段各600張、四方法／4 GPU程序／輸出hash皆驗證，實際模型與各record的SHA一致；作者Detector只載入frozen graph做forward inference。見fixed_inference_audit.json、dashcam_protocol_summary.csv／json及DASHCAM_PROTOCOL_PROGRESS.md；第八段推論中，24組掃描仍僅第一段完成，不混稱訓練或完整主比較 |
| E24 | 2026-11-06 09:08 UTC | 全部29段基本流程完成、設定與重用來源核驗 | Dashcam 9／9基本流程皆通過四方法／4 GPU程序／600張與輸出hash核驗，與Traffic7／Drone13合計29段；dashcam_protocol_summary.json重建完成。品質掃描仍21／29段，第二段Dashcam執行中。audit_trial_settings.py檢查21份完成profile的24組grid，沿重用鏈核對原DDS參數、GT設定、相同影格／模型／依賴／類別及adapter；程式／log／FFmpeg hash與模型綁定皆一致，8份pending保留。--require-complete於缺8份時正確拒絕（exit1），最終補充匯出會重跑此核驗；結果見trial_settings_audit.json，不把基本流程完成當成主比較完成 |
| E25 | 2026-11-06 | 全29段原始protocol設定核驗與預覽視覺核對 | audit_protocol_settings.py對Traffic7／Dashcam9／Drone13全部通過固定DDS／GT參數、模型／類別／精度、依賴、實際程式／log與四方法GPU／輸出hash檢查；命令、時間、Python與來源hash見protocol_settings_audit.json。另視覺核對21段主預覽的部分標示、未達標星號、座標／圖例與替代比較註記，結果及圖表hash見static_preview_visual_review.json。均不替代尚未完成的8段品質掃描或正式圖審核 |
| E26 | 2026-11-06 | 第二段Dashcam全部24組品質設定與22段主預覽 | tf210_profile_dashcam_kOMWAnxKq58_600驗證完成，單片分析exit0；DDS F1 .873497，高於24靜態點最高.865028，主比較選點為null且與獨立分析一致。預覽22段／528點、設定與重用核驗22段通過；第三段接續。新增dashcam_quality_kOMWAnxKq58曲線與精確資料。修正預覽右星號裁切並封存22段完整快照、舊源碼；正式等待程序結束後需新版重新匯出，見plot_padding_revision.json |
| E27 | 2026-11-06 | 作者評估匹配語意核驗 | 直接檢查並執行當次examine函式；預測與GT分別做any-overlap，沒有一對一指派。第二段.7／QP34的TP4148、FP55、FN1269、已匹配GT4188、有效GT5457；TP＋FN5417不等於GT5457，matchedGT＋FN則一致。保留作者F1 .862370及所有量測；證據見author_matching_semantics.json |
| E28 | 2026-11-06 | 修正版正式報表接續程序 | revise_static_report.py已啟動，鎖定原waiter PID／啟動時間與原／新源碼hash；等其完成並釋放鎖，才封存原產物與源碼，再完整新匯出，強制數值CSV／rows／summary不變及全29段設定核驗。bash與Python語法檢查通過，主機/proc確認新worker、原waiter與GPU批次皆存活；目前尚在等待，正式匯出分支及最後視覺核驗未執行。見final_report_revision_progress.json、report_revision_validation.json |
| E29 | 2026-11-07臺灣 | 全29段測量與原生補充完成 | Dashcam GPU批次16:50 UTC完成，五個後續phase均exit0，全部補充與審核於17:00 UTC結束；主報表修訂於16:52 UTC完成。完整696點、29段receiver與三類正式圖已產生；本機/proc確認所有原長批次正常結束，沒有把殘留lock當成仍在運算 |
| E30 | 2026-11-07臺灣 | 最終圖表與報表版本對齊 | 封存並修正native圖的零分點裁切與圖例遮擋，CSV／29配對列／summary與原版完全一致。15份早期曲線以目前產生器重建，全部測量、正規化與選點逐項不變；源碼、圖表與原版保留於native_plot_revision.json及curve_report_refresh.json所列archive |
| E31 | 2026-11-07臺灣 | 完整數值、重複性與視覺驗收 | verify_final_results.py第一次在CSV選填欄位比較失敗，封存source／log後修正；第二次完整exit0。重核7,232張PNG、模型／輸出hash、696點、29receiver週期，從辨識輸出重算487個選中segment；29份分析與CSV／圖檔、原生二進位／七核心、五phase log皆通過。306張兩次獨立四輸出SHA仍一致；主圖、補充圖與29曲線視覺檢查通過。證據見final_acceptance.json、final_visual_review.json、repeatability_current_audit.json與COMPLETION_AUDIT.md；原Figure9／55%未宣稱重現 |

## E05 的執行紀錄

指令（專案根目錄、可見GPU的主機）：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh protocol-full-tf210
```

此次使用 `run_recorded_trial.py` 自動記錄：

- 開始／結束UTC時間、各步完整命令、工作目錄、return code。
- 實際 Python／TensorFlow 版本、執行檔、作業系統、局部CUDA／cuDNN來源與校驗、FFmpeg版本、精度環境變數。
- 作者commit與tracked diff、模型／requirements lock／設定／資料manifest／FFmpeg相容層的SHA-256。
- 原始 `prepare.log`、`protocol.log`、`evaluation.txt`；每個方法的輸出SHA-256、影格覆蓋、精確bytes與作者評估F1。
- 正常結束須另外確認四個輸出完整涵蓋306張、四個作者程序建立GPU裝置、DDS補傳大於零，並檢查子程序traceback；不能只憑 `entrance.py` exit0。

完整原始輸出在 `results/tf210_gpu_all306/`。該目錄依 `.gitignore` 排除，避免把大型資料與中間產物加入版本控制；完成後另保存可版本控制的摘要。保留失敗記錄，新的正式重跑使用新trial名稱。

## 與論文的比較邊界

固定官方 FasterRCNN-ResNet101 COCO 2018-01-28，模型SHA-256見各次紀錄；未微調。GT是作者流程的模型參考輸出，非人工標註。F1取作者 `examine.py`（vehicle、IoU .3、GT confidence .3、prediction confidence .5、max area .04），勿混用 `stats` 的inline F1。

硬體與runtime不同於論文，使用FFmpeg9相容層；本機測試尚不代表原作者權重逐位元一致。MPEG不等於AWStream；306張是單一作者樣本，不能用來宣稱已復現三類資料的55%平均節省、完整Figure9或網路延遲。

## AWStream來源查核

2026-11-04：`git ls-remote --heads https://github.com/KuntaiDu/dds.git` 證實官方另有 `baselines` 分支，HEAD `e22107a4ec43f7b18c344634caf9692aa9d2550c`；已另取稀疏副本查核；其README明確寫固定一組resolution／QP的MPEG模式作為AWStream模式入口，但尚未找到產生traffic.txt內AWStream結果的完整profiling／選擇程序。原本 `clean` 的入口只實作GT／MPEG／DDS。

原始來源：[DDS官方repo](https://github.com/KuntaiDu/dds)、[DDS作者稿§5.1–5.2](https://kuntaidu.github.io/assets/doc/DDS.pdf)、[AWStream官方repo](https://github.com/awstream/awstream)。後續實作與參數必須依來源核對，不能把任意壓縮參數掃描直接命名為AWStream。

資料擴充紀錄（2026-11-04）：同一clean commit另有trafficcam_2，已下載60張原始PNG共94,063,868 bytes，逐檔Git blob SHA-1一致並另記SHA-256，見 [trafficcam2_data_manifest.json](trafficcam2_data_manifest.json)。未替換成其他來源影片；PNG來源FPS仍未查證。

## 報表與重取原始資料

綜合結果見 [REPRODUCTION_REPORT.md](REPRODUCTION_REPORT.md)。兩段各24組品質profile均輸出PNG／PDF／SVG／CSV，主結果使用作者prediction confidence .5，另存.3敏感度分析；未四捨五入F1、TP／FP／FN均保存。報表環境獨立鎖定於requirements-report.lock，不更動推論環境。

E12命令：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh recorded-tf210 --trial tf210_dashcam_7HaJArMDKgI_600 --frames 600 --source-video author_dashcam_7HaJArMDKgI_1fps --data-root reproduction/奇異果_DDS/runtime/author-data
```

原片重取與抽幀工具分別為download_author_video.py及extract_author_video.py。每張抽幀PNG的hash與來源URL、下載版本、codec、取樣命令及時間都記於manifest；目前直播不可當作當年錄影。失效來源已先告知使用者，其後依本人明確許可建立同類替代資料並分開標示。所有具體後續仍只在根目錄PROGRESS.md記錄。
