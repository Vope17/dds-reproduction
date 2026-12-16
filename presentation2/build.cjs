// Presentation II deck (DDS reproduction). Build: node build.cjs
// All numbers come from ../runtime/*.md|csv (see notes on each slide).
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/home/vope/.claude/skills/synced/674e53e9-43ff-4247-8063-da38f85d8945_ad6bb144-4b64-4cd3-b39e-9b04d8f48894/pptx/scripts/apply_theme.js");

const OUT = path.join(__dirname, "M11517003_PresentationII.pptx"); // 檔名依規格：學號_PresentationII.pptx
const THEME = {
  name: "DDS Minimal",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2328", lt1: "FFFFFF", dk2: "57606A", lt2: "F3F5F7",
    accent1: "0F766E", accent2: "B45309", accent3: "8C959F", accent4: "D0D7DE",
    accent5: "115E59", accent6: "92400E", hlink: "0F766E", folHlink: "57606A",
  },
};
const HEX = { ink: "1F2328", muted: "57606A", faint: "8C959F", line: "D0D7DE", tint: "F3F5F7", teal: "0F766E", tealTint: "E6F2F1", amber: "B45309", amberTint: "FBF0E6" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "DDS 複現 · Presentation II";
pres.author = "許智棟";
const C = pres.SchemeColor;
const L = { lang: "zh-TW" };
const X0 = 0.6, W = 12.13;

pres.defineSlideMaster({
  title: "TITLE",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: X0, y: 2.3, w: W, h: 1.3, fontSize: 40, bold: true, color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: X0, y: 3.75, w: W, h: 0.9, fontSize: 18, color: C.text2, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "meta", type: "body", x: X0, y: 5.9, w: W, h: 0.5, fontSize: 14, color: C.text2, margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: X0, y: 0.4, w: W, h: 0.8, fontSize: 28, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "許智棟 · DDS 複現 · 書報討論（一）115-1", options: { x: X0, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent3, margin: 0, lang: "zh-TW" } } },
  ],
  slideNumber: { x: 12.23, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3, align: "right", margin: 0 },
});

const txt = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, color: C.text1, fontSize: 15, valign: "top", ...L, ...o });
const label = (slide, text, o) => txt(slide, text, { fontSize: 12, bold: true, color: C.accent1, ...o });
const card = (slide, o) => slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, ...o });
const cell = (text, o = {}) => ({ text, options: { ...L, ...o } });
const head = (t) => cell(t, { bold: true, color: HEX.muted, fill: { color: HEX.tint } });
const tableOpts = (o) => ({ x: X0, w: W, fontSize: 13, color: HEX.ink, margin: [0.06, 0.1, 0.06, 0.1], border: { type: "solid", pt: 0.75, color: HEX.line }, valign: "middle", ...o });

// ---------- 1. Title ----------
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Opening" });
s.addText("複現 DDS：伺服器驅動的影片串流", { placeholder: "title", ...L });
s.addText("Reproducing “Server-Driven Video Streaming for Deep Learning Inference” (ACM SIGCOMM 2020)", { placeholder: "subtitle" });
s.addText("許智棟 · 書報討論（一）115-1 · Presentation II · 2026/12/16", { placeholder: "meta", ...L });
s.addNotes("約 10 秒。自我介紹與題目。今天報告的重點是我自己的復現實驗，不是再講一次論文。");

