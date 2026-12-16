# 原始資料可取得性查核

2026-11-05。以DDS官方固定clean commit的README逐列檢查原始URL，保留作者排除原因；未標排除的來源共19列：7列trafficcam、11列dashcam、1列未分類。作者正文報告使用7段Traffic與9段Dashcam，因此README候選列不能直接當作完整且已確認的最終影片對照表。

完整結果：[author_video_catalog.json](author_video_catalog.json)。工具為官方yt-dlp2026.10.26，使用獨立uv／Python3.14環境；工具SHA-256、完整命令、起迄UTC時間與return code皆記錄。第一次三個來源查核見 `author_video_availability.json`。最新完整19列查核log位於 `results/author_video_availability_20261105T041457Z/`。

## 已取得

- 作者提供的trafficcam_1：306張原PNG，逐檔Git blob SHA-1一致；兩次完整GPU流程輸出SHA-256一致。
- 作者提供的trafficcam_2：60張原PNG，逐檔Git blob SHA-1一致；完整GPU流程與24組品質掃描皆完成。
- 作者列出的原始dashcam來源 `7HaJArMDKgI`：原片前600秒，實際下載978,014,371 bytes，3840×2160、AV1、30000/1001 FPS，ffprobe長度600.032767秒。影片SHA-256 `499b6f9cb06024a067cf9862556ad9e62f2e7af5bbfe8ebebc4c970191984c5e`。見 [下載紀錄](source_download_7HaJArMDKgI.json)。此為2026年從原始URL重新取得的版本，不等同作者當年的原始檔；1 FPS抽幀另存獨立資料名與manifest，不覆蓋canonical PNG。

## 已確認的缺口

| 作者URL的video ID | 來源類型 | 實際回覆／查核結果 |
|---|---|---|
| y3NOhpkoR-w | Traffic | 影片無法使用 |
| 5_XSYlAfJZM | Traffic | 直播錄影目前無法取得 |
| jQcuhLqebPk | Dashcam候選 | 影片無法使用 |
| jjlBnrzSGjc | 未分類候選 | 來源無法取得，未直接納入論文資料 |
| 1EiC9bvVGnk | Traffic | 現在仍在直播；不能以2026年當下畫面替代論文當年的錄影 |

已先向使用者告知原片不可取得，未自行以其他影片替換。下載器排除目前直播，避免同一URL造成內容年代不同的資料替換。其餘來源能列出格式，仍需核對影片內容、作者實際使用的切段及序列命名，不能僅因URL相同就宣稱資料完全相同。

Drone方面，README說明使用VisDrone的13段影片；`baselines/all-videos.py`列出13個drone別名，但尚未取得別名與VisDrone原始sequence ID的完整對照。此缺口尚未解除，不自行猜選13段影片。

## 重新取得原片的處理方式

原始下載保存在 `downloads/author_videos/<video ID>/`，metadata、codec、尺寸、實際片長與hash另記。資料以 `author-data/author_<類型>_<ID>_1fps/` 命名，抽幀命令、取樣率、每張PNG hash與尺寸記錄於source manifest。只有manifest狀態validated才可交給實驗準備程式；每次實驗再核對影格hash。這是原始來源重取條件下的復現，與作者直接提供PNG的測試分開呈現。

來源：[DDS官方README](https://github.com/KuntaiDu/dds)、[DDS baselines分支](https://github.com/KuntaiDu/dds/tree/baselines)、[yt-dlp官方發行](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.10.26)。對失效URL的額外文獻追查找到其他研究也引用同一Southampton交通攝影機，但尚未找到可驗證為DDS同一時間片段的備份；沒有以同攝影機的新片替代舊片。
