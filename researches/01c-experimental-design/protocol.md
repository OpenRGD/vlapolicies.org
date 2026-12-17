# Protocol for a paired, fixed-budget comparison

[01C · Results](README.md) · [Design inputs](design.json) · Review draft · 17 December 2026

**Scope.** This is an analysis plan and a synthetic validation of that plan. It has not been preregistered or independently approved. All numerical choices below apply to the offline exercise. A physical comparison requires its own frozen inputs.

## Question and estimand

For which frequencies of lateral starts can a fixed SO-101 setup support choosing one policy by a practically useful margin? Compare `smolvla-sync` (S) with `act-autonomous` (A) on `so101-object-transfer-v1`. Reuse [OPENRGD-SO101-EVAL-V1](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json) and [SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json). The [VLA plan](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/docs/editorial/VLA_AUTHORITY_BACKLOG.md) calls this VLA-X109. Keep timing-mode comparison X104 separate.

The target is the average difference in completion per assigned attempt for the two specified systems over a fixed schedule of independent sessions. Within each region, weight its two prespecified positions equally. The target averages over the randomized order, reset variation and outcomes of these sessions. It does not extend to an unseen pose, a new policy seed, other robots or future environmental drift.

| Quantity | Definition |
| --- | --- |
| Pair outcome | `D = Y_S − Y_A`, with 1 for a successful transfer and 0 for an observed failure |
| Session score | `X_sr = (D_sr1 + D_sr2)/2` for session s and region r |
| Regional target | `d_r = sum_s E[X_sr]/n`, estimated by the mean of the n session scores |
| Workload contrast | `D(w) = (1−w)d_C + w d_L` for a lateral share w between 0 and 1 |
| Interaction | `d_L − d_C`, the change in advantage between regions |

The primary result is a simultaneous band for the workload contrast and a map of the choices it supports. The interaction and crossover are derived summaries. Start rates, completion given verified movement, failure codes and latency are diagnostic. Do not select the primary denominator after seeing the results.

## Assignment and observation

1. **Freeze the systems.** Record the exact hardware, calibration, software, checkpoints, data split, training budgets, instruction, camera views, action units, control rates, chunk settings and time limit. Use a held-out evaluation plan with no training leakage. Document any residual differences between systems.
2. **Freeze the poses.** Specify two central and two lateral coordinates, their tolerances, a reference image per pose and one target. Match left/right balance, depth and visibility where feasible. Document pixel visibility and distance from training poses. If these vary together, describe the four layouts directly. A regional difference alone cannot identify its cause.
3. **Block and randomize.** Each session has four pairs, eight assignments. Shuffle pair order. Within each region flip a fair coin for which policy goes first at its first named pose. Reverse that order at the other pose. Attempt the paired runs consecutively with a verified reset before each. Save the schedule before outcomes, including the seed and draw algorithm. Blind success adjudication to policy where possible. Record disagreements and reasons for any order deviation.
4. **Preserve the independent unit.** Allow arbitrary dependence within a session, including common lighting or fatigue. The assumption of independent sessions must be justified by the actual acquisition process. A change of run ID is insufficient. Shared day effects or continuing adaptation may invalidate the analysis. If days are the independent units, redesign and simulate at that level before collection. Do not recode dependent sessions as independent after seeing the gaps.
5. **Observe the full attempt.** Use the upstream success rule of complete release inside the target before the deadline, with no intervention or safety abort. Record a known non-start, timeout, failed transfer or intervention as failure. Retain all aborts and original codes. A lost recording with no adjudicable outcome stays unknown. Keep movement as a separate observation with a predeclared sensor criterion, observation window and unknown state. A dispatched command cannot establish motion.

A safety stop always takes precedence. An interrupted, incomplete schedule receives a descriptive accounting of assigned, executed, missing and unexecuted slots. No confirmatory statement follows early termination. Fix the sample size before the first confirmatory trial. No optional stopping, replacing failures, extending until success or pooling a design-changing pilot with confirmation.

## Reusing trial records

[design.json](design.json) pins the upstream revision and Git blob IDs. [paired.py](paired.py) rebuilds a small assignment map from the illustration seed. It joins the synthetic projection by `run_id`, `condition_id`, `trial_id`. One run denotes one session **only in this example**. First check existing logs, records of resets and video references for recoverable fields before adding any mapping to a real study.