// ---------- 2. Paper ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Opening" });
s.addText("論文與出處", { placeholder: "title", ...L });
const kv = [
  ["題目", "Server-Driven Video Streaming for Deep Learning Inference [1]"],
  ["作者", "K. Du, A. Pervaiz, X. Yuan, A. Chowdhery, Q. Zhang, H. Hoffmann, J. Jiang"],
  ["出處", "Proc. ACM SIGCOMM 2020, pp. 557–570 · DOI 10.1145/3387514.3405887"],
  ["等級", "會議論文 · CORE2023 A* · ICORE2026 A*（不適用 IF）"],
  ["創新性", "方法：串流協定，由伺服器端 DNN 回饋決定要補傳的區域"],
  ["程式", "github.com/KuntaiDu/dds [2] · 本次使用 commit 1bf6dae"],
];
kv.forEach(([k, v], i) => {
  const y = 1.55 + i * 0.78;
  label(s, k, { x: X0, y: y + 0.04, w: 1.6, h: 0.4, fontSize: 14 });
  txt(s, v, { x: X0 + 1.8, y, w: W - 1.8, h: 0.5, fontSize: 17 });
});
s.addNotes("約 20 秒。SIGCOMM 2020，CORE A*。創新性屬於方法。作者有公開程式碼，這也是能復現的前提。");

// ---------- 3. Recap ----------
pres.addSection({ title: "1 Recap" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "1 Recap" });
s.addText("① 論文回顧：讓伺服器決定哪裡要看清楚", { placeholder: "title", ...L });
label(s, "問題", { x: X0, y: 1.55, w: 5.6, h: 0.35 });
txt(s, "攝影機把影片傳給伺服器辨識：畫質高很耗頻寬，壓太低又會漏抓。攝影機本身算力有限，判斷不了哪裡重要。", { x: X0, y: 1.9, w: 5.6, h: 1.1 });
label(s, "核心想法", { x: X0, y: 3.15, w: 5.6, h: 0.35 });
txt(s, "先送整張低畫質畫面，由伺服器的 DNN 指出「可能有物件但看不清楚」的區域，攝影機只把這些區域用高畫質補傳。", { x: X0, y: 3.5, w: 5.6, h: 1.1 });
// diagram
const bx = { y: 1.55, w: 1.75, h: 2.35 };
card(s, { x: 6.85, ...bx });
card(s, { x: 10.98, ...bx });
txt(s, "攝影機", { x: 6.85, y: 2.45, w: 1.75, h: 0.5, align: "center", bold: true, fontSize: 16 });
txt(s, "伺服器\nDNN", { x: 10.98, y: 2.3, w: 1.75, h: 0.8, align: "center", bold: true, fontSize: 16 });
const arrows = [
  ["① 整張低畫質（QP36）", 2.05, false],
  ["② 回報看不清楚的區域", 2.75, true],
  ["③ 只補傳這些區域（QP26）", 3.45, false],
];
arrows.forEach(([t, y, back]) => {
  txt(s, t, { x: 8.7, y: y - 0.36, w: 2.2, h: 0.3, fontSize: 11, align: "center", color: C.text2 });
  s.addShape(pres.shapes.LINE, { x: 8.75, y, w: 2.1, h: 0, line: { color: back ? HEX.amber : HEX.teal, width: 1.75, endArrowType: back ? undefined : "triangle", beginArrowType: back ? "triangle" : undefined } });
});
card(s, { x: 6.85, y: 4.3, w: 5.88, h: 1.75, fill: { color: HEX.tealTint } });
label(s, "要驗證的主張", { x: 7.1, y: 4.5, w: 5.4, h: 0.35 });
txt(s, "物件偵測：比 AWStream 少用 55% 頻寬，F1 相當或更高。", { x: 7.1, y: 4.9, w: 5.4, h: 0.6, fontSize: 18, bold: true });
txt(s, "[1] §5.2、Fig. 9；F1 以原畫質 DNN 輸出為參考答案（非人工標註）", { x: 7.1, y: 5.55, w: 5.4, h: 0.35, fontSize: 11, color: C.text2 });
s.addNotes("約 1 分鐘。問題：頻寬與準確度的取捨。核心：伺服器回饋哪裡要補傳。今天要驗證的主張是 §5.2 的 55%。注意 F1 的答案是原畫質下同一個模型的輸出，不是人工標註。");

