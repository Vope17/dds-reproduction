# DDS復現實測報告

負責人：奇異果。更新：2026-11-06。本人已確認主比較採全部24組品質曲線，加上達到每片DDS目標F1時bytes最少的靜態點，明確標為替代比較，達不到記缺值；原生AWStream重播作補充。Traffic7段及Drone13段皆完成完整流程／品質掃描；Dashcam九段基本流程全部完成，前兩段品質掃描完成，第三段掃描中。全部29段基本流程已驗證，整體29段主比較尚未完成。

## 已量測結果

同一官方預訓練FasterRCNN-ResNet101、未微調；固定clean commit，uv／TF2.10.1／CUDA11.2.2／cuDNN8.1／RTX3080。主評估沿用作者clean examine.py的vehicle／IoU.3／GT confidence.3／prediction confidence.5／max area.04。傳輸量是精確bytes，非網路Mbps；GT是模型參考輸出。

| 來源 | DDS bytes／F1 | 固定MPEG QP26 bytes／F1 | 完整品質掃描的觀察 |
|---|---|---|---|
| trafficcam_1，306張 | 3,475,616／.901 | 8,653,069／.904 | DDS在所測靜態前緣之外有收益；但QP28與DDS的.901僅是顯示四捨五入相同 |
| trafficcam_2，60張 | 576,249／.859 | 1,064,277／.858 | .7／QP34可達341,012 bytes／.861，優於此組DDS預設設定 |
| 作者來源Dashcam 7HaJArMDKgI，600張 | 49,185,562／.875 | 108,967,609／.863 | 24靜態點均未達DDS F1；此為2026重取來源，非canonical PNG |
| 作者來源Dashcam kOMWAnxKq58，600張 | 44,987,223／.873 | 95,702,336／.864 | 24組皆完成；最高靜態F1 .865028仍低於DDS .873497，達標成本記null；見dashcam_quality_kOMWAnxKq58.pdf |
| 作者來源Dashcam Cw0d-nqSNE8，600張 | 45,196,270／.858 | 95,517,792／.848 | 名稱驗證修正後完整流程通過，4 GPU程序；24組品質掃描尚未完成 |

第一段三個方法的F1與作者README範例一致。獨立新目錄重跑後，GT、兩份MPEG與DDS的輸出SHA-256全相同；沒有把快取跳過當作重跑。第二段的反例保留於報告，未只挑有利的QP26比較點。

Dashcam九段已完成的正式數字見 [基本流程表](DASHCAM_PROTOCOL_PROGRESS.md)／[CSV](dashcam_protocol_summary.csv)。每段四份輸出hash、600張覆蓋及四GPU程序均核對；固定實際模型SHA與各record一致，來源程式只以frozen graph執行影像到detections／RPN的forward inference，並未訓練或微調，見fixed_inference_audit.json。

13段替代Drone共219張，DDS F1平均.540148／population 1σ .228571，正規化bytes平均.291921／1σ .049141。原始clean為vehicle，Drone以可追溯adapter改用作者persons群組COCO[1,2,4]，不是純person；stride24不能冒稱已驗證1FPS。來源與逐片曲線見 [Drone報告](DRONE_TRIAL.md)。五段CDnet Traffic替代資料1247張皆完成GT／MPEG／DDS與24組品質掃描，[彙整CSV](cdnet_quality_summary.csv)保存全部片段，不依成效篩片。CDnet traffic在作者面積門檻後僅1個有效GT，F1波動需連同GT數解讀；見 [輸入與資料限制](TRAFFIC_REPLACEMENT_INPUTS.md)。

## 已確認的替代主比較

定義與原始答覆見 [主比較決策](MAIN_COMPARISON_DECISION.md)／decisions.json。對每片使用未四捨五入DDS F1作目標，在全部24個實測靜態點中取F1不低於目標且bytes最少者；無達標點或DDS F1未定義時記null。靜態點可能比DDS精度更高，因此比較的是達到指定目標的成本，不是聲稱DDS精度一定較高。基準可看全片結果，屬較理想的離線選擇，不代表原AWStream線上選點。

[預覽PDF](static_comparison_preview.pdf)／[逐片CSV](static_comparison_preview.csv)／[全部已完成品質點](static_comparison_preview_quality_points.csv)已涵蓋22／29段與528點。前兩段Dashcam皆沒有靜態點達標，未插值或填入100%節省。兩方法均值／1σ只用同一批達標配對，所有未達標與未定義影片仍留在資料表。

