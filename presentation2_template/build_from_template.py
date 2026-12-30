# Presentation II deck built from the course template.
# Usage: python build_from_template.py <template.pptx> <out.pptx>
# Needs python-pptx and Pillow. Every number comes from ../runtime/*.csv
# (see ../final_report/main.tex); the frames are cropped from
# ../runtime/visual_example_trafficcam1_frame83.png.
import copy
import os
import sys
import tempfile

from PIL import Image

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.util import Inches, Pt, Emu

TEMPLATE, OUT = sys.argv[1:3]
_here = os.path.dirname(os.path.abspath(__file__))
_example = Image.open(os.path.join(_here, "..", "runtime", "visual_example_trafficcam1_frame83.png")).convert("RGB")
_tmp = tempfile.mkdtemp()
FRAME_QP36 = os.path.join(_tmp, "frame_qp36.png")
FRAME_DDS = os.path.join(_tmp, "frame_dds.png")
_example.crop((61, 151, 1348, 875)).save(FRAME_QP36)   # left photo: fixed QP36, one round
_example.crop((1453, 151, 2740, 875)).save(FRAME_DDS)  # right photo: DDS
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
INK, MUTED, BLUE, ORANGE = "14213D", "4A5568", "2F5D8A", "B5521B"

prs = Presentation(TEMPLATE)
slides = list(prs.slides)