// ---------- 4. Setup ----------
pres.addSection({ title: "2 Setup" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "2 Setup" });
s.addText("② 復現設定：每一個與論文不同的地方", { placeholder: "title", ...L });
s.addTable([
  [head("項目"), head("論文"), head("本次"), head("為什麼不同")],
  [cell("程式", { bold: true }), cell("作者程式"), cell("同一份，commit 1bf6dae，未修改"), cell("—", { color: HEX.faint })],
  [cell("模型", { bold: true }), cell("FasterRCNN-ResNet101"), cell("同架構，TF 官方 COCO 預訓練權重 [5]"), cell("作者權重連結失效（HTTP 403）")],
  [cell("環境", { bold: true }), cell("TF 1.14 · RTX 2080 Super"), cell("TF 2.10.1 · CUDA 11.2 · RTX 3080"), cell("TF 1.14 在 RTX 3080 上推論失敗")],
  [cell("資料", { bold: true }), cell("Traffic 7／Dashcam 9／Drone 13 段"), cell("片數相同；Dashcam 用作者列出的影片重新下載；Traffic 5 段換 CDnet [6]、Drone 全換 VisDrone [7]"), cell("原影片失效，Drone 對照表未公開")],
  [cell("對手", { bold: true }), cell("AWStream [3]"), cell("多種對手，含照 AWStream 官方 online.rs [4] 模擬"), cell("作者未公開 AWStream 怎麼選設定")],
  [cell("評分", { bold: true }), cell("GT＝原畫質輸出，信心度 > 0.3"), cell("同；預測門檻 0.5（作者程式），另測 0.3"), cell("論文沒寫預測門檻")],
], tableOpts({ y: 1.5, colW: [1.1, 3.4, 4.53, 3.1], fontSize: 15, margin: [0.1, 0.12, 0.1, 0.12] }));
txt(s, "只做推論、沒有訓練；同一設定獨立重跑兩次，輸出檔逐位元相同，所以不需要多個 seed，變異改用跨影片的 ±1σ。", { x: X0, y: 5.95, w: W, h: 0.5, fontSize: 14, color: C.text2 });
s.addNotes("約 2 分鐘。逐列說明差異與原因。重點：程式沒改；模型與環境因為下載失效、GPU 太新而換；資料有一半以上是替代的；論文沒寫 AWStream 怎麼設、也沒寫預測門檻。推論是確定性的，重跑兩次完全相同。");