| 已完成類別 | 配對N | DDS F1平均 | 靜態點F1平均 | DDS正規化bytes平均 | 靜態點正規化bytes平均 |
|---|---:|---:|---:|---:|---:|
| Traffic | 7 | .641255 | .658940 | .275648 | .235426 |
| Drone | 13 | .540148 | .562296 | .291921 | .240317 |

這些已完成類別在此資料／固定DDS參數／最佳24點靜態基準下，未呈現原論文宣稱的普遍頻寬優勢。它們不能用來否定或宣稱重現原版AWStream的55%，因為資料、模型來源與選點方法均有已記錄差異。Dashcam其餘品質掃描完成前，不計整體29段結果。

## 原生AWStream對照的範圍

官方Rust原生controller、profile、adaptation等七個核心檔逐位元未改；四個原始測試與真實receiver週期已通過。Rust1.99預設release在最小合成datum即崩潰，只對futures套件固定opt-level=0後消除已觀察症狀，保留失敗、backtrace及build差異，見 [診斷](AWSTREAM_RUNTIME_DIAGNOSIS.md)。

依 [預先固定規則](AWSTREAM_REPLAY_PROTOCOL.md) 用完整影片離線profile、實際每15張編碼段大小與辨識TP／FP／FN重播，固定60秒暖機後取下一完整receiver週期。本機loopback／33ms加速segment時基**不等於原論文網路或物理FPS**，也不能代替DDS作者未公開的最終選點程序。它是原生控制器在明確不同條件下的測量，不足以宣稱原Figure9精確復現。

目前兩段canonical Traffic的AWStream replay分別為2,370,388 bytes／F1 .875773、119,075／.799509。第二段log顯示曾升至最高level後因queue congestion訊號降級，正式窗口為低品質；DDS F1分別.901408與.859357，故不能把低bytes直接解讀成同準確度的節省。保留完整靜態品質曲線與配置軌跡，比較精度／傳輸取捨，沒有為貼近55%而延長暖機或挑選窗口。

第一批16段（2 canonical Traffic、1 Dashcam、13 Drone）與其後CDnet五段皆完成原生重播，正常exit0。原始批次分別為 `results/awstream_batch_20261105T155632Z/run_record.json` 與 `results/awstream_batch_20261105T161809Z/run_record.json`。Drone native replay的F1均值.291302、1σ .245409，正規化bytes均值.058596、1σ .017126；相較DDS是較低傳輸量與較低精度的不同取捨，詳 [逐片配對CSV](drone_native_comparison.csv)。此重播條件下的控制器行為作補充結果，不代替主比較或原論文emulator選點。

## 證據與圖表

- [實驗總表](EXPERIMENT_LOG.md)：所有成功、失敗與執行指令的索引。
- [全部306張](FULL306_TRIAL.md)、[24組品質比較](QUALITY_PROFILE_TRIAL.md)、[第二段結果及反例](TRAFFICCAM2_TRIAL.md)、[獨立重跑](REPEATABILITY_TRIAL.md)。
- 兩段曲線：[第一段PDF](quality_profile306.pdf)、[第二段PDF](quality_profile_trafficcam2_60.pdf)；[第一段CSV](quality_profile306.csv)、[第二段CSV](quality_profile_trafficcam2_60.csv)。
- 完整run records、模型／資料／套件hash、原始log路徑均由上列報告連結，不以論文圖上估值取代測量。
- [Dashcam600張](DASHCAM600_TRIAL.md)、[Drone13段](DRONE_TRIAL.md)、[Drone逐片CSV](drone_quality_summary.csv)；所有profile含獨立PNG／PDF／SVG。
- [部分主比較圖的視覺檢查](static_preview_visual_review.json)：核對22／29段標示、配對數、兩個未達標空心星號、座標與替代比較註記；已修正右側星號裁切並複查，圖表及來源CSV／JSON快照與雜湊一同封存。此紀錄只涵蓋部分預覽，不能替代正式29段圖的審核。

## 目標符合程度

