# 306張獨立重跑核對

整理日期：2026-11-05；重跑實際時間為2026-11-04T15:42:07Z至15:45:34Z（臺灣時間11月4日23:42至23:45）。

以新trial `tf210_gpu_all306_repeat2` 重新建立工作區，沒有重用E05的GT、MPEG或DDS輸出；四個方法都實際建立GPU裝置並重新運算。參數、模型、原始306張PNG、套件及精度環境維持一致，入口與評估正常exit0。

| 輸出 | 第一次與第二次SHA-256 | bytes | F1 |
|---|---|---|---|
| GT | 完全相同 | 相同 | 參考輸出 |
| MPEG QP36 | 完全相同 | 相同 | .876，兩次一致 |
| MPEG QP26 | 完全相同 | 相同 | .904，兩次一致 |
| DDS | 完全相同 | 相同 | .901，兩次一致 |

證據：[第一次完整紀錄](full306_run_record.json)、[第二次完整紀錄](full306_repeat2_run_record.json)、[逐項核對](repeatability306.json)。原始第二次log與結果位於 `results/tf210_gpu_all306_repeat2/`。

這證明同一固定環境、模型與影片的兩次完整流程可重複；不代表換硬體、影片或版本後逐位元一致，也不能拿兩次重跑取代Figure9的跨影片1σ統計。

重跑指令（使用新的trial名稱以保留既有紀錄）：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh recorded-tf210 --trial tf210_gpu_all306_repeat2 --frames 306
```
