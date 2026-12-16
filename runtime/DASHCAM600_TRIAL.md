# 重新取得作者來源的600張行車影片

2026-11-05 UTC完成。固定作者README原始URL `https://www.youtube.com/watch?v=7HaJArMDKgI`，前600秒、2026年可取得的最高畫質AV1／3840×2160；1FPS抽成600張原尺寸PNG。這不是canonical作者PNG，也未證明與原論文切段／當年YouTube編碼相同；明確屬變更資料復現。未微調模型。

來源影片978,014,371 bytes，SHA-256 `499b6f9cb06024a067cf9862556ad9e62f2e7af5bbfe8ebebc4c970191984c5e`。600張PNG共3,249,259,093 bytes，逐檔雜湊與抽幀指令見 `derived_7HaJArMDKgI_manifest.json`。推論環境沿用TF2.10 GPU固定設定，模型SHA-256見run record。

| 方法 | 編碼bytes | 作者examine F1（顯示三位） |
|---|---:|---:|
| GT：原畫質模型參考 | 173,018,443 | 不作為預測方法排名 |
| 全畫面MPEG，resolution .8／QP36 | 38,083,304 | .851 |
| 全畫面MPEG，resolution .8／QP26 | 108,967,609 | .863 |
| DDS，第一輪.8／QP36、第二輪.8／QP26 | 49,185,562 | .875 |

DDS實際第二輪11,102,258 bytes。四份輸出皆完整覆蓋0..599。主評估vehicle、IoU .3、GT conf .3、prediction conf .5、max area .04；GT是模型參考，非人工標註。DDS未四捨五入F1 .8752429071123202。

24組resolution×QP品質profile全數驗證。所測24組中，沒有任何靜態設定達到DDS F1；DDS傳輸預算內的最佳靜態設定為.5／QP30，42,429,901 bytes、F1 .8620146904512067。不可僅挑QP26的54.86%單片節省就宣稱論文55%平均結果。

證據：`dashcam_7HaJArMDKgI_run_record.json`、`quality_profile_dashcam_7HaJArMDKgI_run_record.json`；完整原始輸出在 `results/tf210_dashcam_7HaJArMDKgI_600/`、`results/tf210_profile_dashcam_7HaJArMDKgI_600/`。匯出 [CSV](quality_profile_dashcam_7HaJArMDKgI.csv)、[PDF](quality_profile_dashcam_7HaJArMDKgI.pdf)、[完整分析](quality_profile_dashcam_7HaJArMDKgI_analysis.json)。靜態profile不是完整AWStream控制器，原生重播另依 `AWSTREAM_REPLAY_PROTOCOL.md` 記錄。
