"""「只偷看開頭」靜態基準（prefix-profiled static baseline）分析。

規則在看結果之前固定（2026-12-02，奇異果同意後由 Claude Code 撰寫）：
1. 片段：static_comparison.csv 的 29 段中，只納入至少 5 個 15 張批次（>= 61 張）的片段。
   Drone 13 段最多 42 張（<= 3 批），沒有足夠的測試段，整類排除。
2. 切分：前 p 比例的批次當「開頭」(prefix)，其餘當「測試段」(test)。
   主分析 p = 20%，敏感度 p = 10%、30%；開頭批次數 = max(1, round(p * 批次數))。
3. 選設定：只看開頭。在 24 種靜態設定中，取開頭 F1 >= DDS 開頭 F1（未四捨五入）且
   開頭 bytes 最少者；若都達不到，取開頭 F1 最高者（同分取 bytes 較少）。
4. 評估：只在測試段比較 DDS 與所選設定的 bytes 與 F1；另列測試段的事後最省（理論上限）
   與最高畫質 0.8/QP26 作參考。
5. F1 用作者 examine.py 的逐影格匹配（GT conf .3、預測 conf .5、IoU .3、max area .04、
   vehicle），逐影格 TP/FP/FN 加總後計算；bytes 來自作者 client log 的逐批大小。
6. 自我檢查：全片加總必須重現 static_comparison_quality_points.csv 的 F1 與 bytes，否則停止。

用法（專案根目錄）：python3 -I reproduction/奇異果_DDS/runtime/analyze_prefix_baseline.py
"""
import csv, json, math, os, re, sys, glob, hashlib, statistics as st

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
BATCH = 15
FRACTIONS = [0.2, 0.1, 0.3]          # first one is the main analysis
GT_CONF, PRED_CONF, MAX_AREA, IOU = 0.3, 0.5, 0.04, 0.3
SUFFIX = ""


def configure(argv):
    """`--pred-conf X` runs a threshold sensitivity analysis (2026-12-02): outputs get a suffix such as
    `_conf03`, and the F1-vs-CSV self-checks (made at the author's 0.5) are skipped; byte checks remain."""
    global PRED_CONF, SUFFIX
    if "--pred-conf" in argv:
        PRED_CONF = float(argv[argv.index("--pred-conf") + 1])
        SUFFIX = "" if PRED_CONF == 0.5 else "_conf" + ("%.1f" % PRED_CONF).replace(".", "")


def check_f1():
    return PRED_CONF == 0.5


def out(name):
    base, ext = os.path.splitext(name)
    return os.path.join(ROOT, base + SUFFIX + ext)
LABELS = "vehicle"                   # examine.py: `label in relevant_classes`


# ---------- author examine.py semantics, per frame ----------
def parse(path):
    boxes = {}
    with open(path) as f:
        for line in f:
            x = line.split(",")
            boxes.setdefault(int(x[0]), []).append(
                (float(x[1]), float(x[2]), float(x[3]), float(x[4]), x[5], float(x[6])))
    return boxes

def keep(bs, conf):
    return [b for b in bs if b[5] >= conf and b[2] * b[3] <= MAX_AREA and b[4] in LABELS]

def iou(a, b):
    x3, y3 = max(a[0], b[0]), max(a[1], b[1])
    x4, y4 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    if x3 > x4 or y3 > y4:
        return 0
    o = (x4 - x3) * (y4 - y3)
    return o / (a[2] * a[3] + b[2] * b[3] - o)

def frame_counts(pred, gt, nframes):
    out = []
    for fid in range(nframes):
        p, g = keep(pred.get(fid, []), PRED_CONF), keep(gt.get(fid, []), GT_CONF)
        tp = sum(1 for a in p if any(iou(a, b) >= IOU for b in g))
        fn = sum(1 for b in g if not any(iou(a, b) >= IOU for a in p))
        out.append((tp, len(p) - tp, fn))
    return out

