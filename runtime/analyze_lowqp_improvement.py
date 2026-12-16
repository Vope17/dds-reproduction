"""Analyse the low-QP improvement experiment (rules: IMPROVEMENT_LOWQP_PROTOCOL.md).

Reuses the author-matching F1 and per-batch byte parsing from analyze_prefix_baseline.py,
and the prefix-picked static opponent from prefix_baseline.csv (same 20% split).
Usage: python3 -I reproduction/奇異果_DDS/runtime/analyze_lowqp_improvement.py
"""
import csv, json, math, os, statistics as st, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import analyze_prefix_baseline as pb  # noqa: E402

QPS = [36, 38, 40]
FRAC = 0.2
EPS = [0.01, 0.0, 0.02]  # first is the main analysis


def main():
    pb.configure(sys.argv)
    clips = [r for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison.csv")))
             if r["genre"] in ("Traffic", "Dashcam") and int(r["frames"]) >= 61]
    opp = {r["sequence"]: r for r in csv.DictReader(open(pb.out("prefix_baseline.csv")))
           if r.get("prefix_fraction") == str(FRAC)}
    idx = pb.index_logs()
    rows, checks = [], []
    for c in clips:
        n = int(c["frames"]); nb = math.ceil(n / pb.BATCH); k = max(1, round(FRAC * nb))
        P, T = range(k), range(k, nb)
        prof = os.path.join(pb.RES, c["profile"], "workspace", "results")
        dds36 = [f for f in os.listdir(prof) if "_dds_" in f][0]
        video = dds36.split("_dds_")[0]
        gt = pb.parse(os.path.join(prof, video + "_gt"))
        new = os.path.join(pb.RES, "improve_lowqp_" + c["sequence"], "workspace", "results")
        d = {}
        for q in QPS:
            name = dds36.replace("_dds_0.8_0.8_36_", f"_dds_0.8_0.8_{q}_")
            path = os.path.join(prof if q == 36 else new, name)
            fc = pb.frame_counts(pb.parse(path), gt, n)
            cands = idx.get(name, [])
            if q == 36:
                bb, _ = pb.batch_bytes(idx, name, int(c["DDS_bytes"]))
                if pb.check_f1() and abs(pb.f1(pb.add(fc)) - float(c["DDS_F1"])) > 1e-12:
                    raise SystemExit("STOP: DDS36 F1 mismatch " + c["sequence"])
            else:
                logs = [b for log, b in cands if "improve_lowqp_" in log]
                if len(logs) != 1:
                    raise SystemExit(f"STOP: expected one new log for {name}, got {len(logs)}")
                bb = [round((x + y) * 1024) for x, y in logs[0]]
                stats = {r["video-name"].split("/")[-1]: int(r["total-size"])
                         for r in csv.DictReader(open(os.path.join(os.path.dirname(new), "stats")))}
                if sum(bb) != stats[name]:
                    raise SystemExit(f"STOP: batch bytes {sum(bb)} != stats {stats[name]} for {name}")
            if len(bb) != nb:
                raise SystemExit(f"STOP: batch count mismatch {name}")
            d[q] = dict(bytes=bb, counts=[pb.add(fc[i * pb.BATCH:(i + 1) * pb.BATCH]) for i in range(nb)])
        # determinism check: trafficcam_1 QP36 rerun in the new trial
        if c["sequence"] == "trafficcam_1":
            name = dds36
            rerun = [b for log, b in idx.get(name, []) if "improve_lowqp_" in log]
            same_out = pb.sha(os.path.join(new, name)) == pb.sha(os.path.join(prof, name))
            same_bytes = bool(rerun) and [round((x + y) * 1024) for x, y in rerun[0]] == d[36]["bytes"]
            checks.append(dict(check="trafficcam_1 QP36 rerun", identical_output=same_out, identical_batch_bytes=same_bytes))

        def agg(q, part):
            return sum(d[q]["bytes"][i] for i in part), pb.f1(pb.add([d[q]["counts"][i] for i in part]))

        full = {q: agg(q, range(nb)) for q in QPS}
        pre = {q: agg(q, P) for q in QPS}
        test = {q: agg(q, T) for q in QPS}
        o = opp[c["sequence"]]
        ob, of = float(o["picked_test_bytes"]), float(o["picked_test_F1"])
        for eps in EPS:
            ok = [q for q in QPS if pre[q][1] is not None and pre[36][1] is not None and pre[q][1] >= pre[36][1] - eps]
            q = max(ok) if ok else 36  # prefix F1 undefined (no GT and no predictions): keep the original QP36
            rule = "selected" if ok else "prefix F1 undefined: kept QP36"
            tb, tf = test[q]
            rows.append(dict(genre=c["genre"], sequence=c["sequence"], frames=n, batches=nb, prefix_batches=k, eps=eps,
                             prefix_F1_36=pre[36][1], prefix_F1_38=pre[38][1], prefix_F1_40=pre[40][1], chosen_qp=q, chosen_rule=rule,
                             test_bytes_36=test[36][0], test_F1_36=test[36][1], test_bytes_adaptive=tb, test_F1_adaptive=tf,
                             saving_vs_fixed36=1 - tb / test[36][0], F1_adaptive_minus_36=tf - test[36][1],
                             helped=(tb < test[36][0]) and (tf is not None and test[36][1] is not None and test[36][1] - tf <= 0.01),
                             opp_test_bytes=ob, opp_test_F1=of,
                             saving_vs_opp_before=1 - test[36][0] / ob, F1_vs_opp_before=test[36][1] - of,
                             saving_vs_opp_after=1 - tb / ob, F1_vs_opp_after=tf - of,
                             full_bytes_36=full[36][0], full_F1_36=full[36][1], full_bytes_38=full[38][0],
                             full_F1_38=full[38][1], full_bytes_40=full[40][0], full_F1_40=full[40][1]))
    with open(pb.out("lowqp_improvement.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summary = {}
    for eps in EPS:
        for g in ["Traffic", "Dashcam", "ALL"]:
            L = [r for r in rows if r["eps"] == eps and (g == "ALL" or r["genre"] == g)]
            m = lambda key: st.mean(r[key] for r in L)
            summary[f"eps={eps}/{g}"] = dict(
                n=len(L), chosen={q: sum(r["chosen_qp"] == q for r in L) for q in QPS},
                mean_saving_vs_fixed36=m("saving_vs_fixed36"), sd_saving_vs_fixed36=st.pstdev(r["saving_vs_fixed36"] for r in L),
                mean_F1_change=m("F1_adaptive_minus_36"), helped=sum(r["helped"] for r in L),
                opp_before_dds_fewer=sum(r["saving_vs_opp_before"] > 0 for r in L), opp_before_mean_saving=m("saving_vs_opp_before"),
                opp_after_dds_fewer=sum(r["saving_vs_opp_after"] > 0 for r in L), opp_after_mean_saving=m("saving_vs_opp_after"),
                opp_after_F1_ge=sum(r["F1_vs_opp_after"] >= 0 for r in L))
    json.dump(dict(pred_conf=pb.PRED_CONF, checks=checks, summary=summary, script_sha256=pb.sha(os.path.abspath(__file__)),
                   protocol_sha256=pb.sha(os.path.join(ROOT, "IMPROVEMENT_LOWQP_PROTOCOL.md"))),
              open(pb.out("lowqp_improvement.json"), "w"), ensure_ascii=False, indent=1)
    print("checks:", checks)
    for key, v in summary.items():
        print(key, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
