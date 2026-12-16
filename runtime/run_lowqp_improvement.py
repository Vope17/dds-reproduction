"""Run DDS with low QP 38/40 (and 36 for trafficcam_1) for the improvement experiment.

Rules: IMPROVEMENT_LOWQP_PROTOCOL.md. For each clip, a new trial results/improve_lowqp_<seq>/
links the same code as the clip's original DDS-36 trial, reuses its configuration (DDS
instance only, low_qp swept), and links existing GT and mpeg_0.8_{36,38,40} outputs.
Sequential, never overwrites, records commands/time/exit code/hashes in run_record.json.

Usage (project root, any python): python3 -I reproduction/奇異果_DDS/runtime/run_lowqp_improvement.py
"""
import csv, datetime as dt, hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
PROGRESS = os.path.join(ROOT, "lowqp_improvement_progress.json")
QPS = [38, 40]

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def load_yaml_via_env(path):
    out = subprocess.run(["bash", "-c", f'source "{ROOT}/activate-tf210.sh" && python -c "import yaml,json,sys;print(json.dumps(yaml.safe_load(open(sys.argv[1]))))" "{path}"'],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)

def dump_yaml_via_env(obj, path):
    subprocess.run(["bash", "-c", f'source "{ROOT}/activate-tf210.sh" && python -c "import yaml,json,sys;yaml.safe_dump(json.loads(sys.stdin.read()),open(sys.argv[1],\'w\'),allow_unicode=True,sort_keys=False)" "{path}"'],
                   input=json.dumps(obj), text=True, check=True)

def main():
    clips = [r for r in csv.DictReader(open(os.path.join(ROOT, "static_comparison.csv")))
             if r["genre"] in ("Traffic", "Dashcam") and int(r["frames"]) >= 61]
    clips.sort(key=lambda r: (r["genre"] != "Traffic", int(r["frames"])))
    progress = {"started_utc": now(), "protocol_sha256": sha(os.path.join(ROOT, "IMPROVEMENT_LOWQP_PROTOCOL.md")),
                "script_sha256": sha(os.path.abspath(__file__)), "clips": []}
    for c in clips:
        prof_ws = os.path.join(RES, c["profile"], "workspace")
        files = os.listdir(os.path.join(prof_ws, "results"))
        dds36 = [f for f in files if "_dds_" in f][0]
        video = dds36.split("_dds_")[0]
        src_trial = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(os.path.join(prof_ws, "results", dds36)))))
        trial = os.path.join(RES, "improve_lowqp_" + c["sequence"])
        ws = os.path.join(trial, "workspace")
        rec = {"sequence": c["sequence"], "genre": c["genre"], "video": video, "trial": trial,
               "code_from": src_trial}
        if os.path.exists(trial):
            raise SystemExit(f"STOP: {trial} exists; refusing to overwrite")
        os.makedirs(os.path.join(ws, "results"))
        for name in ["backend", "frontend", "dds_utils.py", "play_video.py"]:
            os.symlink(os.path.realpath(os.path.join(src_trial, name)), os.path.join(trial, name))
        for name in ["entrance.py", "examine.py", "frozen_inference_graph.pb"]:
            os.symlink(os.path.realpath(os.path.join(src_trial, "workspace", name)), os.path.join(ws, name))
        needed = [f"{video}_gt"] + [f"{video}_mpeg_0.8_{q}" for q in (36, 38, 40)]
        for name in needed:
            os.symlink(os.path.realpath(os.path.join(prof_ws, "results", name)), os.path.join(ws, "results", name))
        cfg = load_yaml_via_env(os.path.join(src_trial, "workspace", "configuration.yml"))
        dds = [i for i in cfg["instances"] if i["method"] == "dds"]
        assert len(dds) == 1 and dds[0]["low_qp"] == 36 and dds[0]["high_qp"] == 26
        inst = dict(dds[0]); inst["low_qp"] = ([36] if c["sequence"] == "trafficcam_1" else []) + QPS
        cfg["instances"] = [inst]
        dump_yaml_via_env(cfg, os.path.join(ws, "configuration.yml"))
        rec.update(configuration_sha256=sha(os.path.join(ws, "configuration.yml")), low_qps=inst["low_qp"],
                   model_sha256=sha(os.path.join(ws, "frozen_inference_graph.pb")), started_utc=now())
        log = os.path.join(trial, "protocol.log")
        with open(log, "w") as lf:
            rc = subprocess.run(["bash", "-c", f'source "{ROOT}/activate-tf210.sh" && cd "{ws}" && python entrance.py'],
                                stdout=lf, stderr=subprocess.STDOUT).returncode
        rec.update(exit_code=rc, ended_utc=now(), log_sha256=sha(log))
        outs = {}
        for q in inst["low_qp"]:
            name = dds36.replace(f"_dds_0.8_0.8_36_", f"_dds_0.8_0.8_{q}_")
            p = os.path.join(ws, "results", name)
            outs[str(q)] = {"name": name, "sha256": sha(p) if os.path.exists(p) else None}
        rec["outputs"] = outs
        rec["status"] = "ok" if rc == 0 and all(v["sha256"] for v in outs.values()) else "FAILED"
        json.dump(rec, open(os.path.join(trial, "run_record.json"), "w"), ensure_ascii=False, indent=1)
        progress["clips"].append({k: rec[k] for k in ("sequence", "status", "started_utc", "ended_utc", "exit_code")})
        json.dump(progress, open(PROGRESS, "w"), ensure_ascii=False, indent=1)
        print(c["sequence"], rec["status"], rec["started_utc"], rec["ended_utc"], flush=True)
        if rec["status"] != "ok":
            raise SystemExit("STOP: run failed, see " + log)
    progress["ended_utc"] = now()
    json.dump(progress, open(PROGRESS, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