def f1(c):
    tp, fp, fn = c
    d = 2 * tp + fp + fn
    return None if d == 0 else 2 * tp / d

def add(cs):
    return tuple(map(sum, zip(*cs))) if cs else (0, 0, 0)


# ---------- per-batch bytes from author client logs ----------
RUN = re.compile(r"Running (?:in MPEG mode with resolution \S+|DDS in EMULATION mode) on results/(\S+)")
BASE_MPEG = re.compile(r"client -- INFO -- \d+ -- ([\d.]+)KB sent in base phase")
BASE_DDS = re.compile(r"client -- INFO -- \d+ -- Sent ([\d.]+) in base phase")
SECOND = re.compile(r"client -- INFO -- \d+ -- Sent \d+ regions which have ([\d.]+)KB in second phase")

def index_logs():
    idx = {}
    for log in sorted(glob.glob(os.path.join(RES, "*", "protocol.log"))):
        name, batches = None, None
        def flush():
            if name and batches:
                idx.setdefault(name, []).append((log, batches))
        for line in open(log, errors="replace"):
            m = RUN.search(line)
            if m:
                flush(); name, batches = m.group(1), []
                continue
            if name is None:
                continue
            m = BASE_MPEG.search(line) or BASE_DDS.search(line)
            if m:
                batches.append([float(m.group(1)), 0.0]); continue
            m = SECOND.search(line)
            if m and batches:
                batches[-1][1] += float(m.group(1))
        flush()
    return idx