def shape(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def remove(sh):
    sh._element.getparent().remove(sh._element)


def _style_run(r, b=None, color=None, size=None):
    rpr = r.find(A + "rPr")
    if b is not None:
        rpr.set("b", "1" if b else "0")
    if size is not None:
        rpr.set("sz", str(int(size * 100)))
    if color is not None:
        fill = rpr.find(A + "solidFill")
        if fill is None:
            fill = etree.SubElement(rpr, A + "solidFill")
            rpr.insert(0, fill)
        for c in list(fill):
            fill.remove(c)
        etree.SubElement(fill, A + "srgbClr").set("val", color)


def set_text(tf, paras, **default):
    """Replace a text frame's paragraphs, keeping the first paragraph's and run's formatting.
    paras: list of paragraphs; a paragraph is a str or a list of (text, {b, color, size})."""
    body = tf._txBody
    ps = body.findall(A + "p")
    proto_p = ps[0]
    proto_r = proto_p.find(A + "r")
    if proto_r is None:
        proto_r = ps[0].find(".//" + A + "r")
    if proto_r is None:  # empty text box: start from a bare run
        proto_r = etree.Element(A + "r")
        etree.SubElement(proto_r, A + "rPr").set("lang", "zh-TW")
        etree.SubElement(proto_r, A + "t")
    for p in ps:
        body.remove(p)
    for para in paras:
        runs = [(para, {})] if isinstance(para, str) else para
        p = copy.deepcopy(proto_p)
        for r in p.findall(A + "r"):
            p.remove(r)
        end = p.find(A + "endParaRPr")
        for text, fmt in runs:
            r = copy.deepcopy(proto_r)
            r.find(A + "t").text = text
            _style_run(r, **{**default, **fmt})
            if end is not None:
                end.addprevious(r)
            else:
                p.append(r)
        body.append(p)


def text(slide, name, paras, **fmt):
    set_text(shape(slide, name).text_frame, paras if isinstance(paras, list) else [paras], **fmt)


def line_spacing(sh, pts, para=None):
    """Set exact line spacing (points) on every paragraph, or on paragraph index `para`."""
    ps = sh.text_frame._txBody.findall(A + "p")
    for i, p in enumerate(ps):
        if para is not None and i != para:
            continue
        for sp in p.iter(A + "spcPts"):
            if sp.getparent().tag == A + "lnSpc":
                sp.set("val", str(int(pts * 100)))


def geom(sh, x=None, y=None, w=None, h=None):
    if x is not None: sh.left = Inches(x)
    if y is not None: sh.top = Inches(y)
    if w is not None: sh.width = Inches(w)
    if h is not None: sh.height = Inches(h)


def fill_table(slide, rows, col_widths=None, row_h=None, size=None, first_col_ink=True, mar=None):
    gf = [sh for sh in slide.shapes if sh.has_table][0]
    tbl = gf.table._tbl
    trs = tbl.findall(A + "tr")
    header, data_proto, last_proto = trs[0], trs[1], trs[-1]
    for tr in trs[1:]:
        tbl.remove(tr)
    n = len(rows) - 1
    for i in range(n):
        tbl.append(copy.deepcopy(last_proto if i == n - 1 else data_proto))
    if col_widths:
        for gc, w in zip(tbl.find(A + "tblGrid").findall(A + "gridCol"), col_widths):
            gc.set("w", str(Inches(w)))
    t = gf.table
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            fmt = {}
            if size: fmt["size"] = size
            if ri > 0 and ci == 0 and first_col_ink: fmt["color"] = INK
            set_text(t.cell(ri, ci).text_frame, val if isinstance(val, list) else [val], **fmt)
        if row_h:
            t.rows[ri].height = Inches(row_h if ri else 0.42)
    if mar is not None:
        for tcpr in tbl.iter(A + "tcPr"):
            tcpr.set("marT", str(Inches(mar)))
            tcpr.set("marB", str(Inches(mar)))
    return gf


# ---------------------------------------------------------------- 1. cover
s = slides[0]
text(s, "Text 1", [[("Server-Driven Video Streaming for Deep Learning Inference", {"size": 34})],
                   "複現與改善報告"])
text(s, "Text 3", "ACM SIGCOMM 2020，pp. 557–570｜會議論文：CORE2023 A*、ICORE2026 A*（不適用 IF）")
text(s, "Text 4", "許智棟｜M11517003｜指導教授：李宗儒")
geom(shape(s, "Text 1"), y=2.38, h=1.95)
line_spacing(shape(s, "Text 1"), 40, para=0)
geom(shape(s, "Shape 2"), y=4.5)
geom(shape(s, "Text 3"), y=4.85)
geom(shape(s, "Text 4"), y=5.45)

# ---------------------------------------------------------------- 2. outline: kept as in the template

# ---------------------------------------------------------------- 3. paper review
s = slides[2]
text(s, "Text 2", "讓伺服器決定畫面哪裡需要高畫質，省下頻寬")
text(s, "Text 6", "攝影機把影片傳到伺服器做 DNN 辨識。整張高畫質很耗頻寬，整張壓低又會漏掉小物件；攝影機算力有限，自己判斷不了哪裡重要。")
text(s, "Text 10", "先送整張低畫質（QP 36）。伺服器的 DNN 回報「可能有物件、但沒把握」的區域，攝影機只把這些區域用高畫質（QP 26）補傳。")
text(s, "Text 14", [[("物件偵測：比 AWStream 少用 55% 頻寬，F1 相同或更高", {"b": True, "color": INK})],
                    "出自 [1] §5.2、Fig. 9；F1 以原畫質影片的 DNN 輸出為參考答案，不是人工標註。"])
for nm in ["Shape 3", "Shape 4", "Shape 7", "Shape 8", "Shape 11", "Shape 12"]:
    geom(shape(s, nm), h=2.45)
for nm in ["Text 6", "Text 10", "Text 14"]:
    geom(shape(s, nm), y=2.9, w=3.2, h=1.5)
    line_spacing(shape(s, nm), 21.7)
text(s, "Text 15", "代價：被回報的區域要辨識兩次，伺服器的運算量增加 [1] §7。這個主張會在第 3 部分逐一對照。")
geom(shape(s, "Text 15"), y=4.88)

# ---------------------------------------------------------------- 4. environment
s = slides[3]
fill_table(s, [
    ["項目", "你的設定"],
    ["程式碼", "作者 github.com/KuntaiDu/dds @ 1bf6dae（未修改）；本專案 github.com/Vope17/dds-reproduction @ 24f4e20"],
    ["執行指令", "bash runtime/run_author.sh recorded-tf210 --trial <名稱>（包裝作者 entrance.py、examine.py）"],
    ["資料", "Traffic 7 段（作者 2＋CDnet 5）、Dashcam 9 段（作者列出的影片，前 600 秒、1 FPS）、Drone 13 段（VisDrone）；共 7,232 張"],
    ["模型", "FasterRCNN-ResNet101，TF 官方 COCO 權重（2018-01-28）；只推論，不訓練、不分 train／val／test"],
    ["硬體", "NVIDIA RTX 3080（10 GB），TF32 關閉"],
    ["軟體版本", "Python 3.10.21、TensorFlow 2.10.1、CUDA 11.2.2、cuDNN 8.1.0.77（uv 鎖定版本）"],
    ["執行時間", "不需訓練；改善實驗 15 段 × QP 38／40 共約 1.6 小時（每段 0.4–13 分鐘）"],
], col_widths=[1.6, 9.93], row_h=0.45)
text(s, "Text 3", "同一設定獨立重跑兩次，輸出檔逐位元相同；每次執行的指令、版本與 log 都記在 runtime/EXPERIMENT_LOG.md。")
geom(shape(s, "Text 3"), y=6.35)

# ---------------------------------------------------------------- 5. deviations
s = slides[4]
fill_table(s, [
    ["項目", "原論文", "你的設定", "原因", "預期影響"],
    ["模型權重", "作者的權重", "TF 官方 COCO 權重（同架構）", "作者連結失效（HTTP 403）", "偵測可能略有不同"],
    ["框架／GPU", "TF 1.14、RTX 2080 Super", "TF 2.10.1、RTX 3080", "TF 1.14 在 3080 上失敗", "數值微小差異"],
    ["資料", "7／9／13 段原影片", "Traffic 5 段換 CDnet、Drone 換 VisDrone", "原影片未公開或失效", "效果依內容而異"],
    ["網路", "模擬的穩定網路", "不經網路，只計編碼後 bytes", "只比較頻寬", "無法量測延遲"],
    ["對手", "AWStream（選點未公開）", "4 種對手，含 online.rs 模擬", "無法重建原設定", "55% 可能取決於對手"],
    ["預測門檻", "未說明（GT 為 0.3）", "0.5（作者程式），另測 0.3", "論文沒寫", "優勢可能對門檻敏感"],
    ["任務", "偵測、分割、人臉", "只做物件偵測", "時間與範圍", "42%、36% 未驗證"],
], col_widths=[1.35, 2.45, 3.65, 2.2, 1.88], row_h=0.38, size=12, mar=0.07)
text(s, "Text 3", "Dashcam 是用作者列出的影片重新下載；論文未說明的設定已標「未說明」並寫出採用值。完整偏差表見期末報告 Table II。")
geom(shape(s, "Text 3"), y=6.0)

# ---------------------------------------------------------------- 6. results
s = slides[5]
text(s, "Text 2", "Dashcam 對最高畫質省 55%，對較真實的對手只省 30%")
fill_table(s, [
    ["實驗 / 資料集", "指標", "原論文", "你的結果（mean ± std）", "差距", "執行次數"],
    ["作者 README 範例", "DDS 大小／F1", "3,474 KB／0.901", "3,475 KB／0.901", "+1 KB", "2 次，結果相同"],
    ["Dashcam vs 最高畫質", "省頻寬／ΔF1", "55%，F1 ≥", "55.1 ± 3.4%／+0.002 ± 0.014", "+0.1 pt", "1 次 × 9 段"],
    ["Dashcam vs 只看開頭 20%", "省頻寬／ΔF1", "55%，F1 ≥", "30.3 ± 17.6%／+0.013 ± 0.008", "−24.7 pt", "1 次 × 9 段"],
    ["Dashcam vs AWStream 線上", "同預算 ΔF1", "F1 ≥", "+0.024 ± 0.005（9/9 DDS 較準）", "方向一致", "1 次 × 9 段"],
    ["Traffic vs 只看開頭 20%", "省頻寬／ΔF1", "55%，F1 ≥", "−27.7 ± 65.0%／−0.039 ± 0.038", "−82.7 pt", "1 次 × 6 段"],
    ["Traffic／Drone vs 最高畫質", "省頻寬／ΔF1", "55%，F1 ≥", "50%／−0.071；50%／−0.092", "F1 較低", "1 次 × 7、13 段"],
], col_widths=[2.45, 1.5, 1.6, 2.95, 1.0, 2.03], row_h=0.38, size=12, mar=0.07)
text(s, "Text 3", [[("判斷：部分複現。", {"b": True})],
                   "Dashcam（作者影片）方向一致；Traffic、Drone（多為替代資料）未複現。標準：省約 55% 且 F1 不低於對手（容許 0.01）。"])
text(s, "Text 5", "原論文數字出自 [1] §5.2、Fig. 9（各類只畫在圖上）；我們的數字都可追溯到 runtime/*.csv。推論是確定性的，± 是跨影片的標準差。")
for nm in ["Shape 4", "Text 3", "Text 5"]:
    geom(shape(s, nm), y=5.45, h=1.5)

# ---------------------------------------------------------------- 7. visual examples
s = slides[6]
text(s, "Text 2", "DDS 補回單輪低畫質漏掉的車；省多少則取決於對手")
for nm in ["Text 3", "Text 5"]:
    remove(shape(s, nm))
fw, fh = 2.95, 2.95 * 724 / 1287
y0 = 2.1
for i, (img, title, sub) in enumerate([
        (FRAME_QP36, "固定 QP36，只傳一輪", "抓到 6／10 台；紅色虛線為漏掉的車"),
        (FRAME_DDS, "DDS：QP36＋區域以 QP26 補傳", "抓到 10／10 台；橘框為 DDS 才抓到")]):
    y = y0 + i * (fh + 0.25)
    pic = s.shapes.add_picture(img, Inches(0.9), Inches(y), Inches(fw), Inches(fh))
    pic.name = f"Frame {i}"
    pic._element.nvPicPr.cNvPr.set("descr", f"trafficcam_1 第 83 張，{title}：{sub}")
    tb = s.shapes.add_textbox(Inches(0.9 + fw + 0.2), Inches(y + 0.1), Inches(2.45), Inches(fh - 0.2))
    tb.name = f"Frame label {i}"
    set_text(tb.text_frame, [title, sub])
    tf = tb.text_frame
    tf.word_wrap = True
    for j, p in enumerate(tf.paragraphs):
        for r in p.runs:
            r.font.size = Pt(16 if j == 0 else 14)
            r.font.bold = j == 0
            r.font.color.rgb = RGBColor.from_string(INK if j == 0 else MUTED)
            r.font.name = "Arial"
        p.space_after = Pt(6)
text(s, "Text 4", "trafficcam_1 第 83 張（作者提供的影格）。整段 306 張：QP36 F1 0.876；DDS F1 0.901。")
text(s, "Text 6", "DDS 相對三種對手的平均頻寬節省（負值＝DDS 較耗資料）。事後最省：Dashcam 只有 1 段可比。")
geom(shape(s, "Text 4"), y=y0 + 2 * fh + 0.4, w=5.6, h=0.5)
geom(shape(s, "Text 6"), y=y0 + 2 * fh + 0.4, w=5.6, h=0.5)

cd = CategoryChartData()
cd.categories = ["最高畫質 QP26", "只看開頭 20%", "事後最省（理論上限）"]
cd.add_series("Dashcam", (55.1, 30.3, 20.0))
cd.add_series("Traffic", (50.2, -27.7, -50.9))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.82), Inches(y0),
                        Inches(5.62), Inches(2 * fh + 0.25), cd)
