# DDS 復現實測報告

負責人：奇異果。更新：2026-11-07（Asia/Taipei）。**已完成本人同意的變更條件復現**：7 Traffic／9 Dashcam／13 Drone，全部29段、7,232張影格、各24組品質設定共696點，以及29段原生AWStream補充重播。數值與圖表驗收皆通過。這個完成範圍不等於原始資料、原版AWStream選點或原論文55%結果的精確重現。

## 實驗條件與來源

使用相同固定的官方 FasterRCNN-ResNet101 COCO 2018-01-28 frozen graph，沒有訓練或微調。作者權重原下載點失效；本人已同意採固定官方預訓練版本，不以作者檔案逐位元相同為前置條件。模型SHA-256為 `cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5`。

作者程式為clean commit `1bf6dae64f65b91606321ae7b60c1ce7abb849a1`；tracked source未改。以可追溯trial-local adapter設定Drone類別與零分母處理。uv／Python3.10.21／TensorFlow2.10.1／CUDA11.2.2／cuDNN8.1.0.77，RTX3080 10GiB；停用TF32。舊TF1.14完整GPU圖失敗與新環境核對都保留在 [診斷](DIAGNOSIS.md)與 [GPU驗證](TF210_TRIAL.md)。

| 類別 | 資料 | 影格數 | 與原論文的差異 |
|---|---|---:|---|
| Traffic，7段 | 兩段作者canonical PNG＋五段事前固定的CDnet序列 | 1613 | CDnet為替代資料；部分來源實際FPS未驗證，原生尺寸保留 |
| Dashcam，9段 | 作者列出的九個city-drive URL，固定前600秒、1FPS、最高可取得原生尺寸 | 5400 | 2026重新取得的編碼與原始切片映射未證實相同；包含不同原生解析度 |
| Drone，13段 | VisDrone VID test-dev中事前固定的13序列、stride24 | 219 | 替代序列；stride24不冒稱已驗證物理1FPS；沿用作者persons群組COCO[1,2,4]，含人、自行車與機車 |

來源、事前選片與取樣規則、下載／CRC／影格hash見 [來源查核](SOURCE_DATA_AUDIT.md)、[Traffic資料](TRAFFIC_REPLACEMENT_INPUTS.md)、[Drone資料與結果](DRONE_TRIAL.md)及各manifest。沒有依辨識成果移除影片。

DDS沿用已核對的固定clean設定：低／高resolution均.8、QP36／26、batch15、RPN enlarge0、prune.5、objfilter IoU.3、size_obj.01；GT為resolution1／QP24。GT是原畫質模型參考輸出，**不是人工標註**。作者examine評估使用GT confidence.3、prediction confidence.5、IoU.3、max area.04。傳輸量是編碼媒體bytes，不是實體網路Mbps；不混用protocol.log的inline F1。

作者匹配允許多個框對應，未強制一對一指派；TP＋FN不一定等於有效GT框數。已保留原定義並用實際輸出核對，見 [匹配語意](author_matching_semantics.json)。CDnet traffic在面積門檻後只有1個有效GT，DDS F1=0；這個稀少樣本及完整0..1品質曲線仍保留，不能視為穩定成效。

## 本人確認的替代主比較

定義與原答覆見 [決策](MAIN_COMPARISON_DECISION.md)。每片在全部24個實測靜態設定（resolution .8／.7／.5 × QP26、28、30、32、34、36、38、40）中，取**未四捨五入F1至少達到DDS、bytes最少**的點。無達標點或目標未定義時記null，不插值、不計無限大或100%節省。這個基準看得到全片結果，屬離線最佳選擇，不稱為原版AWStream選點。

| 類別 | 片數／影格數 | DDS F1 mean ± population 1σ | DDS bytes／GT bytes mean ± 1σ | 靜態達標片數 |
|---|---:|---:|---:|---:|
| Traffic | 7／1613 | 0.641255 ± 0.283519 | 0.275648 ± 0.094036 | 7／7 |
| Dashcam | 9／5400 | 0.860026 ± 0.029602 | 0.287450 ± 0.021335 | 1／9 |
| Drone | 13／219 | 0.540148 ± 0.228571 | 0.291921 ± 0.049141 | 13／13 |

所有均值先逐片計算再平均；1σ是跨影片的population standard deviation，不是信賴區間或多次重跑誤差。下表兩方法只使用同一批有靜態點達標的配對；Dashcam的N=1不能代表全9片。

| 類別 | 配對 N | DDS F1 | 靜態 F1 | DDS bytes／GT bytes | 靜態 bytes／GT bytes |
|---|---:|---:|---:|---:|---:|
| Traffic | 7 | 0.641255 | 0.658940 | 0.275648 | 0.235426 |
| Dashcam | 1 | 0.827417 | 0.834445 | 0.286477 | 0.358222 |
| Drone | 13 | 0.540148 | 0.562296 | 0.291921 | 0.240317 |