// ---------- 5. Exact reproduction ----------
pres.addSection({ title: "3 Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "3 Results" });
s.addText("③ 結果：作者的範例數字完全重現", { placeholder: "title", ...L });
s.addTable([
  [head("trafficcam_1 前 306 張"), head("作者 README [2]"), head("我們"), head("差異")],
  [cell("DDS", { bold: true }), cell("3,474 KB · F1 0.901"), cell("3,475 KB · F1 0.901"), cell("+1 KB", { color: HEX.muted })],
  [cell("固定畫質 QP26", { bold: true }), cell("8,652 KB · F1 0.904"), cell("8,653 KB · F1 0.904"), cell("+1 KB", { color: HEX.muted })],
  [cell("固定畫質 QP36", { bold: true }), cell("2,369 KB · F1 0.876"), cell("2,370 KB · F1 0.876"), cell("+1 KB", { color: HEX.muted })],
], tableOpts({ x: X0, y: 1.6, w: 7.4, colW: [2.2, 2.2, 2.2, 0.8], fontSize: 14 }));
card(s, { x: 8.45, y: 1.6, w: 4.28, h: 2.35, fill: { color: HEX.tealTint } });
txt(s, "省 60%", { x: 8.7, y: 1.75, w: 3.8, h: 0.95, fontSize: 54, bold: true, color: C.accent1 });
txt(s, "DDS 只用整張高畫質（QP26）約 40% 的資料量，F1 只差 0.003（0.901 vs 0.904）", { x: 8.7, y: 2.7, w: 3.8, h: 1.1, fontSize: 15 });
txt(s, "代表程式、模型與環境的替換沒有造成偏差，後面的差異來自其他原因。作者也註明數字會因平台略有不同（差 1 KB，< 0.05%）。", { x: X0, y: 4.1, w: 7.4, h: 1.0, fontSize: 15 });
s.addNotes("約 40 秒。這張證明我的環境沒問題：作者 README 的三個數字都對上，只差 1 KB。這組比較 DDS 省了 60%，方向和論文一致。");

// ---------- 6. vs 55% ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "3 Results" });
s.addText("③ 結果：DDS 省多少，取決於對手和給它的頻寬", { placeholder: "title", ...L });
txt(s, "Dashcam 9 段 × 600 張（作者列出的影片）· 省 = DDS 比對手少用的資料量；AWStream 與事後最省是在準確度相同時比較，AWStream 預算取剛好追上 DDS 的最小值", { x: X0, y: 1.3, w: W, h: 0.55, fontSize: 13, color: C.text2 });
const good = { color: HEX.teal, bold: true }, bad = { color: HEX.amber, bold: true };
s.addTable([
  [head("對手"), head("真實系統做得到？"), head("預測門檻 0.5（作者程式）"), head("預測門檻 0.3（與 GT 一致）")],
  [cell("論文：AWStream", { bold: true }), cell("—", { color: HEX.faint }), cell("省 55%，F1 相當或更高（論文未寫門檻）", good), cell("—", { color: HEX.faint })],
  [cell("最高畫質 0.8／QP26", { bold: true }), cell("能"), cell("省 55%，F1 +0.002", good), cell("省 55%，但 F1 −0.028", bad)],
  [cell("AWStream 線上 profiling\n（照官方 online.rs，每段重新挑選）", { bold: true }), cell("能（未計 profiling 成本）"), cell("7／9 段加到 4 倍預算仍不如 DDS 準", good), cell("平均省 3%（−22% ~ +32%），約打平", { bold: true })],
  [cell("事後最省（看完答案才挑）", { bold: true }), cell("不能，理論上限"), cell("8／9 段達不到 DDS 的準確度"), cell("平均 −9%", bad)],
], tableOpts({ y: 2.0, colW: [3.4, 2.3, 3.25, 3.18], fontSize: 15, margin: [0.1, 0.12, 0.1, 0.12] }));
txt(s, "Traffic：作者影格 trafficcam_1 對 QP26 省 60%；CDnet 替代片段多數 DDS 較貴。Drone：片段太短、物件太少，不下結論。", { x: X0, y: 5.55, w: W, h: 0.6, fontSize: 15, color: C.text2 });
s.addNotes("約 1 分鐘。重點看兩欄：作者程式的評分下，Dashcam 上 DDS 明顯贏，對最高畫質剛好省 55%；但評分門檻改成一致時，對照 AWStream 官方邏輯的動態對手只省 3%，大約打平。注意論文沒公開給 AWStream 多少頻寬；我們給的是剛好追上 DDS 準確度的最小預算。事後最省是做不到的上限，用來界定範圍。數據：runtime/fullclip_threshold*.csv、awstream_online_per_clip*.csv。");

// ---------- 7. Visual ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "3 Results" });
s.addText("③ 視覺化：DDS 補回了單輪低畫質漏掉的 4 台車", { placeholder: "title", ...L });
s.addImage({ path: path.join(__dirname, "../runtime/visual_example_trafficcam1_frame83.png"), x: X0, y: 1.35, w: W, h: W * 1080 / 2800, altText: "trafficcam_1 frame 83: fixed QP36 finds 6 of 10 cars; DDS finds 10 of 10; four DDS-only catches in orange" });
s.addNotes("約 30 秒。左邊只傳一輪 QP36，抓到 6 台；右邊 DDS 第二輪補傳後 10 台全抓到，橘框就是補回來的。這是作者提供的原始影格。");

// ---------- 8. Why ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "3 Results" });
s.addText("③ 為什麼和論文不同？三個原因與驗證方式", { placeholder: "title", ...L });
const why = [
  ["對手的頻寬預算", "55% vs 3%", "論文的 55% 是和 AWStream 比，但沒公開給它多少頻寬。AWStream 會在頻寬內挑最準的畫質：只給剛好追上 DDS 的頻寬時，DDS 只省 3%；對手用最高畫質時，才剛好省 55%。", "推測：論文頻寬充足，AWStream 接近用最高畫質（未驗證）。門檻 0.3；門檻 0.5 時 7／9 段追不上 DDS。"],
  ["評分門檻不對稱", "0.5 vs 0.3", "GT 收信心度 ≥ 0.3 的框，預測要 ≥ 0.5 才算。DDS 一張畫面辨識兩次，多一次機會過門檻：Dashcam 召回率 0.772，最高畫質 0.755。", "驗證：門檻改一致後，最高畫質 9／9 段比 DDS 準"],
  ["替代資料", "15–92%", "CDnet、VisDrone 的車和人很小（推測：第一輪壓縮後就消失，第二輪補不回）。對 AWStream 線上對手，CDnet 3 段 DDS 多用 15–92%。", "驗證：分資料來源比較，不利結果集中在替代資料"],
];
why.forEach(([t, big, body, check], i) => {
  const x = X0 + i * 4.18;
  card(s, { x, y: 1.5, w: 3.9, h: 4.0 });
  label(s, `${i + 1}  ${t}`, { x: x + 0.25, y: 1.7, w: 3.4, h: 0.35, fontSize: 14 });
  txt(s, big, { x: x + 0.25, y: 2.1, w: 3.4, h: 0.75, fontSize: 30, bold: true, color: i === 2 ? C.accent2 : C.accent1 });
  txt(s, body, { x: x + 0.25, y: 2.9, w: 3.4, h: 1.8, fontSize: 14 });
  txt(s, check, { x: x + 0.25, y: 4.75, w: 3.4, h: 0.7, fontSize: 12, color: C.text2 });
});
txt(s, "結論：DDS 程式本身沒有問題（作者範例完全重現）；和論文的差距來自對手的頻寬預算、評分門檻與替代資料。", { x: X0, y: 5.85, w: W, h: 0.6, fontSize: 16, bold: true });
s.addNotes("約 1 分鐘。三個原因各自都有驗證。第一點：論文的 55% 是和 AWStream 比，AWStream 會在可用頻寬內挑最準的畫質，所以它用多少頻寬取決於給它的預算；論文沒公開這個預算。我們只給它剛好追上 DDS 準確度的頻寬時，DDS 只省 3%；如果頻寬充足、AWStream 接近用最高畫質，就會得到和論文相同的 55%，這是推測，未驗證。第二點最關鍵：論文只寫 GT 用 30%，預測 0.5 是作者程式的設定；DDS 對同一張畫面做兩次辨識，在這個設定下佔便宜，這也代表它用額外的伺服器運算換準確度。");

// ---------- 9. Improvement ----------
pres.addSection({ title: "4 Improvement" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "4 Improvement" });
s.addText("④ 改善：依影片挑第一輪的畫質", { placeholder: "title", ...L });
label(s, "假設", { x: X0, y: 1.5, w: 4.6, h: 0.35 });
txt(s, "DDS 固定用 QP36 送第一輪；在比較好認的影片上，第一輪可以更省，第二輪再補回需要的地方。", { x: X0, y: 1.85, w: 4.6, h: 1.1 });
label(s, "只改一件事", { x: X0, y: 3.05, w: 4.6, h: 0.35 });
txt(s, "第一輪 QP 從固定 36，改成用影片前 20% 在 {36, 38, 40} 中挑最省、且 F1 下降 ≤ 0.01 者。其餘參數、模型、影格、評分都不變。", { x: X0, y: 3.4, w: 4.6, h: 1.4 });
label(s, "公平比較", { x: X0, y: 4.9, w: 4.6, h: 0.35 });
txt(s, "規則在推論前寫死；只在後 80% 評估；15 段在 GPU 上補跑 QP38／40，trafficcam_1 重跑 QP36 與原結果逐位元相同。", { x: X0, y: 5.25, w: 4.6, h: 1.1, fontSize: 14 });
const clips = ["7HaJ", "kOMW", "Cw0d", "fkps", "7o5P", "6tyF", "LF22", "y1OC", "2LXw"];
const save = [27.3, 26.5, 0, 35.5, 0, 26.7, 0, 27.6, 16.3];
s.addChart(pres.charts.BAR, [{ name: "比固定 QP36 少用的資料量（%）", labels: clips, values: save }], {
  x: 5.55, y: 1.45, w: 7.18, h: 3.6, barDir: "col", chartColors: [HEX.teal], barGapWidthPct: 60,
  showTitle: true, title: "Dashcam 各段：比固定 QP36 少用的資料量（%）", titleFontSize: 13, titleColor: HEX.ink, titleFontFace: "+mn-lt",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelColor: HEX.ink, dataLabelFormatCode: '0.0', dataLabelFontFace: "+mn-lt",
  valAxisMinVal: 0, valAxisMaxVal: 40, valAxisMajorUnit: 10, valAxisLabelFontSize: 10, valAxisLabelColor: HEX.muted, valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 11, catAxisLabelColor: HEX.muted, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false, valAxisLineShow: false,
  valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
});
txt(s, "0 = 開頭判斷不能降，維持 QP36（Cw0d、7o5P、LF22）", { x: 5.55, y: 5.05, w: 7.18, h: 0.3, fontSize: 11, color: C.text2 });
const stats = [["−17.8%", "Dashcam 9 段（±13.4%）\nF1 −0.004"], ["−13.5%", "門檻 0.3（±10.4%）\nF1 −0.004"], ["−3.8%", "Traffic 6 段（±5.6%）\nF1 −0.015"]];
stats.forEach(([n, t], i) => {
  const x = 5.55 + i * 2.43;
  txt(s, n, { x, y: 5.45, w: 2.3, h: 0.55, fontSize: 26, bold: true, color: i === 2 ? C.accent2 : C.accent1 });
  txt(s, t, { x, y: 6.0, w: 2.3, h: 0.6, fontSize: 12, color: C.text2 });
});
s.addNotes("約 1.5 分鐘。這個改善來自前面的發現：固定 QP36 在簡單影片上太貴。只改第一輪 QP，用開頭挑、後面評估。Dashcam 平均少用 17.8% 資料量、F1 幾乎不變；換成門檻 0.3 仍然省 13.5%。Traffic 幾乎沒效果。數據：runtime/LOWQP_IMPROVEMENT.md、lowqp_improvement*.csv。");

// ---------- 10. Improvement analysis ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "4 Improvement" });
s.addText("④ 分析：第一輪降畫質，為何對行車影片有效、對監視器影片無效", { placeholder: "title", ...L, fontSize: 26 });
card(s, { x: X0, y: 1.5, w: 5.9, h: 3.85, fill: { color: HEX.tealTint } });
label(s, "有效：Dashcam 行車紀錄器影片（9 段）", { x: X0 + 0.3, y: 1.7, w: 5.3, h: 0.35, fontSize: 15 });
txt(s, [
  { text: "畫面中的車比較大，第一輪降到 QP38／40 仍大多看得到；少數漏掉的，第二輪會補回。", options: { bullet: true, breakLine: true } },
  { text: "DDS 第一輪全片改用 QP40，比 QP36 少用 26–36% 資料量，F1 變化只在 +0.002 ~ −0.029。", options: { bullet: true, breakLine: true } },
  { text: "6 段改用 QP38／40（各省 16–36%），3 段在開頭就判斷不能降；9 段平均少用 17.8%，F1 −0.004。", options: { bullet: true } },
], { x: X0 + 0.3, y: 2.15, w: 5.3, h: 3.1, paraSpaceAfter: 8, fontSize: 14 });
card(s, { x: 6.83, y: 1.5, w: 5.9, h: 3.85, fill: { color: HEX.amberTint } });
label(s, "無效：CDnet 道路監視器影片（5 段）", { x: 7.13, y: 1.7, w: 5.3, h: 0.35, fontSize: 15, color: C.accent2 });
txt(s, [
  { text: "車在畫面中很小，第一輪畫質一降就從候選區域消失，伺服器不會要求補傳（推測，未逐一驗證）。", options: { bullet: true, breakLine: true } },
  { text: "4 段維持 QP36（3 段判斷不能降，1 段開頭沒有車、無法判斷）。例：tunnelExit 若用 QP38，全片 F1 會從 0.586 掉到 0.465。", options: { bullet: true, breakLine: true } },
  { text: "highway 開頭只有 15 張，誤判可以換 QP38，後段 F1 掉 0.086。", options: { bullet: true, breakLine: true } },
  { text: "例外：作者的交通影片 trafficcam_1 有效（少用 13.9%，F1 −0.001）。", options: { bullet: true } },
], { x: 7.13, y: 2.15, w: 5.3, h: 3.1, paraSpaceAfter: 8, fontSize: 14 });
txt(s, "敏感度：不容許 F1 下降（ε = 0）時規則從不換 QP；ε = 0.02 時 Dashcam 省 22.4%。要省資料，就得接受一點點準確度下降。", { x: X0, y: 5.5, w: W, h: 0.4, fontSize: 13, color: C.text2 });
txt(s, "結論：車在畫面中夠大時，第一輪可以降畫質省頻寬；車很小或影片開頭太短時，這個方法無效。", { x: X0, y: 6.0, w: W, h: 0.5, fontSize: 16, bold: true });
s.addNotes("約 1 分鐘。這頁說明改善方法「依影片挑第一輪 QP」在哪種影片有效。原本以為交通監視器影片會受益最多，結果相反。行車影片的車比較大，第一輪降到 QP40 還看得到；CDnet 監視器影片的車很小，第一輪一降就消失，第二輪也救不回，所以規則多半維持 QP36。highway 是開頭太短導致誤判的失敗案例。作者自己的交通影片 trafficcam_1 則有效。");

// ---------- 11. Lessons ----------
pres.addSection({ title: "5 Lessons" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "5 Lessons" });
s.addText("⑤ 心得", { placeholder: "title", ...L });
label(s, "最花時間的地方", { x: X0, y: 1.5, w: 5.8, h: 0.35, fontSize: 15 });
txt(s, [
  { text: "環境：TF 1.14 在 RTX 3080 上跑不動，改用 TF 2.10，並比對 CPU 與 GPU 的輸出一致。", options: { bullet: true, breakLine: true } },
  { text: "資料：作者權重連結失效，部分影片已下架或缺少對照表，只能找替代資料並記錄每一個來源。", options: { bullet: true, breakLine: true } },
  { text: "AWStream：作者沒公開設定；加速重播會讓它誤判網路塞車，最後改照官方 online.rs 離線模擬。", options: { bullet: true } },
], { x: X0, y: 1.95, w: 5.8, h: 4.3, paraSpaceAfter: 14, fontSize: 17 });
label(s, "學到的事", { x: 6.93, y: 1.5, w: 5.8, h: 0.35, fontSize: 15 });
txt(s, [
  { text: "先把規則寫死，再看結果，避免依結果挑影片或改規則。", options: { bullet: true, breakLine: true } },
  { text: "「省多少」取決於對手和給它的頻寬：同一個 DDS，可以從省 55% 變成 −9%（門檻 0.3）。", options: { bullet: true, breakLine: true } },
  { text: "評分細節（門檻）會改變結論，要做敏感度分析。", options: { bullet: true } },
], { x: 6.93, y: 1.95, w: 5.8, h: 4.3, paraSpaceAfter: 14, fontSize: 17 });
card(s, { x: X0, y: 4.75, w: W, h: 1.75, fill: { color: HEX.tealTint } });
label(s, "總結", { x: X0 + 0.3, y: 4.95, w: 2, h: 0.35, fontSize: 15 });
txt(s, [
  { text: "復現：作者範例完全重現；對手用最高畫質時 DDS 省 55%，對頻寬剛好的 AWStream 只省 3%（門檻 0.3）。", options: { bullet: true, breakLine: true } },
  { text: "改善：依影片挑第一輪畫質，Dashcam 少用 13.5–17.8% 資料量，F1 只降 0.004（兩種門檻都成立）。", options: { bullet: true } },
], { x: X0 + 0.3, y: 5.35, w: W - 0.6, h: 1.0, fontSize: 17, bold: true, paraSpaceAfter: 6 });
s.addNotes("約 1 分鐘。最花時間的地方與學到的事，最後用兩句話總結：復現與改善。");

// ---------- 12. References ----------
pres.addSection({ title: "References" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "References" });
s.addText("參考文獻與 AI 使用說明", { placeholder: "title", ...L });
const refs = [
  "[1] K. Du, A. Pervaiz, X. Yuan, A. Chowdhery, Q. Zhang, H. Hoffmann, and J. Jiang, “Server-driven video streaming for deep learning inference,” in Proc. ACM SIGCOMM, 2020, pp. 557–570, doi: 10.1145/3387514.3405887.",
  "[2] K. Du et al., “dds,” GitHub repository, commit 1bf6dae. [Online]. Available: https://github.com/KuntaiDu/dds",
  "[3] B. Zhang, X. Jin, S. Ratnasamy, J. Wawrzynek, and E. A. Lee, “AWStream: Adaptive wide-area streaming analytics,” in Proc. ACM SIGCOMM, 2018, pp. 236–252, doi: 10.1145/3230543.3230554.",
  "[4] AWStream, “awstream,” GitHub repository, commit c6be66f. [Online]. Available: https://github.com/awstream/awstream",
  "[5] TensorFlow, “TensorFlow 1 detection model zoo” (faster_rcnn_resnet101_coco_2018_01_28). [Online]. Available: https://github.com/tensorflow/models/blob/master/research/object_detection/g3doc/tf1_detection_zoo.md",
  "[6] ChangeDetection.net, “CDnet 2014 dataset.” [Online]. Available: https://changedetection.vitalab.usherbrooke.ca/dataset2014/",
  "[7] VisDrone, “VisDrone-Dataset,” GitHub repository. [Online]. Available: https://github.com/VisDrone/VisDrone-Dataset",
];
txt(s, refs.map((r, i) => ({ text: r, options: { breakLine: i < refs.length - 1 } })), { x: X0, y: 1.4, w: W, h: 4.3, fontSize: 11.5, paraSpaceAfter: 6, lang: "en-US" });
card(s, { x: X0, y: 5.75, w: W, h: 1.05 });
txt(s, "AI 使用：ChatGPT（Codex）協助建立環境與執行復現流程；Claude Code 協助核對數字、設計並執行對手與改善分析、繪製視覺化範例與製作本簡報。所有數字皆可追溯至復現資料夾中的程式、CSV 與執行紀錄。", { x: X0 + 0.25, y: 5.88, w: W - 0.5, h: 0.85, fontSize: 12 });
s.addNotes("參考文獻與 AI 使用說明。");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
