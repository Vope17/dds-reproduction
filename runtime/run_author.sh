#!/usr/bin/env bash
set -euo pipefail
dds_runtime_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
  awstream-*|data-*) ;;
  *tf210) source "$dds_runtime_root/activate-tf210.sh" ;;
  *) source "$dds_runtime_root/activate.sh" ;;
esac
case "${1:-}" in
  probe)
    timeout 600s python "$dds_runtime_root/probe_inference.py" > "$dds_runtime_root/inference_probe.json" 2> "$dds_runtime_root/inference_probe.log"
    ;;
  probe-cpu)
    timeout 600s python "$dds_runtime_root/probe_inference.py" --device cpu > "$dds_runtime_root/inference_probe_cpu.json" 2> "$dds_runtime_root/inference_probe_cpu.log"
    ;;
  probe-tf210)
    timeout 600s python "$dds_runtime_root/probe_inference.py" --trace > "$dds_runtime_root/inference_tf210_gpu.json" 2> "$dds_runtime_root/inference_tf210_gpu.log"
    ;;
  probe-cpu-tf210)
    timeout 600s python "$dds_runtime_root/probe_inference.py" --device cpu > "$dds_runtime_root/inference_tf210_cpu.json" 2> "$dds_runtime_root/inference_tf210_cpu.log"
    ;;
  protocol-gpu-tf210)
    python "$dds_runtime_root/prepare_cpu_trial.py" --trial tf210_gpu_first15
    cd "$dds_runtime_root/results/tf210_gpu_first15/workspace"
    timeout 900s python entrance.py > "$dds_runtime_root/protocol_tf210_gpu.log" 2>&1
    python examine.py trafficcam_1_first15 results stats > "$dds_runtime_root/protocol_tf210_gpu_evaluation.txt" 2> "$dds_runtime_root/protocol_tf210_gpu_evaluation.log"
    ;;
  protocol-full-tf210)
    exec python "$dds_runtime_root/run_recorded_trial.py" --trial tf210_gpu_all306 --frames 306
    ;;
  quality-profile-tf210)
    exec python "$dds_runtime_root/run_recorded_trial.py" --trial tf210_quality_profile306 --frames 306 --profile-from tf210_gpu_all306
    ;;
  protocol-trafficcam2-tf210)
    exec python "$dds_runtime_root/run_recorded_trial.py" --trial tf210_gpu_trafficcam2_all60 --frames 60 --source-video trafficcam_2
    ;;
  recorded-tf210)
    exec python "$dds_runtime_root/run_recorded_trial.py" "${@:2}"
    ;;
  drone-batch-tf210)
    exec python "$dds_runtime_root/run_drone_batch.py" "${@:2}"
    ;;
  cdnet-batch-tf210)
    exec python "$dds_runtime_root/run_drone_batch.py" --catalog derived_cdnet_manifest.json --prefix tf210_cdnet --progress-file cdnet_batch_progress.json --expected-count 5 --include-profiles
    ;;
  data-dashcam-acquire)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/acquire_dashcam_batch.py"
    ;;
  data-continue-pipeline)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/continue_full_pipeline.py"
    ;;
  data-static-report)
    exec "$dds_runtime_root/.venv-report/bin/python" "$dds_runtime_root/finalize_static_comparison.py" "${@:2}"
    ;;
  data-revise-static-report)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/revise_static_report.py"
    ;;
  data-status)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/runtime_status.py"
    ;;
  dashcam-batch-tf210)
    exec python "$dds_runtime_root/run_drone_batch.py" --catalog derived_dashcam_manifest.json --prefix tf210_dashcam --progress-file dashcam_batch_progress.json --expected-count 9 --include-profiles
    ;;
  awstream-build)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/build_awstream.py" "${@:2}"
    ;;
  awstream-fixture)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/run_awstream_fixture.py"
    ;;
  awstream-replay)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/run_awstream_replay.py" "${@:2}"
    ;;
  awstream-diagnose)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/diagnose_awstream_runtime.py" "${@:2}"
    ;;
  awstream-batch)
    exec "$dds_runtime_root/.venv-data/bin/python" "$dds_runtime_root/run_awstream_batch.py" "${@:2}"
    ;;
  experiment)
    cd "$dds_runtime_root/upstream/workspace"
    mkdir -p results
    timeout 1800s python entrance.py > "$dds_runtime_root/experiment.log" 2>&1
    timeout 120s python examine.py trafficcam_1 results stats > "$dds_runtime_root/evaluation.txt" 2> "$dds_runtime_root/evaluation.log"
    ;;
  protocol-cpu)
    python "$dds_runtime_root/prepare_cpu_trial.py"
    cd "$dds_runtime_root/results/cpu_first15/workspace"
    CUDA_VISIBLE_DEVICES=-1 timeout 900s python entrance.py > "$dds_runtime_root/protocol_cpu.log" 2>&1
    python examine.py trafficcam_1_first15 results stats > "$dds_runtime_root/protocol_cpu_evaluation.txt" 2> "$dds_runtime_root/protocol_cpu_evaluation.log"
    ;;
  *) echo 'Usage: bash run_author.sh probe|probe-cpu|protocol-cpu|experiment|probe-tf210|probe-cpu-tf210|protocol-gpu-tf210|protocol-full-tf210|quality-profile-tf210|protocol-trafficcam2-tf210|recorded-tf210 [recorder arguments]|drone-batch-tf210 [--include-profiles]' >&2; exit 2 ;;
esac