def batch_bytes(idx, name, total):
    for log, b in idx.get(name, []):
        if round(sum(x + y for x, y in b) * 1024) == total:
            return [round((x + y) * 1024) for x, y in b], log
    raise SystemExit(f"STOP: no log whose batch bytes sum to {total} for {name}")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    configure(sys.argv)
    clips = list(csv.DictReader(open(os.path.join(ROOT, "static_comparison.csv"))))
    points = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison_quality_points.csv"))):
        points.setdefault((r["genre"], r["sequence"]), []).append(r)
    idx = index_logs()
    rows, checks = [], 0
    for c in clips:
        n = int(c["frames"]); nb = math.ceil(n / BATCH)
        base = dict(genre=c["genre"], sequence=c["sequence"], frames=n, batches=nb)
        if nb < 5:
            rows.append(dict(base, status="excluded: fewer than 5 batches")); continue
        rdir = os.path.join(RES, c["profile"], "workspace", "results")
        files = os.listdir(rdir)
        gt_name = [f for f in files if f.endswith("_gt")][0]
        dds_name = [f for f in files if "_dds_" in f and "req_regions" not in f and "segment_size" not in f][0]
        gt = parse(os.path.join(rdir, gt_name))
        cand = {}
        for p in points[(c["genre"], c["sequence"])]:
            cand[p["method"]] = dict(res=p["resolution"], qp=p["qp"], total=int(p["total_bytes"]), f1=float(p["F1"]))
        cand["DDS"] = dict(res="dds", qp="dds", total=int(c["DDS_bytes"]), f1=float(c["DDS_F1"]))
        data = {}
        for name, info in cand.items():
            fname = dds_name if name == "DDS" else name
            fc = frame_counts(parse(os.path.join(rdir, fname)), gt, n)
            full = f1(add(fc))
            if full is None or (check_f1() and abs(full - info["f1"]) > 1e-12):
                raise SystemExit(f"STOP: F1 mismatch {c['sequence']} {name}: {full} vs {info['f1']}")
            bb, _ = batch_bytes(idx, fname, info["total"])
            if len(bb) != nb:
                raise SystemExit(f"STOP: batch count {len(bb)} != {nb} for {fname}")
            bc = [add(fc[i * BATCH:(i + 1) * BATCH]) for i in range(nb)]
            data[name] = dict(info, batch_bytes=bb, batch_counts=bc); checks += 1
        statics = [k for k in data if k != "DDS"]
        hq = [k for k in statics if data[k]["res"] == "0.8" and data[k]["qp"] == "26"][0]
        for frac in FRACTIONS:
            k = max(1, round(frac * nb))
            P, T = range(k), range(k, nb)
            def agg(name, part):
                d = data[name]
                return sum(d["batch_bytes"][i] for i in part), f1(add([d["batch_counts"][i] for i in part]))
            dds_pb, dds_pf = agg("DDS", P)
            dds_tb, dds_tf = agg("DDS", T)
            pre = {s: agg(s, P) for s in statics}
            ok = [s for s in statics if dds_pf is not None and pre[s][1] is not None and pre[s][1] >= dds_pf]
            if ok:
                pick, how = min(ok, key=lambda s: pre[s][0]), "met prefix target"
            else:
                pick = max(statics, key=lambda s: (pre[s][1] if pre[s][1] is not None else -1, -pre[s][0])); how = "fallback: highest prefix F1"
            sb, sf = agg(pick, T)
            test = {s: agg(s, T) for s in statics}
            ok_t = [s for s in statics if dds_tf is not None and test[s][1] is not None and test[s][1] >= dds_tf]
            orc = min(ok_t, key=lambda s: test[s][0]) if ok_t else None
            hb, hf = test[hq]
            rows.append(dict(base, status="included", prefix_fraction=frac, prefix_batches=k, test_batches=nb - k,
                             dds_prefix_F1=dds_pf, picked=pick, picked_rule=how, picked_prefix_F1=pre[pick][1],
                             dds_test_bytes=dds_tb, dds_test_F1=dds_tf, picked_test_bytes=sb, picked_test_F1=sf,
                             saving_vs_picked=1 - dds_tb / sb, F1_DDS_minus_picked=None if sf is None or dds_tf is None else dds_tf - sf,
                             oracle_test=orc, saving_vs_oracle=None if orc is None else 1 - dds_tb / test[orc][0],
                             saving_vs_hq=1 - dds_tb / hb, F1_DDS_minus_hq=None if hf is None or dds_tf is None else dds_tf - hf))
    out_csv = out("prefix_baseline.csv")
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    summary = {}
    for frac in FRACTIONS:
        for g in ["Traffic", "Dashcam", "ALL"]:
            L = [r for r in rows if r.get("prefix_fraction") == frac and (g == "ALL" or r["genre"] == g)]
            if not L:
                continue
            d = [r["F1_DDS_minus_picked"] for r in L if r["F1_DDS_minus_picked"] is not None]
            o = [r["saving_vs_oracle"] for r in L if r["saving_vs_oracle"] is not None]
            summary[f"{int(frac*100)}%/{g}"] = dict(
                n=len(L), mean_saving_vs_picked=st.mean(r["saving_vs_picked"] for r in L),
                median_saving_vs_picked=st.median(r["saving_vs_picked"] for r in L),
                dds_fewer_bytes=sum(r["saving_vs_picked"] > 0 for r in L),
                dds_F1_ge_picked=sum(x >= 0 for x in d), mean_F1_DDS_minus_picked=st.mean(d),
                picked_met_target=sum(r["picked_rule"] == "met prefix target" for r in L),
                oracle_n=len(o), mean_saving_vs_oracle=st.mean(o) if o else None,
                mean_saving_vs_hq=st.mean(r["saving_vs_hq"] for r in L))
    json.dump(dict(pred_conf=PRED_CONF, rules=__doc__, self_checks_passed=checks, summary=summary,
                   inputs={p: sha(os.path.join(ROOT, p)) for p in ["static_comparison.csv", "static_comparison_quality_points.csv"]},
                   script_sha256=sha(os.path.abspath(__file__))),
              open(out("prefix_baseline.json"), "w"), ensure_ascii=False, indent=1)
    print("self-checks passed:", checks)
    for k, v in summary.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
