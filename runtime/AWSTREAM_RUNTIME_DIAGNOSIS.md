# AWStream原生runtime相容性診斷

2026-11-05 UTC；依diagnosing-bugs流程保留失敗與單變數對照。原始AWStream來源未修改控制器／profile／adaptation。這裡所有合成資料僅供診斷，不是模型準確度。

## 可重複失敗

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh awstream-replay --profile-trial tf210_quality_profile306
```

在 `results/awstream_replay_tf210_quality_profile306_20261105T154713Z/` 與 `...154749Z/` 兩次皆於第一段送出後失敗，client returncode -6。第一段payload31595 bytes，receiver實收31595、data wire31669。client顯示 `cannot poll CpuFuture twice: Canceled`、mpsc queue assertion與double-free；不能據此填AWStream比較數字。

縮小到單一profile、一個反覆循環的合成datum，取消真實模型／CSV內容與多level影響：

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh awstream-diagnose
bash reproduction/奇異果_DDS/runtime/run_author.sh awstream-diagnose --bytes 1000
bash reproduction/奇異果_DDS/runtime/run_author.sh awstream-diagnose --build-profile debug
```

| 條件 | 已執行證據 | 結果 |
|---|---|---|
| 預設release、31595 bytes | `results/awstream_diagnostic_20261105T154909921614Z/` | 同樣Canceled／queue assertion；附backtrace |
| 預設release、1000 bytes | `results/awstream_diagnostic_20261105T154916009765Z/` | 同樣失敗，排除必須大於socket boundary的推測 |
| debug、31595 bytes | `results/awstream_diagnostic_20261105T154921702009Z/` | 2秒連續、完整大小收到至少30個datum，正常 |
| release、僅futures opt-level=0、31595 bytes | `results/awstream_diagnostic_20261105T155033410051Z/` | 同樣2秒連續資料檢查通過 |

事前候選：最佳化相容性、封包大小／佇列界線、真實profile或codec內容。對照支持「失敗依賴release最佳化條件，對futures套件單獨停用最佳化即可消除本次症狀」；沒有以此斷言精確哪個unsafe敘述或編譯器pass有錯。合成診斷是持續資料的整合回歸檢查，另有Python測試驗證完整週期、選定level、payload與F1彙總規則。

## 固定處理

```sh
bash reproduction/奇異果_DDS/runtime/run_author.sh awstream-build --bins --offline --release --futures-opt-level 0
```

使用Cargo `--config profile.release.package.futures.opt-level=0`。不修改依賴原始碼、不更換控制演算法。四個原始單元測試與client/server重新編譯通過；`awstream_build.json` 保存完整指令、Cargo.lock、Rust版本與override。前一build record、log及失敗二進位皆保存在 `results/awstream_build_2026-11-05T153801.509163_0000/`（目錄實際名稱依record時間轉換）。正式重播再驗證相同真實影片完整receiver週期。

原始碼：[AWStream官方repo](https://github.com/awstream/awstream)，固定commit見build record。來源profile／controller／adaptation保持原檔；本機instrumentation與loopback bind差異另存patch。此次重播只比較編碼media bytes與共同F1，不作runtime延遲或網路吞吐能力的論文重現宣稱。
