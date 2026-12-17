# How task mix changes a policy comparison on the SO-101

[← Research index](../) · VLA-POLICIES-01A · 17 December 2026 · Exploratory reanalysis

**How much of a robot’s work would need to involve precision placement for two policy scores to tie?** In one four-task study, the answer is **43.75%** when the other three tasks split the remaining workload equally. A change of one trial outcome moves that estimate substantially.

[Source data](observations.csv) · [Reproduction script](reproduce.py) · [Quaderno in italiano](#quaderno-in-italiano)

## A. Changing how often each task occurs

[Yi Yu and Xinchuan Qiu, arXiv 2606.08881v2, Tables 3 and 6](https://arxiv.org/pdf/2606.08881v2#page=10) report 20 attempts per policy and task after adaptation with 100 demonstrations per task. The rows represent task-specific configurations. A weighted average describes a mix of these configurations. It cannot predict how a single multitask checkpoint would perform.

| SO-101 task | π₀.₅ successes | Wall-X successes | Gap in percentage points |
| --- | ---: | ---: | ---: |
| Pen transfer | 19/20 | 19/20 | 0 |
| Color sorting | 2/20 | 0/20 | +10 |
| Multi-object packing | 11/20 | 6/20 | +25 |
| Precision pen placement | 13/20 | 16/20 | −15 |

We varied only the weight of the last row. With precision share `p`, the gap in percentage points is `(1 − p) × (0 + 10 + 25) / 3 − 15p`. It reaches zero at `p = 7/16`.

| Precision share | Each other task | π₀.₅ | Wall-X | Gap in points |
| ---: | ---: | ---: | ---: | ---: |
| 25% | 25% | 56.25% | 51.25% | +5 |
| 43.75% | 18.75% | 58.44% | 58.44% | 0 |
| 70% | 10% | 61.50% | 68.50% | −7 |

One fewer π₀.₅ placement success (12/20) moves the tie to **36.84%**. One more (14/20) moves it to **53.85%**. These hypothetical changes illustrate sensitivity to one outcome. They provide no confidence interval. Changing the relative weights of the other tasks also changes the tie.

## B. Weighting individual tasks or groups

[Praveen Selvaraj, Lorenzo Uttini and Ville Kuosmanen, ArmnetBench v0.1, Tables 5–6](https://arxiv.org/pdf/2607.24481v1#page=8) report rounded full-success rates. Each selected cell has 30 trials. For each percentage we recovered the unique integer count that rounds to it. ACT is an imitation learning baseline.

| Group | ACT | SmolVLA |
| --- | ---: | ---: |
| Eight single-arm tasks | 66/240 | 36/240 |
| Four bimanual tasks | 3/120 | 18/120 |
| All twelve tasks, equally weighted | 69/360 | 54/360 |
| Two groups, equally weighted | 15% | 15% |

The task sets differ along with the hardware. This comparison cannot isolate the effect of adding a second arm. Starting poses, time limits and camera conditions also limit the comparison.

## C. Varying the number of demonstrations

[Simon Cowling, arXiv 2610.37170v1, Table 6](https://arxiv.org/pdf/2610.37170v1#page=11) compares policies on a pick-and-place task with distractors. We selected ACT and the π₀.₅ action-expert-only variant.

| Demonstrations | 12 | 25 | 50 | 100 | 200 |
| --- | ---: | ---: | ---: | ---: | ---: |
| ACT | 1/40 | 11/40 | 18/40 | 37/40 | 35/40 |
| π₀.₅ | 16/40 | 28/40 | 27/40 | 30/40 | 29/40 |

The observed order changes between 50 and 100 demonstrations. The author reports p = 0.07 at 100 demonstrations. Days and lighting differed, and fixed training steps change how often the model sees each example. These results leave the general effect of demonstration count unresolved.

## Scope and next test

We selected these three preprints retrospectively to illustrate how comparisons can change. They cannot establish how common such reversals are. We kept each study separate and used published aggregates. We ran no new robot trials, reviewed no original videos and trained no policies. Independent replication remains open.

**Proposed test.** Does the relative success of ACT and synchronous SmolVLA depend on the object’s starting region? The [existing SO-101 protocol](https://openrgd.org/research/so101-embodiment-lab/protocol.json) already records `object_start_region`. Predefine central and lateral regions, match poses, balance policy order and report paired differences with uncertainty and interrupted trials. Estimate a crossover only if the two regional gaps have opposite signs.

## Reproduce

From this directory, run `python3 reproduce.py` with Python 3.9+ and no external packages. The script checks the tie and perturbations, reconstructs the group totals, and prints the five ACT gaps from study C in percentage points.

Each [CSV](observations.csv) row holds one aggregate observation. The `study` column maps to sections A–C. In A and C, `value` is a success count. In B, it is the reported whole percentage. The `trials` column always gives the denominator. The five condition labels in C give training demonstration counts.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Il quaderno funziona offline. Sposta il cursore per cambiare la quota di inserimenti di precisione, oppure scegli uno dei tre scenari. Le tabelle riportano i conteggi e i limiti di ogni confronto.
