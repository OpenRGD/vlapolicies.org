# Critical review and statistical specification

[01D · Findings](README.md) · 17 December 2026 · Internal review of a synthetic study

## Scope and verdict

Retain the [01C estimand and matching rules](../01c-experimental-design/protocol.md). Put the proposed sample-size-dependent rule forward for independent examination. Keep the four-pose schedule as the primary comparison. Defer a physical sample size until the laboratory can justify independent units, a workload, a practical margin and a resource limit.

| Issue | Finding | Consequence |
| --- | --- | --- |
| Denominator | An assigned transfer can fail before movement. A missing record may mean an unknown outcome or an unexecuted slot. | Preserve planned pairs, report non-starts and aborts, and keep conditional completion diagnostic. Stop short of confirmation if execution of the plan cannot be established. |
| Experimental unit | A session can contain highly correlated pairs. Separate sessions can share a day effect. | Establish the independent unit from the collection process. Group at that level before analysis. |
| Precision | 01C's fixed positive fractions can leave residual width even with abundant data. | Compare a coefficient that shrinks with the planned number of independent units. |
| Decision | A correct choice at the two endpoint workloads does not imply an adequate regional estimate. | Keep the three-part check from 01C. Never count an unresolved result as proof of equality. |
| Budget | Many allocations trade preparation time for additional attempts. | Compare costs only for designs clearing the same screen. State the costs, candidate set and sensitivity. |
| Selection | Several methods on one physical dataset would invite selective reporting. | Pick one rule and one budget before confirmatory observations. Do not monitor these fixed-sample limits for early success. |

This is a review by the same project. ChatGPT assisted with research, derivation, implementation, tests and writing. No independent sign-off, preregistration, new hardware measurement or general claim about the two policy families is implied.

## Paired observations and sampling

Use [OPENRGD-SO101-EVAL-V1](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json). [VLA-X109](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/docs/editorial/VLA_AUTHORITY_BACKLOG.md) refers to the [SO101-X103 comparison](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json). The original protocol, safety conditions, held-out data, fixed ACT and synchronous SmolVLA configurations, time limit decision and recording requirements remain with OpenRGD. These files create no separate trial schema.

For a matched start, write `D = Y_S − Y_A`, where S is synchronous SmolVLA and A is the ACT baseline. The primary outcome is binary completion per assigned attempt. Let k be pairs per region, n the number of independent sessions. Each session contains 2k pairs and 4k individual attempts. The regional score X is the mean of the k differences. It lies between −1 and 1. The target is the average of the n session expectations for the specified pair of systems. Within a region the two fixed poses receive equal weight.

- **k = 2.** One pair per pose. Shuffle pose order. Counterbalance which policy runs first within each region, with independent randomization across sessions as in 01C.
- **k = 4 or 8.** Repeat the whole four-pose block two or four times. Counterbalance pair order within each region and reverse the policy order for a pose in the next block. Verify each reset. Weight complete blocks equally within the session. Model arbitrary dependence within the session for inference. The cost comparison assumes that additional repetitions do not change mean task performance.
- **k = 1.** Randomize one pose per region independently and uniformly in each session. Randomize policy order for one region and reverse it for the other. The target has equal pose weights in expectation. Realized balance within sessions is lost. This option is separate because fatigue, order or pose-specific effects could make it incomparable. The k = 1, n = 5 numerical check is below the upstream operational minimum.

The simulations operate on the paired score distribution. They do not reconstruct motion, camera logs or individual task success probabilities. The generator assumes no systematic pose effect within region and no policy order effect. These are simplifications for planning, and especially important limitations for k = 1 or long sessions.

## What the new rule fixes

### The fixed-mixture counterexample

The [01C lower test](../01c-experimental-design/bounds.py) uses the average of five products with fixed c in {0.10, 0.25, 0.50, 0.75, 0.95}. For a candidate mean m, each observation contributes `1 + c(X−m)/(1+m)`. Retain the threshold of 80 per one-sided test.

Consider an even sample with exactly half of the session scores +1 and half −1. Put m = −d, with 0 < d < 1. One opposite-sign pair contributes

```text
[1 + c(1+d)/(1−d)] [1−c] = 1 + c[2d−c(1+d)]/(1−d).
```

