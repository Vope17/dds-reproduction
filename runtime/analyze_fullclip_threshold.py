"""Full-clip comparisons under a chosen prediction threshold (sensitivity analysis, 2026-12-02).

For Traffic (7) and Dashcam (9) clips (vehicle task; Drone uses the persons adapter and is not covered):
  - hindsight cheapest static setting with F1 >= DDS (the main comparison in static_comparison.csv)
  - best static F1 within the DDS byte budget
  - highest-quality static 0.8/QP26
At the author's default (--pred-conf 0.5) it must reproduce static_comparison.csv, otherwise it stops.
Usage: python3 -I analyze_fullclip_threshold.py [--pred-conf 0.3]
"""
import csv, json, os, statistics as st, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import analyze_prefix_baseline as pb  # noqa: E402


def main():
    pb.configure(sys.argv)
    points = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison_quality_points.csv"))):
        points.setdefault(r["sequence"], []).append(r)
    rows = []
    for c in csv.DictReader(open(os.path.join(ROOT, "static_comparison.csv"))):
        if c["genre"] not in ("Traffic", "Dashcam"):
            continue
        n = int(c["frames"])
        rdir = os.path.join(pb.RES, c["profile"], "workspace", "results")
        files = os.listdir(rdir)
        gt = pb.parse(os.path.join(rdir, [f for f in files if f.endswith("_gt")][0]))
        dds_b = int(c["DDS_bytes"])
        dds_f = pb.f1(pb.add(pb.frame_counts(pb.parse(os.path.join(rdir, [f for f in files if "_dds_" in f][0])), gt, n)))
        st_ = [(p["method"], p["resolution"], p["qp"], int(p["total_bytes"]),
                pb.f1(pb.add(pb.frame_counts(pb.parse(os.path.join(rdir, p["method"])), gt, n)))) for p in points[c["sequence"]]]
        ok = [s for s in st_ if s[4] is not None and dds_f is not None and s[4] >= dds_f]
        orc = min(ok, key=lambda s: s[3]) if ok else None
        within = [s for s in st_ if s[3] <= dds_b and s[4] is not None]
        best_within = max(s[4] for s in within) if within else None
        hq = [s for s in st_ if s[1] == "0.8" and s[2] == "26"][0]
        if pb.check_f1():
            exp_m = c["static_method"] or None
            exp_b = float(c["best_static_F1_at_DDS_budget"]) if c["best_static_F1_at_DDS_budget"] else None
            if (orc[0] if orc else None) != exp_m or abs(dds_f - float(c["DDS_F1"])) > 1e-12 or \
               (exp_b is not None and abs(best_within - exp_b) > 1e-12):
                raise SystemExit("STOP: does not reproduce static_comparison.csv for " + c["sequence"])
        rows.append(dict(genre=c["genre"], sequence=c["sequence"], dds_bytes=dds_b, dds_F1=dds_f,
                         oracle=orc[0] if orc else None, oracle_saving=(1 - dds_b / orc[3]) if orc else None,
                         max_static_F1=max(s[4] for s in st_ if s[4] is not None),
                         equal_budget_F1_dds_minus_best=None if best_within is None or dds_f is None else dds_f - best_within,
                         hq_saving=1 - dds_b / hq[3], hq_F1_dds_minus=None if hq[4] is None or dds_f is None else dds_f - hq[4]))
    with open(pb.out("fullclip_threshold.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summary = {}
    for g in ["Traffic", "Dashcam"]:
        L = [r for r in rows if r["genre"] == g]
        s = [r["oracle_saving"] for r in L if r["oracle_saving"] is not None]
        e = [r["equal_budget_F1_dds_minus_best"] for r in L if r["equal_budget_F1_dds_minus_best"] is not None]
        h = [r["hq_F1_dds_minus"] for r in L if r["hq_F1_dds_minus"] is not None]
        summary[g] = dict(n=len(L), mean_dds_F1=st.mean(r["dds_F1"] for r in L if r["dds_F1"] is not None),
                          oracle_attained=len(s), oracle_dds_fewer=sum(x > 0 for x in s),
                          oracle_mean_saving=st.mean(s) if s else None,
                          equal_budget_mean_F1_diff=st.mean(e), equal_budget_dds_more_accurate=sum(x > 0 for x in e),
                          hq_mean_saving=st.mean(r["hq_saving"] for r in L), hq_mean_F1_diff=st.mean(h),
                          hq_dds_F1_ge=sum(x >= 0 for x in h))
    json.dump(dict(pred_conf=pb.PRED_CONF, summary=summary, script_sha256=pb.sha(os.path.abspath(__file__))),
              open(pb.out("fullclip_threshold.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in summary.items():
        print("conf", pb.PRED_CONF, k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