| Data | Handling in the example |
| --- | --- |
| Protocol version, task, condition, checkpoint, seed, trial key and `object_start_region` | Matched against the assignment. Duplicate, foreign, switched, or mislabelled rows fail validation. |
| Pair, pose and order | Reconstructed offline. The planned map fixes the denominator and identifies an absent partner. |
| Reset evidence | A failed or unknown reset flags the pair, retains raw accounting, treats both matched scores as unknown and blocks the decision. |
| Success, abort and failure code | Synthetic projection uses 1, 0 or ? for the outcome. It keeps existing failure codes. Non-starts in the example have `OTHER` and a separate movement label. |
| Movement | Yes, no or unknown. Unknown movement never deletes a verified completion outcome. Count unknowns among starts separately when the outcome is unavailable. |

The file [synthetic.csv](synthetic.csv) contains mock identifiers and a subset of upstream columns plus assignment labels. It cannot satisfy the real publication gate. No migration or new logging service is implied.

**Missing outcomes.** For an assigned, executed attempt with unrecoverable outcome, use both 0 and 1. For a lower pair difference assign unknown S to 0 and unknown A to 1. Reverse for the upper difference. Average the two versions separately. Invert the lower test on the lower scores and the upper test on the higher scores. The result encloses the band that complete outcomes would have produced because the test is monotone in each observation. This works even for selective loss. A missing row in the offline test emulates loss of a record. In real work first establish whether the attempt took place.

## Statistical rule