達標的21片中，DDS媒體bytes較少5片、較多16片；另8片均為Dashcam，24點都未達DDS F1，故不計成本節省比率。唯一可配對Dashcam `LF22Ybb_pyQ`：DDS 8,406,362 bytes／F1 .827417，靜態.8／QP32為10,511,654／.834445；DDS成本少20.028%，只適用這一片與此離散基準。

Traffic與Drone在這組替代資料／固定DDS參數／最佳24點靜態基準下，沒有呈現普遍頻寬優勢。Dashcam有8片的DDS精度超過所有測得靜態點。這些結果不能用來宣稱已重現或否定原版AWStream的55%，因為資料與選點條件不同。

[正式主圖PDF](static_comparison.pdf)／[PNG](static_comparison.png)、[29片CSV](static_comparison.csv)、[全部696點CSV](static_comparison_quality_points.csv)、[完整JSON含精確數字及hash](static_comparison.json)。主JSON的native配對計數未在該次靜態審核中檢查，不能把其中的0解讀成缺少重播；實際29段原生結果見下節。

## 原生AWStream補充測試

原生controller、profile、adaptation等七個核心檔與官方來源逐位元一致；原始4個Rust測試通過，使用同一對已校驗二進位。原始release崩潰可重現，採僅對futures固定opt-level0的相容設定，保留失敗、backtrace與建置差異，未宣稱已確定編譯器根因；見 [診斷](AWSTREAM_RUNTIME_DIAGNOSIS.md)。

依 [預先固定規則](AWSTREAM_REPLAY_PROTOCOL.md)，使用全片離線profile、實測15張編碼段大小，固定60秒暖機後取下一完整receiver週期；unlimited loopback與33ms加速segment時基不等於物理FPS或原論文網路。這是controller的segment trace replay，不是線上端到端DNN效能或缺失的原作者Figure9選點程序。

| 類別 | N | DDS F1 mean | Native replay F1 mean | DDS正規化bytes mean | Replay正規化bytes mean |
|---|---:|---:|---:|---:|---:|
| Traffic | 7 | 0.641255 | 0.642824 | 0.275648 | 0.190485 |
| Dashcam | 9 | 0.860026 | 0.777011 | 0.287450 | 0.075749 |
| Drone | 13 | 0.540148 | 0.291302 | 0.291921 | 0.058596 |

較低bytes常伴隨較低F1，不能直接解讀成同準確度的節省。29段皆保留；全部receiver log重建、487個實際選中segment的TP／FP／FN已重新對照原始辨識輸出。圖表為 [補充PDF](changed_data_comparison.pdf)／[PNG](changed_data_comparison.png)、[逐片CSV](changed_data_comparison.csv)、[JSON](changed_data_comparison.json)。

## 驗收與重複性

- [最終數值驗收](final_acceptance.json)：重新校驗7,232張實際PNG、模型與所有輸出hash、696點及精確F1／選點、29個receiver週期；重算487個選中segment；核對29份曲線與所有正式CSV、原生核心檔／二進位、五個pipeline phase的exit0與原始log hash。
- [設定核驗](trial_settings_audit.json)與 [原始protocol核驗](protocol_settings_audit.json)：全29段通過固定參數、類別、GPU／精度、快取來源與執行檔／log檢查。
- [視覺核驗](final_visual_review.json)：正式主圖、補充圖與29張逐片曲線；修正星號／零分點裁切與圖例遮擋。主報表新舊CSV完全一致，原版、源碼與修正版均留存。
- [獨立重跑的當前核對](repeatability_current_audit.json)：同一306張、模型與環境，兩次獨立運算四份輸出SHA完全一致，第二次沒有重用推論。固定一張圖的CPU／GPU框及分數差通過1e-4，並有實際GPU卷積證據；不擴張為所有影片的CPU／GPU逐位元等價。
- 數值驗收器第一次因CSV選填欄位比較錯誤停止，修正後完整通過；失敗程式與log已封存。未修改實驗數值。

所有命令、UTC時間、版本、設定、來源、輸出hash及成功／失敗log由 [實驗索引](EXPERIMENT_LOG.md)與各run_record連結。15份早期曲線以目前版本重建，逐項數值與原版相同；舊版保留於curve_report_refresh.json所列archive。runtime的 [執行說明](README.md)提供重新驗收與獨立重跑入口。

**結論：已完成經本人同意的變更條件實驗與驗收；原始資料／原始選點程序的精確Figure9與55%平均節省沒有被證明。** 現有合併簡報仍是作者論文數字，本次未將復現結果混入共同簡報。
