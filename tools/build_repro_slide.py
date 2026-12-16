"""Add a DDS reproduction appendix slide after the Experiments slide (slide11.xml).
Usage: python3 build_repro_slide.py <unpacked_dir>
"""
import sys, re, os
from xml.sax.saxutils import escape

U = sys.argv[1]
P = lambda *a: os.path.join(U, *a)
EMU = 914400
TEAL, DARK, GRAY, PANEL, LINE, TAKE = "0F6E80", "1B2A3A", "64748B", "EEF3F5", "B4C4CD", "A9C7D1"
RUST = "B5523B"
_id = [3000]

def nid():
    _id[0] += 1
    return _id[0]

def rpr(sz, b=False, color=DARK):
    return f'<a:rPr lang="zh-TW" sz="{sz}" b="{1 if b else 0}"><a:solidFill><a:srgbClr val="{color}" /></a:solidFill></a:rPr>'

def para(runs, algn="l", spc_after=0):
    """runs: list of (text, sz, bold, color)"""
    sp = f'<a:spcAft><a:spcPts val="{spc_after}" /></a:spcAft>' if spc_after else ""
    body = "".join(f'<a:r>{rpr(sz, b, c)}<a:t>{escape(t)}</a:t></a:r>' for t, sz, b, c in runs)
    return f'<a:p><a:pPr algn="{algn}">{sp}</a:pPr>{body}</a:p>'

def textbox(name, x, y, w, h, paras, anchor="t"):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{nid()}" name="{name}" /><p:cNvSpPr txBox="1" /><p:nvPr /></p:nvSpPr>'
            f'<p:spPr bwMode="auto"><a:xfrm><a:off x="{x}" y="{y}" /><a:ext cx="{w}" cy="{h}" /></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst /></a:prstGeom><a:noFill /></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}" /><a:lstStyle />'
            + "".join(paras) + '</p:txBody></p:sp>')

def rrect(name, x, y, w, h, fill, adj=8451):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{nid()}" name="{name}" /><p:cNvSpPr /><p:nvPr /></p:nvSpPr>'
            f'<p:spPr bwMode="auto"><a:xfrm><a:off x="{x}" y="{y}" /><a:ext cx="{w}" cy="{h}" /></a:xfrm>'
            f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {adj}" /></a:avLst></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}" /></a:solidFill><a:ln w="0"><a:noFill /></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr /><a:lstStyle /><a:p><a:endParaRPr /></a:p></p:txBody></p:sp>')

def cell(text, header=False, sz=1100, color=None):
    fill = TEAL if header else "FFFFFF"
    col = color or ("FFFFFF" if header else DARK)
    ln = "".join(f'<a:{s} w="7620" algn="ctr"><a:solidFill><a:srgbClr val="{LINE}" /></a:solidFill></a:{s}>' for s in ("lnL", "lnR", "lnT", "lnB"))
    return (f'<a:tc><a:txBody><a:bodyPr /><a:lstStyle /><a:p><a:r>{rpr(sz, header, col)}<a:t>{escape(text)}</a:t></a:r></a:p></a:txBody>'
            f'<a:tcPr marL="64008" marR="64008" marT="27432" marB="27432" anchor="ctr">{ln}<a:solidFill><a:srgbClr val="{fill}" /></a:solidFill></a:tcPr></a:tc>')