gf.name = "Saving chart"
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(12)
ch.font.size = Pt(12)
ch.font.name = "Arial"
for ser, col in zip(ch.series, [INK, ORANGE]):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = RGBColor.from_string(col)
    ser.invert_if_negative = False
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
dl = pl.data_labels
dl.number_format = '0.0"%"'
dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size = Pt(12)
va = ch.value_axis
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = RGBColor.from_string("E0DFDB")
va.format.line.fill.background()
va.tick_labels.font.size = Pt(11)
va.tick_labels.font.color.rgb = RGBColor.from_string(MUTED)
va.tick_labels.number_format = '0"%"'
va.tick_labels.number_format_is_linked = False
va.maximum_scale, va.minimum_scale = 80, -70
ca = ch.category_axis
ca.tick_labels.font.size = Pt(12)
ca.tick_labels.font.color.rgb = RGBColor.from_string(INK)
ca.format.line.color.rgb = RGBColor.from_string("A0A4AB")
from pptx.enum.chart import XL_TICK_LABEL_POSITION
ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW

# ---------------------------------------------------------------- 8. gap analysis
s = slides[7]
fill_table(s, [
    ["可能原因", "你如何驗證", "結論"],
    ["模型權重與框架換掉", "重跑作者 README 範例", "只差 1 KB、F1 相同 → 不是主因"],
    ["隨機種子", "同一設定獨立重跑兩次", "輸出逐位元相同 → 沒有 seed 變異"],
    ["對手與給它的頻寬", "換 4 種對手比較", "55% 只在對最高畫質時出現；對較真實的對手降到 30% → 主因"],
    ["55% 是三類影片合計", "對照論文 §5.3 與 Fig. 9(b)（目測，未驗證）", "論文的 Dashcam 也只省約 30%（DDS≈0.28、AWStream≈0.41），和我們的 30.3% 相近"],
    ["評分門檻不對稱（預測 0.5、GT 0.3）", "預測門檻改成 0.3 重算", "Dashcam 對 AWStream 線上只剩 +3%，約打平 → 影響很大"],
    ["替代資料（物件小）", "比較作者影片與 CDnet／VisDrone", "輸的片段幾乎都是替代資料（例外：60 張的 trafficcam_2）；「物件小」尚未驗證"],
], col_widths=[3.0, 3.1, 5.43], row_h=0.45)
text(s, "Text 3", "論文沒有公開 AWStream 的頻寬設定與預測門檻，所以第 3、5 項只能用敏感度分析說明，無法還原原設定。")
geom(shape(s, "Text 3"), y=6.2)

