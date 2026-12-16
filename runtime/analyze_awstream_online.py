"""AWStream online-profiling opponent, simulated offline (rules: AWSTREAM_ONLINE_PROTOCOL.md).

Follows awstream-upstream profiling/evaluation/src/bin/online.rs (Online::online():
train_duration 3, update_interval 1, no trigger) and profile.rs (pareto, find_param).
Usage: python3 -I reproduction/奇異果_DDS/runtime/analyze_awstream_online.py
"""
import csv, json, math, os, statistics as st, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import analyze_prefix_baseline as pb  # noqa: E402

TRAIN, INTERVAL = 3, 1
FIRST_EVAL = TRAIN + 2            # first update after chunk 4 takes effect at chunk 5
KS = [round(0.5 + 0.1 * i, 1) for i in range(36)]   # 0.5 .. 4.0
SECONDS_PER_CHUNK = 15.0          # 15 frames at the paper's 1 FPS


def mbps(b):
    return b * 8 / 1e6 / SECONDS_PER_CHUNK


def pareto_sorted(profile, dedup=True):
    """profile.rs Profile::pareto(): keep non-dominated, sort by bandwidth desc (stable), dedup round(bw*10)."""
    keep = [c for c in profile if not any(o[1] < c[1] and o[2] > c[2] for o in profile)]
    keep = sorted(keep, key=lambda c: -c[1])
    if not dedup:
        return keep
    out = []
    for c in keep:
        if not out or round(out[-1][1] * 10) != round(c[1] * 10):
            out.append(c)
    return out


def find_param(pareto, target):
    """profile.rs Pareto::find_param(): first entry with bandwidth < target; protocol fallback: lowest bandwidth."""
    for c in pareto:
        if c[1] < target:
            return c[0], False
    return pareto[-1][0], True


def simulate(cfgs, data, nb, start, target_mbps, dedup):
    working, used, fallbacks, undefined_keeps = start, [], 0, 0
    for c in range(nb):
        used.append(working)
        if c > TRAIN and (c - TRAIN) % INTERVAL == 0:
            window = range(c - TRAIN + 1, c + 1)
            prof = []
            for k in cfgs:
                accs = [pb.f1(data[k]["counts"][i]) for i in window]
                accs = [a for a in accs if a is not None]
                if accs:
                    prof.append((k, st.mean(mbps(data[k]["bytes"][i]) for i in window), st.mean(accs)))
            if not prof:
                undefined_keeps += 1; continue
            working, fb = find_param(pareto_sorted(prof, dedup), target_mbps)
            fallbacks += fb
    return used, fallbacks, undefined_keeps