[The bounds code](bounds.py) uses a fixed mixture of one-sided tests for bounded observations, following the capital-process construction in [Waudby-Smith and Ramdas, §4 and Appendix B.6](https://arxiv.org/pdf/2010.09686v7#page=42). We give the fixed-sample argument here because means may differ between sessions. No sequential guarantee is used.

For one region write its score as `X_s ∈ [−1,1]`. For a candidate mean `m > −1` and each fixed `c ∈ {0.10, 0.25, 0.50, 0.75, 0.95}`, calculate

```text
K_c(m) = product_s [1 − c + c (1 + X_s)/(1 + m)]
K(m)   = sum_c K_c(m) / 5
```

All factors are nonnegative. At any candidate m at least as large as the average of the session means, independence gives the expectation of the product as the product of the expected factors. Their arithmetic mean is at most one. By the arithmetic–geometric mean inequality their product is also at most one. The mixture therefore has expectation at most one. Markov's inequality bounds the probability that it exceeds 80 by 1/80. For the boundary mean −1 all scores equal −1 almost surely.

Each product decreases with m, allowing bisection. The lower limit is the largest rejected grid value, or −1 if none. Reflect scores and negate the resulting lower limit for the upper bound. The grid step is 0.001 in probability, or 0.1 pp. This rounds outwards. The example uses integer comparisons. Simulation uses cached log factors with exact comparisons near the cutoff. The tests compare the two implementations.

Four one-sided limits at 1/80 each give at least **95% simultaneous coverage** by the union bound. Cross-region independence is unnecessary. The same rectangle covers all workload mixtures and the interaction simultaneously. With regional limits `[l_C,u_C]` and `[l_L,u_L]` use

```text
L(w) = (1−w) l_C + w l_L
U(w) = (1−w) u_C + w u_L
interaction limits = [l_L − u_C, u_L − l_C]
```

At a workload share w, support S if `L(w) > δ` and A if `U(w) < −δ`. Equality stays unresolved. Intersect each linear inequality with the workload range to obtain supported subranges. The same choice at both endpoints supports it throughout. Opposite choices establish a switch somewhere inside. If both endpoints are unresolved, no interior share can support a choice. A single supported endpoint gives partial support. Inconclusive evidence cannot establish equivalence.

The descriptive tie `d_C/(d_C−d_L)` is reported only for complete data with opposite estimated signs. Two zero gaps tie everywhere. A single zero gives an endpoint tie. The set of shares satisfying `L(w) ≤ 0 ≤ U(w)` contains every possible true zero on the simultaneous coverage event. A wide set may include shares even if no true crossing exists.

**Minimum-budget check.** With five sessions and any nonnegative m the largest possible product is bounded by `2^5 = 32`. The rejection threshold is 80. For all five scores equal to +1 the lower limit is −35.5 pp. Even eight perfect sessions give −2.6 pp. Nine give +5.2 pp. This last number is an extreme mathematical possibility, with no assurance of useful power.

## Simulation design

[validation.py](validation.py) implements the following synthetic data-generating mechanisms. The reporting follows [Morris, White and Crowther, §§3–6](https://doi.org/10.1002/sim.8086). The inputs are stress cases chosen for this exercise. They were not fitted to 01B, whose studies mix checkpoints and tasks.

For each ordinary session draw a common shock H equal to −0.20 or +0.20 with equal probability. For each of the four poses draw a paired difference independently conditional on H. In region r let `g = d_r + H`. The probabilities of +1, −1 and 0 are `(0.50+g)/2`, `(0.50−g)/2` and `0.50`. The zero cell pools joint successes and joint failures. The simulation targets differences only. [The example records](synthetic.csv) separately exercise raw success and failure accounting.

| Scenario | True gaps (C, L) in pp | Variation |
| --- | --- | --- |
| `tie` | 0, 0 | No difference |
| `boundary` | +5, +5 | Exactly at the illustrative margin |
| `small` | +10, +10 | Small advantage above the margin |
| `advantage` | +25, +25 | Constant material advantage |
| `switch` | +30, −30 | Opposite regional advantages |
| `drift` | −25, −25 | Independent sessions with a fixed shift of −20 pp in the first half, +20 pp in the second and zero at an odd midpoint |
| `missing` | +25, +25 | Hide the S outcome in 40% of S-only successes. Expected worst-case point bounds are +10 to +25 pp. |
| `extreme` | 0, 0 | All four pairs in one session share a single fair sign, independent between sessions. |
| `copies` | 0, 0 | Deliberate violation. Give each independent `tie` session five labels and then repeat after deduplication. |

We draw session score vectors from their enumerated joint distribution. Each scenario has a separate fixed seed. There are 5,000 trajectories per scenario, 45,000 altogether. Each contributes ten fixed-budget summaries. Within a trajectory the budgets share draws. Drift uses matched numbers of early and late draws and a midpoint at five sessions. Ordering does not change the histogram. This yields 450,000 evaluations across 90 cells. These counts describe the simulation workload.

### Reading operating.csv

All result columns after `replicates` are integer event counts. Divide by the row's replicate count. Empty means inapplicable. For `copies` the budget columns include copies and the independent count is one fifth of the labels.

- `simultaneous_coverage` counts coverage of both regional truths. `both_widths_le_20pp` requires two full widths at most 20 pp.
- The six columns from `smolvla_throughout` through `partial_support` partition endpoint decisions in order of increasing lateral share. A wrong certificate inside the range remains possible even with both endpoint decisions correct.
- `wrong_anywhere` counts at least one supported direction whose true difference fails the strict margin anywhere in the range. Check both endpoints and the interior intersections of the true line with ±δ. These suffice by linearity.
- `coverage_after_deduplication` counts coverage on unique sessions in the negative control. `correct_endpoints_and_precision` requires both correct endpoint choices, no wrong certificate anywhere and both widths at most 20 pp. It is defined only when the true gaps at both endpoints exceed the margin in absolute value.
- Per-cell Monte Carlo standard error for a proportion p is estimated by `sqrt(p(1−p)/5000)`. Its maximum is 0.00708 or less. A zero count cannot prove zero risk. A comparison of neighboring budgets must account for shared draws.

The 80% planning screen on the results page is exploratory. The design has no confirmatory sample-size commitment. A high success rate on a hypothetical large effect cannot justify assuming such an effect in the lab.

### Exact checks

[enumeration.py](enumeration.py) evaluates the extreme model by a binomial sum. At ten sessions the exact coverage is 511/512. For the duplication control, condition on the number of positive shocks among eight independent sessions. A positive shock gives single-pose probabilities (3,10,7)/20 for −1, 0, +1. Convolving two poses gives (9,60,142,140,49)/400. Reverse these under the other shock. Enumerate regional histograms and combine their conditional masses before averaging over the binomial shock count. This check bypasses the random generator and uses integer arithmetic for inversion. It shares the statistical rule with the simulation.

## Before a physical comparison

- **Research owner.** Justify the practical margin from the cost of errors, the expected mix of jobs and a precision target. Set a feasible cap on independent sessions and on total attempts.
- **Lab owner.** Verify the unit of independence, reset tolerances, geometry, target, time limit, visibility, alignment, motion evidence and the existing supervised preflight and stop rules. Freeze all versions and archives. Keep the synthetic schedule separate.
- **Independent reviewer.** Audit units, pairing, missingness and the decision rule. Reproduce the counts, examine alternate dependence and effect sizes, then freeze the analysis revision before any confirmatory data. If resources are insufficient, keep the claim descriptive.
- **At reporting.** Include all planned and observed denominators, raw joint tables by pose and session, unknowns, aborts, failure reasons, verified examples, hashes and recovery behavior. Include appropriately bounded uncertainty for success rates under the actual dependence structure. Report timing distributions only where measured. The paired bounds here concern differences. Marginal success intervals and timing are outside this synthetic analysis.

The open decisions are listed in [design.json](design.json). This package provides no command path to a robot. It changes no shared service. ChatGPT assisted with design, code, calculation and drafting. External scientific review and physical validation remain open.