# ---------------------------------------------------------------- 9. improvement idea
s = slides[8]
text(s, "Text 2", "第一輪佔了 DDS 大部分流量 → 依影片挑第一輪 QP")
text(s, "Text 6", "第一輪佔了大部分 bytes")
text(s, "Text 7", "第一輪固定 0.8／QP36，佔 DDS 資料量：Dashcam 78%、Traffic 61%、Drone 62%；但每支影片能承受的壓縮程度不同。")
text(s, "Text 11", "畫質撐得住就調高 QP")
text(s, "Text 12", "伺服器回饋仍會要求補傳重要區域，所以總量下降、F1 幾乎不變。實驗前預期簡單的 Traffic 受益最多。")
text(s, "Text 16", "每支影片各挑第一輪 QP")
text(s, "Text 17", "從 {36, 38, 40} 中，用前 20% 挑「F1 ≥ QP36 − 0.01 的最大 QP」，只在後 80% 評估；第二輪 QP26 等設定全部不變。")
for nm in ["Shape 3", "Shape 4", "Shape 8", "Shape 9", "Shape 13", "Shape 14"]:
    geom(shape(s, nm), h=2.75)
for nm in ["Text 7", "Text 12", "Text 17"]:
    geom(shape(s, nm), y=3.15, w=3.2, h=1.6)
    line_spacing(shape(s, nm), 21.7)