| 要求 | 目前可證明的狀態 |
|---|---|
| 使用預訓練模型執行作者實驗步驟 | 已驗證；原作者下載URL失效，採本人同意的固定官方COCO版本，保留hash與差異 |
| uv隔離環境與主機GPU推論 | 已驗證；保留舊TF1.14失敗證據，新TF2.10固定圖精度核對通過 |
| GT → MPEG → DDS，兩輪補傳 | Traffic7段、Dashcam9段、Drone13段全部已驗證，含逐影格覆蓋、GPU與補傳檢查；合法零ROI時不強制正bytes |
| 實驗可重複、記錄完整 | 第一段獨立兩次輸出hash完全一致；各輪命令、時間、版本、參數、原始log及結果已存 |
| 本人已確認的替代主比較 | 22／29段、528／696品質點已審核；保留缺值、負節省、有效GT診斷與全部曲線。正式主圖仍等剩餘7段Dashcam profile，不以原生重播取代 |
| 原生AWStream補充 | 21段原生trace重播完成，從實際receiver log重建與共同指標核對通過；作者原選點仍未知，差異明列，無需再把它當作已確認替代主比較的前置條件 |
| 完整7 Traffic／9 Dashcam／13 Drone | 未達成；29段來源共7232張與全部基本流程已驗證，Traffic7與Drone13品質掃描完成；Dashcam 2段profile完成、第三段掃描中。原資料逐項映射未確認，不能以同片數冒稱同資料 |
| 原Figure9與55%平均節省 | 尚未證明，也不以替代比較數字冒稱；使用者同意的變更條件將獨立呈現 |

資料可取得性與變更邊界見 [SOURCE_DATA_AUDIT.md](SOURCE_DATA_AUDIT.md)；具體後續項目統一在根目錄PROGRESS.md奇異果區塊。現有簡報仍使用作者論文數據，沒有混入本機結果或將本報告標為完整復現成功。

`finalize_static_comparison.py` 依本人決策審核全部7／9／13來源、24組grid、實際輸入與輸出hash、共同評估及缺值，滿29段／696點才輸出正式主報表；等待狀態在main_static_report_progress.json。`finalize_comparison.py`另審核原生補充，兩者不混稱。21項測試通過，另見runtime_validation_20261106.json。原批次第三段名稱檢查exit2已保存並修復，前兩段核驗重用後接續，見identifier_failure_recovery.json；實際程序存活由runtime_status.py核對。全部資料測量齊備仍不會自動代表原始論文條件或55%結論成立。

設定與執行來源另由 `audit_trial_settings.py` 追溯：profile YAML只含MPEG掃描，DDS設定須沿重用紀錄追到原始protocol，不能把profile預設prune值當成DDS實際值。已完成22段的24組grid、固定DDS設定、GT resolution 1／QP24、相同影格／模型／依賴／類別與adapter、執行程式／log／FFmpeg雜湊及模型綁定皆通過，詳 [trial_settings_audit.json](trial_settings_audit.json)。先前八段pending時 `--require-complete` 正確拒絕整體驗收（原始紀錄保留）；目前剩七段pending；補充批次最終匯出時會再執行完整檢查。此核驗補充原始輸入／輸出與指標審核，不取代剩餘實測。

原始protocol另有獨立的 [全29段基本設定核驗](protocol_settings_audit.json)：`audit_protocol_settings.py` 對Traffic7／Dashcam9／Drone13皆檢查完成狀態、固定DDS／GT參數、實際模型、類別／精度、依賴、程式／log與4 GPU程序及四份輸出hash，全部通過。此結果也涵蓋尚未完成24組profile的7段，與22段品質掃描核驗的範圍不同；完整主比較仍須全部696個實測點及最後的原始影格核驗。

作者評估的匹配規則也已直接核對：每個預測只問是否與任一GT重疊，每個GT另問是否與任一預測重疊，未強制一對一指派。因此TP＋FN不一定等於有效GT框數；例如第二段Dashcam的.7／QP34為TP 4148、FP 55、FN 1269、有效GT 5457，作者F1 .862370。此處保留原作者定義，沒有修改結果，證據與來源hash見 [匹配語意核驗](author_matching_semantics.json)。

圖表右側留白修正只影響呈現；源碼與22段預覽已封存，見plot_padding_revision.json。現有長時間等待程序仍使用啟動時載入的舊繪圖程式；已啟動 `revise_static_report.py` 等它結束並釋放鎖後，封存首次產物、原程序紀錄與原載入源碼，再以新版完整匯出。接續程序會要求數值CSV、所有rows／summary與首次輸出完全一致，並執行全29段設定核驗；狀態見final_report_revision_progress.json。最後仍須視覺核驗，以新匯出及其來源／產物hash為準。目前僅確認語法與實際等待路徑正常，尚未執行正式修訂，不能據此宣稱主比較已完成。
