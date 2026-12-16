# Reproducing and Improving DDS

Reproduction of K. Du *et al.*, "Server-driven video streaming for deep learning inference,"
ACM SIGCOMM 2020 ([doi](https://doi.org/10.1145/3387514.3405887)), with the official code
([KuntaiDu/dds](https://github.com/KuntaiDu/dds) @ `1bf6dae`) on 29 clips: Traffic 7, Dashcam 9,
Drone 13. Changed conditions: public model weights, TF 2.10 on RTX 3080, CDnet/VisDrone clips
in place of unavailable originals. Details: [PAPER_VS_REPRODUCTION.md](PAPER_VS_REPRODUCTION.md).

## Reproduction vs. paper

**Paper claim (§5.2, Fig. 9):** DDS uses 55% less bandwidth than AWStream with the same or higher F1.

**Sanity check (author README example, `trafficcam_1`):**

| | Author README | Ours |
|---|---|---|
| DDS | 3474 KB, F1 0.901 | 3475 KB, F1 0.901 |
| QP 26 | 8652 KB, F1 0.904 | 8653 KB, F1 0.904 |

**Bandwidth saved by DDS** (mean; positive = DDS cheaper). The paper's AWStream setting
selection is not released, so four baselines are used:

| Baseline | Dashcam | Traffic | Drone |
|---|---|---|---|
| Highest quality (0.8 / QP 26) | **55%**, F1 +0.002 | 50%, F1 −0.071 | 50%, F1 −0.092 |
| Profiled on first 20% of clip | **30%**, cheaper and F1 ≥ on 9/9 | −28% | too short |
| AWStream online profiling, same budget | DDS F1 **+0.024**, 9/9 | DDS F1 −0.053 | too short |
| Offline best of 24 settings (oracle) | 20% (1 clip comparable) | −51% | −57% |

- **Dashcam** (the authors' original video list) agrees with the paper: 55% vs. high quality,
  about 30% vs. a realistic profiling baseline.
- **Traffic and Drone** (mostly substitute data) do not reproduce the saving.
- At prediction threshold 0.3 instead of 0.5, Dashcam vs. AWStream online is near break-even (+3%).
- Not tested: segmentation (42%), face recognition (36%), response delay.

## Improvement: per-video first-round QP

Only one change: DDS's first-round QP is chosen per video from {36, 38, 40} using the first 20%
of the clip (allowing an F1 drop of at most 0.01), instead of a fixed QP 36. Evaluated on the
remaining 80%. Details: [runtime/LOWQP_IMPROVEMENT.md](runtime/LOWQP_IMPROVEMENT.md).

| | Bytes saved vs. fixed QP 36 | F1 change | Saving vs. 20%-profiled baseline |
|---|---|---|---|
| **Dashcam (9)** | **17.8% ± 13.4%** | −0.004 | 30% → **42%** |
| Traffic (6) | 3.8% ± 5.6% | −0.015 | −28% → −25% |

At prediction threshold 0.3 the Dashcam saving is 13.5% (F1 −0.004).

Report draft: [final_report/main.pdf](final_report/main.pdf).