def table(name, x, y, widths, rows, row_h=256032):
    grid = "".join(f'<a:gridCol w="{w}" />' for w in widths)
    trs = ""
    for i, r in enumerate(rows):
        cells = "".join(cell(c if isinstance(c, str) else c[0], header=(i == 0), color=None if isinstance(c, str) else c[1]) for c in r)
        trs += f'<a:tr h="{row_h}">{cells}</a:tr>'
    return (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{nid()}" name="{name}" /><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1" /></p:cNvGraphicFramePr><p:nvPr /></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{x}" y="{y}" /><a:ext cx="{sum(widths)}" cy="{row_h * len(rows)}" /></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" /><a:tblGrid>{grid}</a:tblGrid>{trs}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')

# ---------- build slide21 from slide11 header shapes ----------
src = open(P("ppt/slides/slide11.xml"), encoding="utf-8").read()
head_end = src.index('<p:sp><p:nvSpPr><p:cNvPr id="1996274724" name="data" />')
tail_start = src.index('</p:spTree>')
head = src[:head_end].replace("Paper 3 · Experiments 實驗與結果", "Paper 3 · Reproduction 復現結果（補充）")
assert "Reproduction" in head

L_X, R_X, PANEL_W = 548640, 6172200, 5448300
PAD = 228600
PANEL_Y, PANEL_H = 1298448, 2194560          # 1.42in, 2.4in
HEAD_Y = PANEL_Y + 137160
TBL_Y = PANEL_Y + 512064
TBL_W = PANEL_W - 2 * PAD                     # 4991100

shapes = []
shapes.append(rrect("setup panel", L_X, PANEL_Y, PANEL_W, PANEL_H, PANEL))
shapes.append(rrect("results panel", R_X, PANEL_Y, PANEL_W, PANEL_H, PANEL))
shapes.append(textbox("setup heading", L_X + PAD, HEAD_Y, TBL_W, 276225,
                      [para([("Setup 復現條件（與論文的差異）", 1600, True, TEAL)])]))
shapes.append(textbox("results heading", R_X + PAD, HEAD_Y, TBL_W, 276225,
                      [para([("Results 換個對手，結論就不同", 1600, True, TEAL)])]))
shapes.append(table("setup table", L_X + PAD, TBL_Y, [640080, 1600200, 2750820], [
    ["項目", "論文 [8]", "本次復現"],
    ["模型", "FasterRCNN-R101", "同架構，官方 COCO 預訓練權重"],
    ["資料", "作者 7／9／13 段", "片數相同；Traffic 5 段、Drone 全部替代"],
    ["對照", "AWStream（線上調整）", "① 事後最省 †　② 最高畫質 0.8／QP26"],
    ["網路", "Emulator，穩定網路", "不經網路，只計編碼後 bytes"],
]))
NEG, POS = RUST, TEAL
shapes.append(table("results table", R_X + PAD, TBL_Y, [868680, 731520, 1691640, 1699260], [
    ["類別", "DDS F1", "① 對事後最省 †", "② 對最高畫質"],
    ["Traffic", "0.641", ("−51%（1／7 段較省）", NEG), ("+50%（F1 −0.07）", POS)],
    ["Dashcam", "0.860", ("+20%（僅 1 段）*", POS), ("+55%（F1 +0.00）", POS)],
    ["Drone", "0.540", ("−57%（3／13 段較省）", NEG), ("+50%（F1 −0.09）", POS)],
    ["全部 29 段", "—", ("5／21 段較省", NEG), ("平均 +52%", POS)],
]))

CARD_Y, CARD_H, GAP = 3749040, 1325880, 274320     # 4.1in, 1.45in
CARD_W = (11068050 - 2 * GAP) // 3
cards = [
    ("+55%", POS, "對手＝最高畫質：Dashcam", "DDS 省 55%、F1 相當，與論文一致；全部 29 段平均省 52%"),
    ("3／18", NEG, "對手＝事後最省：替代資料", "CDnet＋VisDrone 中 DDS 較省的片數；多數片段 DDS 用得較多"),
    ("理論上限", NEG, "事後最省＝作弊版對手", "先用 GT 算出 24 種設定的 F1，再對準 DDS 的 F1 挑選；真實串流系統無法事先知道"),
]
for i, (num, col, label, desc) in enumerate(cards):
    x = L_X + i * (CARD_W + GAP)
    shapes.append(rrect(f"card {i+1}", x, CARD_Y, CARD_W, CARD_H, PANEL))
    shapes.append(textbox(f"card {i+1} text", x + PAD, CARD_Y + 164592, CARD_W - 2 * PAD, CARD_H - 2 * 164592, [
        para([(num, 2800, True, col)], spc_after=300),
        para([(label, 1200, True, DARK)], spc_after=200),
        para([(desc, 1100, False, GRAY)]),
    ]))

shapes.append(rrect("takeaway", L_X, 5303520, 11068050, 393192, TAKE, 13333))
shapes.append(textbox("takeaway text", L_X + PAD, 5303520, 10610850, 393192, [
    para([("Takeaway 重點：55% 取決於對手——對高畫質串流成立（Dashcam 省 55%、F1 相當），對事後最省基準不成立。", 1400, True, DARK)])], anchor="ctr"))
shapes.append(textbox("source", L_X, 5824728, 10469880, 457200, [
    para([("† 事後最省：24 種設定中 F1 ≥ DDS 且 bytes 最少者。* Dashcam 另 8 段無設定達標。節省 = 1 − DDS bytes ÷ 對手 bytes，負值表示 DDS 用得較多；F1 以原畫質模型輸出為參考答案。", 1000, False, GRAY)]),
    para([("論文數字：[8] p. 9 §5.2。復現：作者程式 commit 1bf6dae，自行執行；數據見 runtime/static_comparison.csv 與 static_comparison_quality_points.csv。", 1000, False, GRAY)]),
]))

slide = head + "".join(shapes) + src[tail_start:]
open(P("ppt/slides/slide21.xml"), "w", encoding="utf-8").write(slide)

# rels: layout + notes only (no image)
rels = open(P("ppt/slides/_rels/slide11.xml.rels"), encoding="utf-8").read()
rels = re.sub(r'<Relationship Id="rId3"[^>]*image[^>]*/>', "", rels).replace("notesSlide11.xml", "notesSlide21.xml")
assert "image" not in rels
open(P("ppt/slides/_rels/slide21.xml.rels"), "w", encoding="utf-8").write(rels)

# notes
notes = open(P("ppt/notesSlides/notesSlide11.xml"), encoding="utf-8").read()
ns, ne = notes.index("<a:p>", notes.index('name="Notes Placeholder 2"')), notes.index("</p:txBody>", notes.index('name="Notes Placeholder 2"'))
lines = [
    "約 40–60 秒，補充頁，可在問答時使用。",
    "我們用作者公開的程式自行重跑。作者權重與部分影片已失效，模型改用同架構的官方預訓練權重，Traffic 有 5 段、Drone 全部改用公開替代資料。作者 README 附的 trafficcam_1 範例數字已重現。",
    "結論取決於對手。如果對手是最高畫質 0.8／QP26，也就是頻寬夠就全用高畫質，DDS 平均省 52%；Dashcam 省 55% 且 F1 相當，和論文一致。Traffic 與 Drone 雖然也省約 50%，但 DDS 的 F1 低了 0.07 到 0.09。",
    "如果對手是事後最省，也就是先用 GT 算出 24 種設定的 F1，再挑出剛好達到 DDS F1 的最便宜設定，DDS 在 21 段可比較的影片中只有 5 段較省。",
    "但事後最省是作弊版的理論上限，真實串流系統無法事先知道每種畫質的準確度；DDS 的優勢正是不需要事先知道，由伺服器即時回報哪裡要補傳。",
    "因此在我們的條件下，55% 在高畫質對手下大致成立，在理想對手下不成立；資料、權重與比較基準都和論文不同，不能據此否定原論文。",
]
notes = notes[:ns] + "".join(f"<a:p><a:r><a:t>{escape(t)}</a:t></a:r></a:p>" for t in lines) + notes[ne:]
open(P("ppt/notesSlides/notesSlide21.xml"), "w", encoding="utf-8").write(notes)
open(P("ppt/notesSlides/_rels/notesSlide21.xml.rels"), "w", encoding="utf-8").write(
    open(P("ppt/notesSlides/_rels/notesSlide11.xml.rels"), encoding="utf-8").read().replace("slide11.xml", "slide21.xml"))

# content types
ct = open(P("[Content_Types].xml"), encoding="utf-8").read()
for part, kind in (("/ppt/slides/slide21.xml", "slide"), ("/ppt/notesSlides/notesSlide21.xml", "notesSlide")):
    if part not in ct:
        ct = ct.replace("</ns0:Types>", f'<ns0:Override PartName="{part}" ContentType="application/vnd.openxmlformats-officedocument.presentationml.{kind}+xml" /></ns0:Types>')
open(P("[Content_Types].xml"), "w", encoding="utf-8").write(ct)

# presentation rels + slide order
pr = open(P("ppt/_rels/presentation.xml.rels"), encoding="utf-8").read()
rid = "rId%d" % (max(int(n) for n in re.findall(r'Id="rId(\d+)"', pr)) + 1)
pr = pr.replace("</ns0:Relationships>", f'<ns0:Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide21.xml" /></ns0:Relationships>')
open(P("ppt/_rels/presentation.xml.rels"), "w", encoding="utf-8").write(pr)
px = open(P("ppt/presentation.xml"), encoding="utf-8").read()
sid = max(int(n) for n in re.findall(r'<p:sldId id="(\d+)"', px)) + 1
anchor = '<p:sldId id="266" r:id="rId12" />'
assert anchor in px
px = px.replace(anchor, anchor + f'<p:sldId id="{sid}" r:id="{rid}" />')
open(P("ppt/presentation.xml"), "w", encoding="utf-8").write(px)

# References slide: outdated sentence
s14 = open(P("ppt/slides/slide14.xml"), encoding="utf-8").read()
old = "沿用全組引用編號；本檔為個人抽取版，復現尚未執行。"
assert s14.count(old) == 1
s14 = s14.replace(old, "沿用全組引用編號；本檔為個人抽取版。復現補充頁：ChatGPT 協助執行實驗，Claude Code 協助核對數字與製頁。")
open(P("ppt/slides/slide14.xml"), "w", encoding="utf-8").write(s14)
print("ok", rid, sid)
