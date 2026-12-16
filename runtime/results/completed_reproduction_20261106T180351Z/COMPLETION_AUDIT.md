# 變更條件DDS復現：完成驗收

日期：2026-11-07（Asia/Taipei）。驗收範圍依本人已確認決策：固定官方預訓練模型、新uv／TF2.10環境、可追溯的變更資料、24組曲線與達到DDS目標F1的最低成本靜態替代比較；原生AWStream segment replay作補充。

**全部授權項目已通過，沒有待執行的本次復現批次。** 這不代表原始資料、原作者未公開選點程序、實體網路效能或55%數字已精確重現。

| 驗收要求 | 結果 | 主要證據 |
|---|---|---|
| 固定官方預訓練模型、新uv環境與GPU功能 | ✅ | [tf210_cpu_gpu_comparison.json](tf210_cpu_gpu_comparison.json)、[fixed_inference_audit.json](fixed_inference_audit.json) |
| 7 Traffic／9 Dashcam／13 Drone、7232實際影格 | ✅ | [final_acceptance_input_audit.json](final_acceptance_input_audit.json) |
| 全29段GT／MPEG／DDS與固定參數／來源 | ✅ | [protocol_settings_audit.json](protocol_settings_audit.json)、[trial_settings_audit.json](trial_settings_audit.json) |
| 全24設定×29段、696點、精確F1與選點 | ✅ | [final_acceptance.json](final_acceptance.json)、[static_comparison_quality_points.csv](static_comparison_quality_points.csv) |
| 已確認替代主比較、缺值與同批配對統計 | ✅ | [decisions.json](decisions.json)、[static_comparison.json](static_comparison.json)、[static_comparison.csv](static_comparison.csv) |
| 29段原生補充、487個選中segment與七核心／二進位 | ✅ | [final_acceptance.json](final_acceptance.json)、[changed_data_comparison.json](changed_data_comparison.json) |
| 306張兩次獨立重跑四輸出SHA相同 | ✅ | [repeatability_current_audit.json](repeatability_current_audit.json) |
| 正式主圖、補充圖及29份曲線完整與視覺通過 | ✅ | [final_visual_review.json](final_visual_review.json)、[curve_report_refresh.json](curve_report_refresh.json) |
| 命令／版本／時間／hash與成功失敗log保留 | ✅ | [full_pipeline_progress.json](full_pipeline_progress.json)、[EXPERIMENT_LOG.md](EXPERIMENT_LOG.md) |
| 變更資料／環境／選點差異與未證明55%明列 | ✅ | [REPRODUCTION_REPORT.md](REPRODUCTION_REPORT.md) |

數值驗收以當前原始PNG／模型／辨識輸出／receiver log重新核對，非只讀完成旗標。來源核對涵蓋實際YAML、重用鏈、執行檔、類別／精度、依賴及log hash；原生選中487個segment從實際辨識框重新計數。兩版主報表及補充圖數值CSV一致；15份早期曲線重建後數值逐項相同。原版、失敗及源碼均保留。

21段有達標靜態點，其中DDS媒體bytes較少5段、較多16段；其餘8段Dashcam達標基準為null。Dashcam唯一可配對片段的20.028%是單片、離散替代基準的結果，不能當成九段平均。CDnet一段只有1個有效GT且DDS F1=0的限制保留。

完整解讀見 [實測報告](REPRODUCTION_REPORT.md)；成果檔案入口見 [README](README.md)。數值驗收器與視覺檢查是分開紀錄：前者執行時的visual_review=pending為歷史狀態，之後已由final_visual_review.json完成；原背景worker的ready_for_visual_review亦保留為它當時的正確結果，不改寫原始run record。