This exceeds one only if `d > c/(2−c)`. For d at most 1/19 even the smallest c has product at most one. Averaging cannot cross the threshold. By reflection, the limiting full width along this balanced sequence is at least 2/19, about 10.53 percentage points (pp), before grid rounding. This is a limitation of that particular mixture. Its coverage argument is intact.

| Balanced scores, n | 01C half-width (pp) | 01D half-width (pp) |
| ---: | ---: | ---: |
| 100 | 33.3 | 34.8 |
| 1,000 | 11.0 | 12.0 |
| 10,000 | 5.9 | 3.9 |
| 1,000,000 | 5.3 | 0.4 |

This deterministic sequence is a counterexample to universal shrinkage of 01C. At 100 and 1,000 sessions the candidate is wider. The width floor alone does not explain the resource savings in the switch model.

### Candidate fixed-horizon test

For the primary synthetic switch the planning variance of a regional session mean is `v(k) = 0.04 + 0.37/k`. The derivation is below. Before any outcomes set

```text
a(n,k) = floor(10^6 sqrt(8.764 / (n v(k)))) / 10^6
lambda(m) = min(a(n,k), 0.95/(1+m))
K(m) = product_s [1 + lambda(m)(X_s−m)]
```

The factor 8.764 approximates `2 log(80)`. The coefficient balances the terms `log(80)/(n a)` and `a v/2` in a second-order log-product approximation. This is a tuning heuristic. No variance estimate is calculated from confirmatory outcomes. We hold the tuning formula fixed even when the data-generating variance changes.

**Coverage argument.** For m in (−1,1), every factor is at least 0.05. If the average of the independent session expectations is at most m, independence makes the expected product the product of the expected factors. Their arithmetic mean is at most one. Their geometric mean is therefore at most one. Markov's inequality gives `P(K(m) > 80) ≤ 1/80`. This reasoning permits nonidentical session means. The extreme mean −1 forces all scores to be −1. No independence across regions is needed.

Both branches of the factor are continuous and nonincreasing in m, including at the cap. The lower limit is the largest rejected point on a 0.001 grid, defaulting to −1. Reflect X and negate the limit for the upper end. The grid rounds outward. For unknown outcomes use the least favorable assignment separately for each direction as in 01C. The factors are monotone in X. Four one-sided tests give simultaneous coverage of both regional means of at least 95% by a union bound. This guarantee concerns one prespecified rule, k and n with independent units.

The unrounded tuning rate tends to zero while n times the rate grows. At a candidate separated below the empirical mean by a fixed positive gap, the leading term in log K grows on the order of the square root of n, while the quadratic penalty stays bounded. The implemented test has finite numerical resolution. [method.py](method.py) computes the coefficient by integer square root, uses fast log evaluation and switches to integer products near the decision boundary. Tests cross-check inversion against direct integer arithmetic. No asymptotic approximation determines rejection.

### Workload decisions

