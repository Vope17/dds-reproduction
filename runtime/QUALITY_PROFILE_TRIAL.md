# 作者樣本的24組品質設定比較

整理日期：2026-11-05；實際執行起迄時間見 [run record](quality_profile306_run_record.json)。原作者trafficcam_1全部306張，與DDS使用同一模型、資料、批次與編碼器；測量作者稿§5.1所列 resolution `{0.8,0.7,0.5}` × QP `{26,28,30,32,34,36,38,40}`。

24組全部完成，連同GT、DDS共26份輸出，均涵蓋frame0..305。兩組MPEG與GT／DDS重用E05已逐檔校驗的輸出，其餘22組實際重新推論；新程序均建立GPU裝置。這是完整品質profile，並非已驗證的AWStream動態控制實驗。

## 實測圖表與數據

![作者trafficcam_1的品質曲線](quality_profile306.png)

- [PNG](quality_profile306.png)、[PDF](quality_profile306.pdf)、[SVG](quality_profile306.svg)、[CSV](quality_profile306.csv)、[完整分析JSON](quality_profile306_analysis.json)。
- 圖中橫軸為傳輸bytes／同片GT編碼bytes（17,001,767），不是Mbps；縱軸使用未四捨五入F1。
- 主評估沿用clean `examine.py`：vehicle、IoU .3、GT confidence .3、prediction confidence .5、max box area .04。另將prediction confidence .3的敏感度結果獨立存入CSV／JSON，不混用。

| 方法／設定 | bytes | TP | FP | FN | 未四捨五入F1 | 作者顯示F1 |
|---|---:|---:|---:|---:|---:|---:|
| DDS | 3,475,616 | 2624 | 40 | 534 | 0.901408451 | .901 |
| 全畫面 resolution .8／QP28 | 6,547,342 | 2596 | 11 | 561 | 0.900763359 | .901 |
| 全畫面 resolution .8／QP26 | 8,653,069 | 2610 | 9 | 548 | 0.903583175 | .904 |

DDS與QP28雖都顯示.901，實際差約.000645，不能當作完全相同。24個靜態設定中，F1至少達到DDS的最低傳輸量是resolution .8／QP26，但其F1比DDS更高；這不是精確相同準確度的比較。

以DDS的3,475,616 bytes作為預算上限，24組中最佳靜態設定為resolution .8／QP34：3,027,537 bytes、F1 .889898637；DDS的F1為.901408451。這是同一片影片、固定設定的比較，未插值或替任何方法虛構新測點。

## 與AWStream實作的關係

DDS作者 `baselines` 分支README將單組resolution／QP的MPEG執行方式列為AWStream模式入口。AWStream原作者程式則先量測品質profile、取Pareto集合，再以頻寬與控制狀態調整配置。本圖的前緣只沿用其「存在更省傳輸且F1更高的設定時排除該點」規則；沒有聲稱已執行整套原始Rust控制器，也尚未證明DDS作者產生 `traffic.txt` 內AWStream結果時使用的完整配置選擇流程。

來源：DDS官方 `baselines` commit `e22107a4ec43f7b18c344634caf9692aa9d2550c`；AWStream官方 commit `c6be66fa176572e19c4be2b252a9bd5d1a3326c6` 的 `profiling/evaluation/src/profile.rs`、`runtime/src/profile.rs`。查核摘要見 [awstream_source_audit.json](awstream_source_audit.json)。官方來源：[DDS](https://github.com/KuntaiDu/dds/tree/baselines)、[AWStream](https://github.com/awstream/awstream)。

## 重做分析

```sh
reproduction/奇異果_DDS/runtime/.venv-report/bin/python reproduction/奇異果_DDS/runtime/analyze_quality_profile.py
```

報表工具獨立於推論環境：uv／Python3.10／Matplotlib3.10.7，相依與hash在 `requirements-report.lock`。分析器直接載入未修改作者評估程式的四個函式，核對其三位小數結果與原CLI輸出一致，並以TP／FP／FN保留更精確F1。每份來源辨識輸出都再次核對SHA-256。

## 外層啟動錯誤紀錄

GPU測量與Python驗證完成，run record為`validated`；外層Bash最後卻回傳2，訊息為單引號解析錯誤。長跑期間曾修改啟動腳本，研判是Bash後續讀取檔案時位置改變所致；修改後檔案的`bash -n`通過。保留 [原始觀察](diagnostics/quality_profile306_launcher.txt)，不把整條命令寫成exit0。之後將單一長任務入口改成`exec python`，第二段影片與獨立重跑均正常exit0。未為掩蓋啟動錯誤而丟棄有效GPU測量或更改數值。

本頁不是完整Figure9：目前是單一影片，不能推得三類影片的平均節省55%、跨影片1σ橢圓或真實網路延遲。後續項目仍在根目錄PROGRESS.md。
