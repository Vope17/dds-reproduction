# DDS 復現執行區

更新：2026-11-07（Asia/Taipei）。**已完成本人同意的變更條件復現與驗收**：7 Traffic／9 Dashcam／13 Drone，7,232張影格、696個品質點、29段原生AWStream補充重播。這是固定官方預訓練模型的推論實驗，沒有訓練或微調。

## 結果入口

- [完整實測報告](REPRODUCTION_REPORT.md)：條件、資料差異、結果與限制。
- [正式主比較PDF](static_comparison.pdf)、[29片CSV](static_comparison.csv)、[全部696品質點](static_comparison_quality_points.csv)。
- [原生AWStream補充PDF](changed_data_comparison.pdf)與 [CSV](changed_data_comparison.csv)。
- [最終數值驗收](final_acceptance.json)、[視覺驗收](final_visual_review.json)、[設定核驗](trial_settings_audit.json)。
- [實驗紀錄索引](EXPERIMENT_LOG.md)：成功、失敗、命令、時間、版本、hash與原始log。

主比較依本人決策，取24個實測靜態點中F1至少達到DDS的最低bytes點；達不到記null，完整品質曲線保留。原生segment replay為補充。原資料、硬體／runtime與原作者AWStream選點存在明列差異，未宣稱精確重現原Figure9或55%。

## 固定環境與方法

| 項目 | 本次設定 |
|---|---|
| 作者DDS | clean commit `1bf6dae64f65b91606321ae7b60c1ce7abb849a1`，tracked source未修改 |
| Python／套件 | uv管理；Python3.10.21、TensorFlow2.10.1；requirements-tf210.lock |
| 局部GPU runtime | CUDA11.2.2、cuDNN8.1.0.77、RTX3080 10GiB，TF32關閉 |
| 模型 | TensorFlow官方FasterRCNN-ResNet101 COCO 2018-01-28，固定frozen graph，未微調 |
| 模型SHA-256 | `cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5` |
| DDS | resolution .8／.8，QP36／26，batch15，prune.5，RPN enlarge0 |
| 主評估 | 作者examine，GT confidence.3、prediction confidence.5、IoU.3、max area.04 |
| 品質曲線 | resolution .8／.7／.5 × QP26、28、30、32、34、36、38、40 |
| 報表環境 | 獨立.venv-report，requirements-report.lock |

GT為原畫質模型參考，不是人工標註。Drone沿用作者persons群組COCO[1,2,4]，含自行車與機車；trial-local adapter與零分母政策均有來源hash。FFmpeg9相容層只轉換舊版vsync參數。資料／模型／下載／環境來源分別保存在各manifest、bootstrap_tf210.json及run_record；不能只搬移.venv就當成完整環境重建。

## 重新驗收與獨立重跑

在專案根目錄，以現有環境重新核對所有數值、實際輸入／輸出與receiver log（不啟動GPU推論）：

```sh
reproduction/奇異果_DDS/runtime/.venv-report/bin/python reproduction/奇異果_DDS/runtime/verify_final_results.py
```

它產生新的final_acceptance.json及保留時間戳的results紀錄。最終圖表的人工視覺檢查另存final_visual_review.json。

使用新trial名稱，獨立重跑作者306張GT／MPEG／DDS（需主機GPU）：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh recorded-tf210 --trial user_repeat306_01 --frames 306
```

已有同名trial時拒絕覆寫；每輪保存命令、版本、參數、log、hash與輸出覆蓋。已完成的兩次獨立重跑證據見 [REPEATABILITY_TRIAL.md](REPEATABILITY_TRIAL.md)。

在可見主機程序的環境核對批次狀態：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh data-status
```

本次GPU批次、主報表及修訂接續程序皆已正常結束。來源與測量未變更時，勿重複啟動已完成的序列程序；新實驗採新trial ID。

## 資料、來源與歷史診斷

來源見 [SOURCE_DATA_AUDIT.md](SOURCE_DATA_AUDIT.md)、[Traffic資料](TRAFFIC_REPLACEMENT_INPUTS.md)、[Drone資料](DRONE_TRIAL.md)與derived_dashcam_manifest.json；canonical PNG、重取原始URL與替代序列分開標示，原始切片映射未知的限制保留。

原生AWStream核心七檔未改、四個原始測試通過；實際使用futures opt-level0相容設定。離線profile、固定暖機與加速loopback條件見 [AWSTREAM_REPLAY_PROTOCOL.md](AWSTREAM_REPLAY_PROTOCOL.md)，失敗與差異見 [AWSTREAM_RUNTIME_DIAGNOSIS.md](AWSTREAM_RUNTIME_DIAGNOSIS.md)。

舊.venv／activate.sh（TF1.14／CUDA10）保留作診斷；其完整GPU圖失敗，當前有效環境為.venv-tf210／activate-tf210.sh。見 [DIAGNOSIS.md](DIAGNOSIS.md)、[FIRST_TRIAL.md](FIRST_TRIAL.md)、[TF210_TRIAL.md](TF210_TRIAL.md)。名稱驗證故障與修復見identifier_failure_recovery.json，舊helper／log未刪除。

首次主報表由舊載入版本生成；修訂程序已封存原產物及源碼，再完整重新匯出、核對數值不變並完成視覺檢查，見plot_padding_revision.json、final_report_revision_progress.json及final_visual_review.json。原生補充圖亦只修正排版，原始結果留存於native_plot_revision.json所列archive。

upstream、原始影片／PNG、模型、虛擬環境與中間產物依.gitignore排除；來源、鎖定版本與hash摘要保留。2026-11-03的個人ZIP／MANIFEST是當時資料抽取快照，不含之後的runtime；最新成果以本README和實測報告為準。後續待辦只記於根目錄PROGRESS.md奇異果區塊。