Use [01C's original decision code](../01c-experimental-design/bounds.py). At lateral proportion w, combine the central and lateral lower limits with weights `1−w, w`, and do the same for the upper limits. Support S if the lower line exceeds 0.05 and A if the upper line is below −0.05. Equality stays unresolved. Opposite choices at w = 0.20 and 0.80 establish a switch in the supported direction. Correctness at interior shares is checked using the endpoints and the points where the true line intersects either margin. The comparisons are linear between these points.

## Simulation specification

Assume a symmetric shift H of −0.20 or +0.20 shared by the two regions in a session. The central and lateral mean differences are `d_C, d_L`. Conditional on H, draw the pair scores independently with probabilities

```text
P(D=+1 | H) = (q + d_r + H)/2
P(D=−1 | H) = (q − d_r − H)/2
P(D=0  | H) = 1−q
```

Here q is the probability of a discordant pair. Joint failures and joint successes are pooled for this contrast. Conditional probabilities require `|d_r + H| ≤ q ≤ 1`. For independent session shifts with variance `a²`, the total variance of the regional score is `a² + (q−d_r²−a²)/k`. Thus the primary switch with q = .50, gaps ±.30 and a = .20 gives the planning variance used above. For k = 2 it equals .225. When q rises to .80 it becomes .375. No real paired counts are available to identify q.

[study.py](study.py) convolves the pair law into integer session masses. It samples them by rejection using Python's seeded random bits. Each distinct k has its own stream within each stage. Within a stage and scenario, the two methods at k = 2 share draws. Each trajectory supplies successively larger budgets. All counts in one cell are based on independent trajectories under the simulation model. Cells are correlated, so counts across budgets and methods are never added as independent evidence.

### Selection and Monte Carlo uncertainty

Let R be the number of trajectories per cell and M the number of proportions in the stated family. We use a two-sided Hoeffding allowance `sqrt(log(2M/0.05)/(2R))` on the simulated combined pass fraction, simultaneously within that family. The union bound does not require independent cells. A choice clears the screen if its observed fraction minus this allowance is at least 0.80. This is a planning check on simulation error. It has no bearing on the physical confidence level. Families are separate, with no global guarantee across stages.

| Stage | Design | Allowance and use |
| --- | --- | --- |
| [Screen](screen.csv) | Five designs × 61 budgets, n = 5 and 10 to 600 by tens. R = 2,000. | 4.85 pp over 305 cells. Select the lowest passing grid point per design. |
| [Fresh check](check.csv) | Selected point and previous point per design. R = 12,000. Both k = 2 methods run on both sets of budgets. | 1.58 pp over the ten primary cells. Four additional rows are paired diagnostics. Keep the original selections for costing. |
| [Stress tests](stress.csv) | Ten alternative mechanisms at the five selected budgets, R = 3,000. Two day analyses, R = 12,000. | Descriptive checks. No budget changes. |
| [Follow-up](sensitivity.csv) | Four cases × two rules × 49 budgets at k = 2. R = 6,000. Use 200–600 by tens, then 650–1,000 by fifties. | 2.84 pp over 392 cells. Added after observing the stress tests. New streams and a separate exploratory question. |

The full exercise uses 212,000 generated trajectories and 3,304,000 method-by-budget evaluations. [paired.csv](paired.csv) is a cross-tabulation of the fresh check. At 250 sessions 568 trajectories passed both rules, 9,634 passed only the candidate, zero passed only 01C and 1,798 passed neither. At the neighboring budget of 240 sessions, 9,890 candidate trajectories supported both endpoint choices. Of the 12,000 trajectories, 9,614 met the combined check there. The latter fraction, 80.12%, falls below the planning target after allowing for Monte Carlo uncertainty.

The Monte Carlo standard error of a single proportion p is estimated by `sqrt(p(1−p)/R)`. The maximum is 1.12 pp at R = 2,000 and 0.46 pp at R = 12,000. A zero count leaves open a small nonzero probability. The simultaneous allowances above are larger. Grid selection establishes neither monotonicity nor optimality outside the tested set.

### Stress tests and failure modes

- **Tie, boundary and small advantage.** Use gaps of 0, +5 and +10 pp in both regions. A five-point advantage equals the margin and cannot justify a preference under the strict rule. With +10 pp the candidate at 250 sessions passed just 36/3,000 combined checks.
- **Constant advantage and drift.** Use +25 pp in both regions, then −25 pp with fixed shifts of −20 pp in the first half and +20 pp in the second. The latter has independent, nonidentical sessions. The simulator alternates the two shifts because only their balanced histogram enters the calculation.
- **Selective loss.** Start from the constant +25 pp case. Hide the S outcome in 40% of S-only successes. Retain the known A failure. The expected bounds on the observed paired gap become +10 to +25 pp before sampling uncertainty. None of the five selected designs passed the combined check in any replicate here.
- **Sensitivity.** The weak switch uses ±20 pp, high discordance uses q = .80, and the no-shock case sets H to zero. The follow-up adds q = .65. At ±20 pp the true gap at the two workload endpoints is only ±12 pp, seven points beyond the margin.
- **Extreme.** All scores in a session share a fair sign. [audit.py](audit.py) sums the exact binomial masses whose bands contain zero. At n = 10 the joint coverage is 511/512 under both rules. This is a code check for a particular law.
- **Shared days.** In a separate tie case, let H = ±.40 once per day for five sessions, keeping q = .50 and drawing fresh outcomes conditionally. Compare the same 250 sessions as 250 purported units and as 50 independent days. Grouped scores average ten pairs per region per day, so the rate uses n = 50 and k = 10. Coverage rises from 10,714 to 11,947 out of 12,000. False choices anywhere fall from 117 to zero. This deliberate dependence violation makes the first analysis ineligible.

## Resource model and practical limits

With setup time s and average per-attempt time t including the reset, total time is `n(s+4kt)`. The calculator compares the frozen screen selections, with an optional randomized subset. With 12 minutes of preparation and three minutes per attempt the four-pose plans take 192 hours for 01C and 150 hours for 01D at k = 2. The k = 4 and k = 8 candidates take 160 and 198 hours. These inputs illustrate the arithmetic. No duration was measured.

The cost model neglects unequal policy latencies, setup failures, reset rejection, training, review time, wear, supervision, independent-day scarcity and persistent drift. Limited availability can rule out every design. Increasing k does not manufacture independent sessions. The cost boundaries apply to the first screen selections at q = .50 only.

**Pilot question.** Can we establish the independent unit and measure the paired failure process? Retain the upstream minimum as a rehearsal. Record the four joint cells, reset evidence, plan deviations, order, shared conditions, movement unknowns, intervention, time and missingness by pose and session. With five independent session-level discordance fractions in [0,1], a distribution-free 95% Hoeffding radius for a single mean is about 0.607. A hypothetical estimate of 0.50 would leave the full unit interval after clipping. Treat pilot fractions as uncertain inputs. Do not infer q from marginal success rates.

Before a confirmatory study, an independent reviewer should examine the dependence model, possible carryover, monotone inversion, treatment of lost records, choice of precision requirements and a wider range of plausible costs and effects. If the feasible cap cannot resolve the question, report a descriptive pilot. Do not proceed to hardware on the strength of the simulation.

## Reproduction and data dictionary

The scripts reuse [01C](https://github.com/OpenRGD/vlapolicies.org/tree/1792aeb8c4b40cf2ef41736c0321bf3fd85d0eea/researches/01c-experimental-design) directly. [The tests](test_efficiency.py) verify the original files, probability laws, moments, missingness, integer inversions, decision equivalence, paired tallies, seed separation, exact controls and cost thresholds. [reproduce.py](reproduce.py) also compares the embedded notebook data and regenerated CSV files. The process is offline and reads no credentials.

| CSV fields | Meaning |
| --- | --- |
| `case, rule, k` | Synthetic scenario, original 01C or scaled 01D rule, paired starts per region per session |
| `sessions, independent_units, attempts` | Session count, true number of independent units under the generating mechanism, total individual attempts. For both day rows the last two are 50 and 2,000. |
| `seed, reps` | Random stream and number of trajectories. Seed families and grids are in [plan.json](plan.json). |
| `covered, precise` | Counts covering both regional truths and counts with both full widths ≤20 pp, respectively |
| `endpoints, wrong_anywhere` | Counts with both correct nonzero endpoint choices, and counts making an incorrect choice somewhere in the continuous range |
| `combined, unresolved` | Counts satisfying the three-part check and counts with no supported share, respectively. The endpoints and combined fields are blank when the true endpoint choices are unresolved. |
| `both_pass, only_01c, only_scaled, neither` | Paired outcomes of the combined check on common trajectories |

## Methodological sources

- [Waudby-Smith and Ramdas, §4 and Appendix B.6](https://arxiv.org/abs/2010.09686v7) for bounded-mean product tests and mixtures. Our fixed-sample tuning, nonidentical-mean argument and specific counterexample are given above.
- [Hoeffding, Theorem 1, equation 2.3](https://doi.org/10.1080/01621459.1963.10500830) for the bounded independent deviation inequality used in simulation allowances and the pilot illustration.
- [Rutterford, Copas and Eldridge, sections on design effects and costs](https://doi.org/10.1093/ije/dyv113) for the distinction between group overhead and observation costs. The paired robot design uses its own score law.
- [Morris, White and Crowther, §§3–6](https://doi.org/10.1002/sim.8086) for simulation design, reporting and Monte Carlo error. See the [01B evidence map](../01b-state-of-the-art/review.md) for robotics-specific precedents.