def main():
    pb.configure(sys.argv)
    clips = [r for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison.csv")))
             if r["genre"] in ("Traffic", "Dashcam") and math.ceil(int(r["frames"]) / pb.BATCH) >= 10]
    points = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison_quality_points.csv"))):
        points.setdefault(r["sequence"], []).append(r)
    idx = pb.index_logs()
    rows = []
    for c in clips:
        n = int(c["frames"]); nb = math.ceil(n / pb.BATCH)
        rdir = os.path.join(pb.RES, c["profile"], "workspace", "results")
        files = os.listdir(rdir)
        gt = pb.parse(os.path.join(rdir, [f for f in files if f.endswith("_gt")][0]))
        dds_name = [f for f in files if "_dds_" in f][0]
        cfg_rows = sorted(points[c["sequence"]], key=lambda p: (-float(p["resolution"]), int(p["qp"])))
        data = {}
        for p in cfg_rows + [{"method": dds_name, "total_bytes": c["DDS_bytes"], "F1": c["DDS_F1"]}]:
            fc = pb.frame_counts(pb.parse(os.path.join(rdir, p["method"])), gt, n)
            if pb.check_f1() and abs(pb.f1(pb.add(fc)) - float(p["F1"])) > 1e-12:
                raise SystemExit("STOP: F1 mismatch " + p["method"])
            bb, _ = pb.batch_bytes(idx, p["method"], int(p["total_bytes"]))
            if len(bb) != nb:
                raise SystemExit("STOP: batch count " + p["method"])
            data[p["method"]] = dict(bytes=bb, counts=[pb.add(fc[i * pb.BATCH:(i + 1) * pb.BATCH]) for i in range(nb)])
        cfgs = [p["method"] for p in cfg_rows]
        start = [p["method"] for p in cfg_rows if p["resolution"] == "0.8" and p["qp"] == "26"][0]
        E = range(FIRST_EVAL, nb)
        dds_b = sum(data[dds_name]["bytes"][i] for i in E)
        dds_f = pb.f1(pb.add([data[dds_name]["counts"][i] for i in E]))
        dds_full_b, dds_full_f = sum(data[dds_name]["bytes"]), pb.f1(pb.add(data[dds_name]["counts"]))
        per_chunk_target = dds_b / len(E)
        for dedup in (True, False):
            for k in KS:
                used, fb, und = simulate(cfgs, data, nb, start, mbps(k * per_chunk_target), dedup)
                aws_b = sum(data[used[i]]["bytes"][i] for i in E)
                aws_f = pb.f1(pb.add([data[used[i]]["counts"][i] for i in E]))
                rows.append(dict(genre=c["genre"], sequence=c["sequence"], chunks=nb, eval_chunks=len(E), dedup=dedup, k=k,
                                 dds_eval_bytes=dds_b, dds_eval_F1=dds_f, aws_eval_bytes=aws_b, aws_eval_F1=aws_f,
                                 aws_over_dds_bytes=aws_b / dds_b, F1_dds_minus_aws=None if aws_f is None or dds_f is None else dds_f - aws_f,
                                 switches=sum(used[i] != used[i - 1] for i in range(1, nb)), distinct_configs=len(set(used[FIRST_EVAL:])),
                                 fallback_lowest=fb, undefined_keep=und,
                                 aws_full_bytes=sum(data[used[i]]["bytes"][i] for i in range(nb)),
                                 aws_full_F1=pb.f1(pb.add([data[used[i]]["counts"][i] for i in range(nb)])),
                                 dds_full_bytes=dds_full_b, dds_full_F1=dds_full_f))
    with open(pb.out("awstream_online.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    summary, per_clip = {}, []
    for dedup in (True, False):
        for c in clips:
            L = [r for r in rows if r["sequence"] == c["sequence"] and r["dedup"] == dedup]
            eq = [r for r in L if r["k"] == 1.0][0]
            met = [r for r in L if r["aws_eval_F1"] is not None and r["aws_eval_F1"] >= r["dds_eval_F1"]]
            m = min(met, key=lambda r: r["k"]) if met else None
            per_clip.append(dict(dedup=dedup, genre=c["genre"], sequence=c["sequence"],
                                 equal_budget_F1_dds_minus_aws=eq["F1_dds_minus_aws"], equal_budget_aws_over_dds_bytes=eq["aws_over_dds_bytes"],
                                 equal_budget_switches=eq["switches"],
                                 min_k_matching_dds_F1=m["k"] if m else None,
                                 saving_at_match=(1 - m["dds_eval_bytes"] / m["aws_eval_bytes"]) if m else None))
        for g in ["Traffic", "Dashcam", "ALL"]:
            P = [p for p in per_clip if p["dedup"] == dedup and (g == "ALL" or p["genre"] == g)]
            s = [p["saving_at_match"] for p in P if p["saving_at_match"] is not None]
            d = [p["equal_budget_F1_dds_minus_aws"] for p in P if p["equal_budget_F1_dds_minus_aws"] is not None]
            summary[f"dedup={dedup}/{g}"] = dict(
                n=len(P), equal_budget_mean_F1_dds_minus_aws=st.mean(d), equal_budget_dds_more_accurate=sum(x > 0 for x in d),
                equal_budget_mean_aws_over_dds_bytes=st.mean(p["equal_budget_aws_over_dds_bytes"] for p in P),
                matched=len(s), not_matched_up_to_4x=len(P) - len(s),
                mean_saving_at_match=st.mean(s) if s else None, median_saving_at_match=st.median(s) if s else None,
                min_saving=min(s) if s else None, max_saving=max(s) if s else None)
    with open(pb.out("awstream_online_per_clip.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(per_clip[0])); w.writeheader(); w.writerows(per_clip)
    json.dump(dict(pred_conf=pb.PRED_CONF, summary=summary, script_sha256=pb.sha(os.path.abspath(__file__)),
                   protocol_sha256=pb.sha(os.path.join(ROOT, "AWSTREAM_ONLINE_PROTOCOL.md"))),
              open(pb.out("awstream_online.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in summary.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})
    for p in per_clip:
        if p["dedup"]:
            print(p["genre"][:7].ljust(8), p["sequence"][:18].ljust(19),
                  "eq-budget dF1 %+.3f aws/dds bytes %.2f sw %d" % (p["equal_budget_F1_dds_minus_aws"], p["equal_budget_aws_over_dds_bytes"], p["equal_budget_switches"]),
                  "| match k", p["min_k_matching_dds_F1"], "saving", None if p["saving_at_match"] is None else "%+.1f%%" % (100 * p["saving_at_match"]))


if __name__ == "__main__":
    main()
