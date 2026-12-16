# 變更資料復現的預先規則

建立日期：2026-11-05。使用者已明確允許替代失效影片，並要求標為變更資料復現。本規則在替代影片的模型結果產生前制定；既有canonical樣本與第一段原始dashcam的結果另列，不用來挑選替代影片。

## 保留的比較範圍

目標仍為DDS Figure9(a–c)的Traffic／Dashcam／Drone物件偵測比較，保留三類及7／9／13段的影片數量目標，不把單片結果當成全篇完成。輸出清楚標為「變更資料、模型版本及平台條件下的復現」，不要求湊出55%或調參到接近作者數字。

- 原始可取得且符合類型的來源優先；失效或無歷史錄影的來源可用同類公開資料補足。
- 來源、序列ID、片段邊界、取樣及資格規則先固定；不得以DDS是否勝出、模型F1或頻寬節省選片。
- 同一影片所有方法使用同一組影格、同一權重、同一GT、編碼器、batch與評估。已開始的4K dashcam600張品質profile不因結果更換或縮短。
- 無硬截止，僅使用現有主機與免費資料；GPU工作依序執行，逐輪保留原始log與hash。

## 方法與參數

預訓練模型沿用已固定的官方FasterRCNN-ResNet101 COCO 2018-01-28。DDS預設resolution .8／.8、QP36／26、batch15、prune .5、objfilter IoU .3、size_obj .01。串流品質設定維持論文§5.1的resolution .8／.7／.5 × QP26／28／30／32／34／36／38／40。

主要評估沿用已驗證作者clean程式的GT confidence .3、prediction confidence .5、IoU .3、max area .04；prediction confidence .3另列敏感度。Traffic／Dashcam採作者vehicle群組；Drone需要將同一流程的目標切換到作者persons群組，並記錄實際COCO class IDs與任何參數化修改。原始作者檔案保留，不混改已驗證canonical結果。

完整AWStream比較仍須有可查核的配置選擇／控制實作；靜態品質前緣只算組成部分，不用任意挑的MPEG單點冒稱整套AWStream。作者公開issue確認頻寬估計刻意未納入DDS簡易版本，見 [作者回覆](https://github.com/KuntaiDu/dds/issues/3#issuecomment-781761069)。

## 原始影片與替代序列

Dashcam：以README中未標排除的city-drive來源順序為固定優先順序，最多取原片前600秒、1FPS、原尺寸；下載版本與codec另記。若來源失效，依同一份清單的下一個合格靜態來源補足並明列替代，不採用當下直播冒充舊片。

Traffic：保留可驗證的作者PNG樣本；其他原始URL須在模型實驗前確認為連續道路監視畫面。缺口由公開道路監視benchmark補足，依來源的穩定序列ID排序選取，不以模型結果選取；確切替代清單須在該來源的推論前保存。

Drone：使用[VisDrone官方下載表](https://github.com/VisDrone/VisDrone-Dataset)的VID test-dev影格序列作為替代候選。下載與CRC／hash驗證後，固定為序列ID字典序前13個符合目標類別存在資格的序列；資格只依官方資料描述／標註與有效影格判定，不依模型結果。若test-dev不足13個合格序列，補官方train split的字典序前列，先記錄再做推論。

VisDrone[官方FAQ](https://aiskyeye.com/faq/)說明原始24FPS且發布時抽過部分影格。若沒有逐序列可靠時間資訊，使用並明列固定索引步長24的影格子集，不把它宣稱為已驗證物理1FPS；所有方法共用這個子集，不報由不明FPS推得的Mbps或真實延遲。對有可靠時間資訊的影片，採1FPS。完整序列的固定取樣範圍保留，不因某片結果不好而切掉區段。

每段的最終序列清單與來源manifest是正式執行依據；本文件定義選取規則，不先虛構尚未下載的序列ID。跨影片均值／分布用實際已完成的影片計算，標出有效樣本數，不用重跑次數取代跨影片1σ，也不把三類影片的不同條件直接排名。
