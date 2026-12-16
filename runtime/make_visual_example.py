"""Visual example for Presentation II: one trafficcam_1 frame, fixed QP36 (one round) vs DDS.

Boxes use the author's examine.py filters (GT conf .3, prediction conf .5, max area .04,
vehicle, IoU .3). Background is the original PNG (encoded frames are not stored).
Usage: .venv-report/bin/python -I make_visual_example.py [frame_id]
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import analyze_prefix_baseline as pb  # noqa: E402

FID = int(sys.argv[1]) if len(sys.argv) > 1 else 83
R = os.path.join(ROOT, "results/tf210_gpu_all306/workspace/results/")
IMG = os.path.join(ROOT, f"upstream/dataset/trafficcam_1/src/{FID:010d}.png")
def add_tc_font(ttc="/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"):
    """matplotlib only registers the first face (JP) of a .ttc; extract the TC face."""
    import tempfile
    from fontTools.ttLib import TTCollection
    for font in TTCollection(ttc).fonts:
        if font["name"].getDebugName(1) == "Noto Sans CJK TC":
            path = os.path.join(tempfile.gettempdir(), "NotoSansCJKTC-Regular.otf")
            if not os.path.exists(path):
                font.save(path)
            font_manager.fontManager.addfont(path)
            return "Noto Sans CJK TC"
    return "Noto Sans CJK JP"

plt.rcParams["font.family"] = [add_tc_font(), "DejaVu Sans"]

gt = pb.keep(pb.parse(R + "trafficcam_1_first306_gt").get(FID, []), pb.GT_CONF)
q36 = pb.keep(pb.parse(R + "trafficcam_1_first306_mpeg_0.8_36").get(FID, []), pb.PRED_CONF)
dds_raw = [b for b in open(R + "trafficcam_1_first306_dds_0.8_0.8_36_26_0.0_twosides_batch_15_0.5_0.3_0.01")
           if b.startswith(f"{FID},")]
dds = []
for line in dds_raw:
    x = line.strip().split(",")
    b = (float(x[1]), float(x[2]), float(x[3]), float(x[4]), x[5], float(x[6]))
    if pb.keep([b], pb.PRED_CONF):
        dds.append((b, x[8]))

img = plt.imread(IMG)
H, W = img.shape[:2]
GREEN, RED, ORANGE = "#1B9E5A", "#D7263D", "#F08A24"

def draw(ax, preds, title, origin=None):
    ax.imshow(img); ax.set_axis_off()
    found = 0
    for g in gt:
        hit = [p for p in preds if pb.iou(p if origin is None else p[0], g) >= pb.IOU]
        if hit:
            found += 1
            second = origin is not None and not any(pb.iou(q, g) >= pb.IOU for q in q36)
            col, lw = (ORANGE, 2.6) if second else (GREEN, 2.0)
        else:
            col, lw = RED, 2.6
        ax.add_patch(Rectangle((g[0] * W, g[1] * H), g[2] * W, g[3] * H, fill=False, ec=col, lw=lw,
                               ls="--" if col == RED else "-"))
    fps = [p for p in preds if not any(pb.iou(p if origin is None else p[0], g) >= pb.IOU for g in gt)]
    ax.set_title(f"{title}\n抓到 {found}／{len(gt)} 台，漏掉 {len(gt) - found}，誤報 {len(fps)}", fontsize=13)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.4))
draw(axes[0], q36, "固定低畫質 0.8／QP36（只傳一輪）")
draw(axes[1], dds, "DDS（QP36 第一輪＋伺服器指定區域以 QP26 補傳）", origin=True)
handles = [Rectangle((0, 0), 1, 1, fill=False, ec=GREEN, lw=2), Rectangle((0, 0), 1, 1, fill=False, ec=ORANGE, lw=2.6),
           Rectangle((0, 0), 1, 1, fill=False, ec=RED, lw=2.6, ls="--")]
fig.legend(handles, ["抓到", "DDS 才抓到（固定 QP36 漏掉）", "漏掉（GT 有、預測沒有）"], loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3, fontsize=11, frameon=False)
fig.text(0.5, 0.085, f"trafficcam_1 第 {FID} 張（作者提供的原始影格；背景為原圖）。整段 306 張：QP36 2,370 KB／F1 0.876；"
         "DDS 3,476 KB／F1 0.901；QP26 8,653 KB／F1 0.904。\n框依作者 examine.py 規則篩選：佔畫面超過 4% 的近景大車不計入。", ha="center", fontsize=9.5, color="#555", linespacing=1.5)
fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.19, wspace=0.03)
out = os.path.join(ROOT, f"visual_example_trafficcam1_frame{FID}")
fig.savefig(out + ".png", dpi=200); fig.savefig(out + ".pdf")
print(out + ".png")