text(s, "Text 18", "公平比較：同一批影片、同一種切分（前 20% 挑、後 80% 評估）、同一模型與評估程式；規則在推論前寫定（12/02），結果不好也照實列出。推論是確定性的，不需要多個 seed。")
geom(shape(s, "Text 18"), y=5.18, h=0.7)

# ---------------------------------------------------------------- 10. improvement result
s = slides[9]
text(s, "Text 2", "Dashcam 少用 17.8% 資料量，F1 只降 0.004")
fill_table(s, [
    ["設定", "指標", "你的結果（mean ± std）", "相對 baseline", "執行次數"],
    ["Baseline：固定 QP36 DDS（Dashcam）", "測試段 F1", "0.864 ± 0.030", "—（基準）", "1 次 × 9 段"],
    ["＋依影片挑 QP（Dashcam）", "省 bytes／F1", "17.8 ± 13.4%／0.860 ± 0.028", "bytes −17.8%，ΔF1 −0.004", "1 次 × 9 段"],
    ["＋依影片挑 QP（Traffic）", "省 bytes／ΔF1", "3.8 ± 5.6%／−0.015 ± 0.032", "只有 1／6 段達標", "1 次 × 6 段"],
    ["Dashcam 敏感度：ε 0.02／門檻 0.3", "省 bytes／ΔF1", "22.4%／−0.005；13.5%／−0.004", "兩種都成立", "1 次 × 9 段"],
    ["Dashcam 對「只看開頭 20%」", "DDS 節省", "30.3% → 41.8%", "+11.5 pt", "1 次 × 9 段"],
], col_widths=[3.25, 1.45, 2.9, 2.6, 1.33], row_h=0.38, size=12, mar=0.07)
text(s, "Text 3", [[("有幫助嗎？", {"b": True})],
                   "Dashcam 有：4／9 段省 26–36%，F1 降不到 0.01。Traffic 幾乎沒有：CDnet 上 QP 一提高 F1 就掉（推測是物件小，未驗證）；highway 開頭只有 1 批而誤判。"])
