# Reproducing and Improving DDS

Course project for Seminar (I), 115-1, Department of Computer Science and Information
Engineering, National Yunlin University of Science and Technology.
Author: Jhih-Dong Syu (許智棟), M11517003.

This repository holds a changed-condition reproduction of

> K. Du, A. Pervaiz, X. Yuan, A. Chowdhery, Q. Zhang, H. Hoffmann, and J. Jiang,
> "Server-driven video streaming for deep learning inference," in *Proc. ACM SIGCOMM*,
> 2020, pp. 557–570, doi: [10.1145/3387514.3405887](https://doi.org/10.1145/3387514.3405887).

using the official code [KuntaiDu/dds](https://github.com/KuntaiDu/dds) at commit
`1bf6dae64f65b91606321ae7b60c1ce7abb849a1` (not included here; tracked source unmodified).

## What is here

| Path | Content |
|---|---|
| `final_report/` | Final Report draft (LaTeX + PDF), Progress Check I |
| `presentation2/` | Presentation II slides and the script that builds them |
| `PAPER_VS_REPRODUCTION.md` | Paper vs. reproduction: setup, data and result differences (Chinese) |
| `runtime/REPRODUCTION_REPORT.md` | Main reproduction report (Chinese) |
| `runtime/README.md` | Environment, how to re-verify and re-run (Chinese) |
| `runtime/EXPERIMENT_LOG.md` | Index of every run: command, time, versions, hashes, logs |
| `runtime/LOWQP_IMPROVEMENT.md` | Improvement experiment: per-video first-round QP |
| `runtime/*.py`, `runtime/*.sh` | Experiment, analysis and verification scripts |
| `runtime/*.csv`, `runtime/*.json` | Result tables and audit records |
| `runtime/results/` | Per-run records, logs, configs and summary stats |
| `notes/`, `evidence/` | Reading notes and venue/ranking evidence |

## Not included

- Datasets (author frames, re-downloaded Dashcam videos, CDnet 2014, VisDrone-VID), model
  weights, virtual environments and upstream code: obtain them from the original sources
  listed in `runtime/SOURCE_DATA_AUDIT.md` and the manifests in `runtime/`.
- Raw per-setting detection outputs (about 1.7 GB); the scripts regenerate them.
- The paper PDF and figures; see the DOI above.

## Environment (summary)

Python 3.10.21, TensorFlow 2.10.1, CUDA 11.2.2, cuDNN 8.1.0.77 (uv, locked in
`runtime/requirements-tf210.lock`), NVIDIA RTX 3080 10 GB with TF32 disabled.
Model: TensorFlow 1 Detection Model Zoo `faster_rcnn_resnet101_coco_2018_01_28`.

Logs and run records still show the absolute paths of the original working copy, where
this folder lived as `reproduction/奇異果_DDS/` inside a course repository.

## AI use

AI assistants (OpenAI Codex and Claude Code) helped explain the paper, set up the
environment, write and run the scripts, and draft the documents. The log is in
`AI_USAGE.md`.
