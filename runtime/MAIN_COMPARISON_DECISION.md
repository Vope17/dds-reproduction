# 主比較決策

2026-11-06（臺灣），奇異果已明確選擇下列選項1：保留全部24組曲線，另列達到DDS目標F1的最省bytes靜態基準，明確標為替代比較，達不到記缺值。原始答覆與記錄時間存於decisions.json的main_comparison。完整7／9／13範圍維持；待辦仍在根目錄PROGRESS.md。

論文§5.1的主比較使用作者共同emulator。官方baselines README只指出AWStream模式可用一組resolution／QP執行；公開樹、歷史與腳本中尚未找到Figure9的最終選點程序。新核對的find_qp.py是比對原MP4大小，不是依準確度選AWStream點；prepare-data.sh也沒有原Drone alias映射。來源檔hash與原文觀察保存在awstream_source_audit.json。

原生AWStream segment trace重播已產生可檢查的實測與log，但固定60秒後的窗口多降至低level，不能冒稱原論文穩定emulator的同條件結果。目前只作補充。

當時提出的兩個選項（已採1）：

1. 全部24組品質曲線保留；另以每片DDS未四捨五入F1作為目標，從相同影格／模型／評估的24個靜態點中選達標且bytes最少者，明確標為替代比較。若沒有點達到目標，記null，不插值、不捏造100%節省、不把它改名成原版AWStream。DDS預算內最高靜態F1另列。
2. 保留原AWStream主比較未完成，先完成DDS與全品質曲線，待能確認的作者選點設定。

選項1是離線、全片可見且在24個點上取最佳的靜態基準，有利於該基準；不代表線上控制器或作者實際選點。比較的是「達到目標F1的最低成本」，不是聲稱DDS F1一定高於被選靜態點。所有影片保留，匹配不到與F1未定義者明列有效樣本數，不藉排除不利影片維持7／9／13。

可直接審核的現有例子：trafficcam_1的DDS F1 .901408需靜態.8／QP26才達標；trafficcam_2則靜態.7／QP34已比預設DDS更省、F1更高；第一段600張Dashcam的24靜態點都未達DDS F1。完整曲線、數字及hash已在REPRODUCTION_REPORT.md與各quality_profile分析中。

資料下載、固定替代資料、DDS／24組掃描與GT數量診斷持續；主報表依已確認的選項1彙整。原生重播為補充，主報表不以它的完成與否改變靜態基準定義，也不將替代比較數字冒稱原論文55%或原版AWStream結果。