text(s, "Text 5", "沒有 seed 波動（確定性推論）。± 13.4% 是影片之間的差異；15 段中沒有任何一段變得更耗資料。")
for nm in ["Shape 4", "Text 3", "Text 5"]:
    geom(shape(s, nm), y=5.1, h=1.5)

# ---------------------------------------------------------------- 11. reflections
s = slides[10]
text(s, "Text 2", "DDS 本身可以重現，但「省 55%」取決於拿誰比")
text(s, "Text 6", "原作者的 AWStream 選點程式沒公開、模型權重連結失效、TF 1.14 在 RTX 3080 跑不起來、部分原始影片已無法取得。")
text(s, "Text 10", "頻寬節省是相對值：對手的頻寬預算和評分門檻沒寫清楚，數字就無法比較。DDS 是用伺服器多做一次辨識來換準確度。")
text(s, "Text 14", "改用伺服器已有的訊號（例如第一輪偵測的信心度）在線上挑 QP，不再需要開頭的 GT；有真實網路時補測延遲。")
for nm in ["Shape 3", "Shape 4", "Shape 7", "Shape 8", "Shape 11", "Shape 12"]:
    geom(shape(s, nm), h=2.3)
for nm in ["Text 6", "Text 10", "Text 14"]:
    geom(shape(s, nm), y=2.9, w=3.2, h=1.45)
    line_spacing(shape(s, nm), 21.7)
text(s, "Text 15", "完整的結果與限制見期末報告；程式、結果與實驗紀錄：github.com/Vope17/dds-reproduction（commit 24f4e20）。")
geom(shape(s, "Text 15"), y=4.73)

# ---------------------------------------------------------------- 12. references
s = slides[11]
refs = [
    "[1] K. Du, A. Pervaiz, X. Yuan, A. Chowdhery, Q. Zhang, H. Hoffmann, and J. Jiang, “Server-driven video streaming for deep learning inference,” in Proc. ACM SIGCOMM, 2020, pp. 557–570.",
    "[2] K. Du et al., dds, https://github.com/KuntaiDu/dds, commit 1bf6dae.",
    "[3] B. Zhang, X. Jin, S. Ratnasamy, J. Wawrzynek, and E. A. Lee, “AWStream: Adaptive wide-area streaming analytics,” in Proc. ACM SIGCOMM, 2018, pp. 236–252.",
    "[4] AWStream, awstream, https://github.com/awstream/awstream, commit c6be66f.",
    "[5] TensorFlow, “faster_rcnn_resnet101_coco (2018-01-28),” TensorFlow 1 Detection Model Zoo.",
    "[6] ChangeDetection.net, “CDnet 2014 dataset”; VisDrone, “VisDrone-Dataset,” GitHub.",
]
text(s, "Text 2", refs)
tf = shape(s, "Text 2").text_frame
for p in tf.paragraphs:
    p.space_after = Pt(8)
