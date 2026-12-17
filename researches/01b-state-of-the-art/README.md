# When does the starting position change which policy to choose?

[Research index](../) · **VLA-POLICIES-01B** · State of the Art & Research Gap Analysis · 17 December 2026

**Count every attempt before changing the weights.** On ten SO-101 layouts in one study, SmolVLA completed 56 of 200 trials. Only 106 trials met the study’s movement criterion. Among those, the completion rate was 52.83%. Across all attempts it was 28%. ACT completed 102 of 200 (51%) and started every time. Selecting episodes by whether the robot moved changes the apparent ordering.

Our proposed test asks whether the choice between **two fixed configurations** survives changes in how frequently a job starts near the edge of the workspace. The evidence below explains why that question remains open. ACT is an imitation learning baseline. SmolVLA uses vision, language and action.

[Review of 24 works](review.md) · [Annotated sources](sources.csv) · [Observations](observations.csv) · [Calculations](reproduce.py) · [Quaderno in italiano](#quaderno-in-italiano)

## Three checks on the same pair of methods

The studies use different tasks, training data, checkpoints and scoring. We compute each contrast **within one study**. Positive gaps favor SmolVLA. All calculations are descriptive. No new robot trials were run.

### 1. A smaller lead can stay positive

In [Shukor et al., Table 4 and accompanying text](https://arxiv.org/pdf/2506.01844v1#page=11), the same brick-transfer task has two placement regimes.

| Published score on SO-101 | ACT | SmolVLA | Gap |
| --- | ---: | ---: | ---: |
| In distribution | 70% | 90% | +20 pp |
| Novel object positions | 40% | 50% | +10 pp |

If the share of novel placements is `p` between 0 and 1, the reported-score gap is `20 − 10p` percentage points. No mixture of these two rows reverses the order. The table does not supply the joint trial outcomes. We retain the scores as published, without inferring counts or a precise placement effect. **Novel** describes training exposure. **Lateral** describes geometry. A lateral pose may be familiar.

### 2. A change of denominator can look like a reversal

[Simon Cowling, Tables 6, 7, 9 and 18](https://arxiv.org/pdf/2610.37170v1#page=30) tested a green-ball transfer with two distractors. We restrict ACT to the ten common layouts N00–N09, matching the paper’s main comparison. All five demonstration budgets are pooled here.

| Question | ACT | SmolVLA | Gap |
| --- | ---: | ---: | ---: |
| Does the arm meet the movement criterion? | 200/200 | 106/200 | −47 pp |
| Does it finish, given movement? | 102/200 | 56/106 | +1.83 pp |
| Does it finish from the assigned start? | 102/200 | 56/200 | −23 pp |

The paper defines movement by a joint excursion of at least 60° from its initial position (§3.6). This criterion belongs to that study. Its conditional results diagnose execution after movement. The two policies retain different sets of attempts under that condition. For SmolVLA, `106/200 × 56/106 = 56/200`.

**What happens within a layout?** In N01, SmolVLA completed 8 of 10 starts, or 8 of 20 assigned attempts. ACT completed 9 of 20. Across all ten layouts, the conditional rates put SmolVLA higher in five. Counting all attempts puts ACT higher in nine, with a tie in N04. Consequently no common nonnegative weighting of these ten observed layout rates can put SmolVLA strictly ahead under the all-attempt definition. A workload entirely on N04 ties. This conclusion refers to the pooled sample only.

**A check on pooling.** At 50 demonstrations SmolVLA completed 21/40 and ACT 18/40. At 100 demonstrations they completed 14/40 and 37/40 respectively. Table 6 groups the same trials by budget that Table 18 groups by layout. Their margins cannot tell us what happened in N01 at 50 demonstrations. We do not join the two tables as if they were trial logs.

**How we recovered the denominators.** Sections 3.2 and 3.5 and Tables 4 and 6 give 20 comparison blocks per method, with one attempt at each common layout per block. Table 18 reports SmolVLA denominators only for trials that started. We restored the *planned common-layout denominator* of 20 per layout, checked the 106 starts and 94 non-starts against Tables 7 and 9, and reconciled successful deliveries with Table 6. Table 7 includes 300 ACT trials, of which 100 at extra placements fall outside this comparison. All 300 started.

**Limit.** The author reports possible scene-order slips in two blocks (§7), different evaluation days and changing light. The [linked analysis, §§7.3–7.4](https://arxiv.org/html/2611.00283v1) shows how camera visibility and distance from training positions can coincide. A nominal layout label is weaker evidence than a checked initial image. No causal effect of position follows from these tables.

### 3. A different workload can change the observed order

[VLA-REPLICA v2, §§3.3 and 4.1–4.2, Tables 3 and 4](https://arxiv.org/html/2605.20774v2) provides a useful contrast. We grouped its in-distribution tasks by whether they require a requested repetition count. Tasks 8–10 involve shaking, lifting or pressing a specified number of times. The other seven tasks form the comparison group.

| In-distribution tasks | ACT | SmolVLA | Gap |
| --- | ---: | ---: | ---: |
| Tasks 1–7 | 23/105 | 38/105 | +14.29 pp |
| Counting, tasks 8–10 | 9/45 | 6/45 | −6.67 pp |
| Each task weighted equally | 32/150 | 44/150 | +8 pp |

Each published mean covers three rounds of five binary trials. We used the unique integer numerator out of 15 compatible with each two-decimal mean. We did not recover the pairing of individual outcomes.

Let `q` be the share of counting jobs. Weight tasks equally inside each group. Our gap in proportions is `(1 − q) / 7 − q / 15`, which vanishes at **15/22 ≈ 68.18%**. The suite itself assigns counting a 30% share. One fewer or one extra SmolVLA counting success moves the tie to 61.64% or 76.27%. This is an arithmetic sensitivity check. The grouping was chosen after reading the results, and the crossing carries no confidence guarantee.

The first check varies **novelty**, the second changes the **population counted**, and the third varies **task frequency**. None estimates a switch between center and side for fixed checkpoints on a single transfer task.

## What we would test next

**Question.** On one SO-101 transfer setup, for which plausible shares of lateral starts does the evidence favor ACT, synchronous SmolVLA, or neither by a practically important margin?

Use the existing [OpenRGD protocol](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json) and its [planned SO101-X103 comparison](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json). This is an analysis proposal. The public record holds no measured X103 result. The existing 20 matched trials per condition are an operational minimum. Required precision for a regional comparison remains to be determined.

1. **Fix the comparison.** Predeclare the two checkpoints, shared data split and training budget, object, destination, reset tolerance, cameras, time limit and synchronous execution settings. Keep the existing success and stop rules. Treat the outcome as a comparison of these systems. A claim about model families would require independent training runs.
2. **Verify starts.** Define central and lateral regions in advance within the validated workspace. Balance height, depth and left/right coverage where feasible. Check object visibility and distance to training examples in each region. If those factors cannot be separated, restrict the conclusion to the observed layouts.
3. **Pair attempts.** Repeat verified poses across sessions, counterbalance order within pairs, and retain scene and session identifiers. Count non-starts, timeouts, interventions and aborts in the primary outcome. Keep genuinely unknown outcomes visible and assess worst-case assignments. Do not silently drop a missing partner.
4. **Estimate the difference.** Within each region compute the paired difference in completion per assigned attempt. For a prespecified set of poses give each pose its intended weight before combining regions. Report the two discordant counts, all joint outcomes and the interaction. Show start rates and completion conditional on starting separately.
5. **Decide conservatively.** Predeclare a useful margin and plausible workload range independently of the observed wins. Use joint uncertainty for both regions and preserve repeated-pose and session dependence. Test the analysis offline before selecting a trial budget.

Let `dC` and `dL` denote the regional differences (SmolVLA minus ACT). At lateral share `w`, the target difference is `D(w) = (1 − w)dC + w dL`. When the two point estimates have opposite signs the descriptive tie is `dC / (dC − dL)`. A constant zero gap ties everywhere. A single zero gives only an endpoint tie. Never force a threshold from same-sign estimates.

A simultaneous region-level interval for each gap can be propagated through this nonnegative weighted sum. For a claim over a continuous range, check the two endpoints of the resulting linear lower and upper bounds. Favor SmolVLA throughout only if both lower bounds exceed the chosen margin. Favor ACT throughout only if both upper bounds fall below its negative. Otherwise report where a decision is supported and where it remains unresolved. A gap near zero does not establish equivalence.

[Design precedents and the missing evidence](review.md#what-is-still-missing) explain the proposed extension. No runtime, data schema or protocol has been changed.

## Reproduce

From this folder with Python 3.9+ run `python3 reproduce.py`. The standard-library script checks the 24-source register and the 27 aggregate rows embedded in the offline report. It reproduces the no-crossing result, 56/106 versus 56/200, 9 ACT leads and one tie, and the 15/22 workload crossing. [Input definitions and limitations](review.md#reading-the-data) explain where counts are reconstructed.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Puoi cambiare il denominatore, modificare la frequenza dei compiti ed esplorare i 24 lavori. Il quaderno funziona offline. I collegamenti agli articoli richiedono una connessione.

[Previous study · Task mix on the SO-101](../01a-so101-task-mix/)