geom(shape(s, "Text 2"), y=2.15, w=6.75, h=4.6)
remove(shape(s, "Text 3"))
remove(shape(s, "Text 4"))
text(s, "Text 8", "使用 OpenAI Codex 與 Claude Code 協助理解論文、建立環境、撰寫與執行實驗及分析程式、整理簡報與報告；所有數字由本人對照實驗紀錄核對。")
for nm in ["Shape 5", "Shape 6"]:
    geom(shape(s, nm), h=2.3)
geom(shape(s, "Text 8"), h=1.4)

# ---------------------------------------------------------------- speaker notes
NOTES = [
    "開場：我複現的是 DDS（SIGCOMM 2020），用作者的官方程式重做物件偵測實驗，並試了一個改善。",
    "依範本流程：論文回顧 1 分、設定 2 分、結果 3 分、改善 2–3 分、心得 1 分。",
    "DDS 分兩輪：先送整張低畫質，伺服器回報沒把握的區域，再只補傳這些區域。要驗證的是 §5.2：比 AWStream 省 55% 頻寬、F1 相同或更高。",
    "預期提問「你實際怎麼跑的？」：作者 commit 1bf6dae 未修改；用 run_author.sh 包裝作者的 entrance.py 與 examine.py；TF 2.10.1、RTX 3080；只做推論、沒有訓練。所有指令、版本與 hash 都在 runtime/EXPERIMENT_LOG.md。",
    "預期提問「你改了什麼？為什麼？」：權重連結 403，改用官方權重；TF 1.14 在 RTX 3080 跑不起來，改 TF 2.10；原影片多已失效，用 CDnet、VisDrone 替代；AWStream 的選點方式沒公開，所以用 4 種對手比較。",
    "作者 README 範例只差 1 KB，代表環境替換沒有造成偏差。55% 只在 Dashcam 對最高畫質時出現；對只看開頭 20% 的對手省 30%；同預算下 AWStream 線上 9 段都比 DDS 不準。Traffic、Drone 主要是替代資料，沒有複現。",
    "左邊：固定 QP36 只傳一輪漏掉 4 台，DDS 補傳後 10 台都抓到。右邊：同一個 DDS 換不同對手，省的比例從 55% 降到 30%、20%；Traffic 對較真實的對手反而較耗資料。",
    "預期提問「為什麼和論文不同？」：環境與隨機性都已排除；主因是對手和它的頻寬預算；其次是預測門檻 0.5 與 GT 0.3 不一致，改成 0.3 後 Dashcam 對 AWStream 約打平；替代資料方向一致，但「物件太小」這個原因還沒驗證。另外 55% 是三類合計：論文 §5.3 說 Dashcam 進步較小，Fig. 9(b) 目測 Dashcam 只省約 30%，和我們對「只看開頭 20%」的 30.3% 相近。",
    "預期提問「為何選這個改善？」：第一輪佔了 DDS 大部分流量，卻對所有影片用同一個 QP。只改第一輪 QP 一件事；規則在推論前寫定，用前 20% 挑、後 80% 評估。",
    "Baseline 是我自己的固定 QP36 DDS，不是論文數字。Dashcam 省 17.8%、F1 只降 0.004；對只看開頭的對手，節省從 30% 擴大到 42%。Traffic 幾乎沒有幫助：CDnet 上 QP 一提高 F1 就掉（推測是物件小，還沒驗證）；highway 開頭太短。",
    "預期提問「什麼最花時間？」：建 AWStream 對手、把環境跑起來。學到頻寬節省是相對值，必須寫清楚對手與評分設定。",
    "AI 工具：Codex 與 Claude Code 協助理解論文、建環境、寫程式與整理簡報；數字都由本人對照實驗紀錄核對。",
]
for sl, note in zip(slides, NOTES):
    sl.notes_slide.notes_text_frame.text = note

prs.save(OUT)
print("wrote", OUT)
