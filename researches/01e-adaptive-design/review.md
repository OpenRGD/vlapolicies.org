# Which claims survive an early stop?

[01E findings](README.md) · [Reviewer brief](reviewer.md) · Methodological review opened 17 December 2026

## Review scope and disposition

The review target is [01D at 406454f](https://github.com/OpenRGD/vlapolicies.org/tree/406454fc4baf3bbfd8188f16a32eca202a139792/researches/01d-experimental-efficiency). We reran the original 01C and 01D programs, wrote a separate implementation for two pairs per region, compared it to the original integer calculations and repeated the entire 392-cell follow-up with fresh random draws. We then used the same statistical target to compare stopping rules.

This is an internal review with a separate numerical implementation. The project already knew the original results. ChatGPT assisted with research, derivation, implementation, testing and writing. No external reviewer has signed off. Neither a preregistration nor a physical experiment has taken place. The code creates no measurements for OpenRGD.

| Claim under review | Finding | Action |
| --- | --- | --- |
| The fixed 01D test can accommodate independent sessions with different means. | The product argument below holds for a fixed schedule. Within-session dependence is allowed. | Retain as the reference. |
| The observed reduction in required sessions is robust. | The ordering survives in the four replicated scenarios. The first passing count changes in two. | Publish both grids. Treat the budget as sensitive to the assumed discordance, effect and simulation noise. |
| The experiment can be checked progressively. | Early decisions are defensible under two different sets of assumptions. An unchanged final decision needs fewer assumptions than a direct early comparison of means. | Review the completion-based rule first. Do not mix the two stopping policies. |
| A session is an independent unit. | No physical evidence establishes independence at that level. Shared day effects break the analysis in the negative control. | Determine the independent unit from the collection process. A change to days needs its own design and power analysis. |
| The claimed saving measures robot time. | The synthetic schedules count assigned slots. No timing data establish a conversion into cost. | Collect setup, reset, latency, failures, operator load and review time separately. |
| Early stopping can compensate for missing observations or an inadequate cap. | Selective loss and a weak effect still defeat the decision in most or all simulations. | Preserve the denominators and missingness bounds. If the design cannot resolve the question, report feasibility only. |

## Fixed target and evidence boundary

The [OpenRGD backlog, VLA-X109](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/docs/editorial/VLA_AUTHORITY_BACKLOG.md) points to [SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json). Keep the [upstream evaluation protocol](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json) and [01C matching and assignment rules](../01c-experimental-design/protocol.md). The subject is one specified ACT baseline and one specified synchronous SmolVLA configuration on the same SO-101. The study cannot rank model families.

For each matched start let D be the binary completion outcome of SmolVLA minus that of ACT. A non-start or recorded abort counts as a failure for the assigned policy. A lost outcome at an established assignment stays unknown. If execution of the intended schedule cannot be established, the analysis cannot support a confirmatory claim. In each region, central or lateral, average D over the two fixed poses to get a session score X in {−1, −0.5, 0, 0.5, 1}. Each session has four pairs and eight assigned attempts. Preserve resets, the randomized pose order and the counterbalanced policy order from 01C.

Before seeing any outcomes, fix the proposed schedule of N complete sessions. The regional target is the **average of the N session expectations**, including any sessions that would remain under continued observation. At lateral share w the target is

```text
g(w) = (1−w) g_C + w g_L,  0.20 ≤ w ≤ 0.80.
```

These synthetic limits and the following tolerances are inherited planning choices. For each region require a full interval width at most 0.20. Blend the two lower limits and the two upper limits using the same weights. Support SmolVLA only if the lower line is above +0.05 and ACT only if the upper line is below −0.05. Equality remains open. To issue a decision both endpoint workloads must have a supported policy. They can support the same policy. An unresolved interval of workloads in the interior is allowed.

For scoring, a false claim occurs wherever the signed lower line exceeds 0.05 while the signed truth is at most 0.05. For the negative sign the signed lower line is the negative of the upper line. On the portion of the workload interval where the truth satisfies the latter inequality, the maximum of the linear bound occurs at an endpoint or a crossing with the margin. [experiment.py](experiment.py) checks these vertices using integer ratios. It uses the true gaps only to generate or score data. A real decision never inspects the truth.

## Why the fixed test works

Write m for a candidate regional gap in (−1,1). The coefficient is the [01D rule](../01d-experimental-efficiency/review.md) specialized to two pairs per region. Its planning variance is 0.225. It remains unchanged in every scenario. The cap N is fixed even at interim looks.

```text
a_N = floor(10^6 sqrt(8.764 / (0.225 N))) / 10^6
λ_N(m) = min(a_N, 0.95 / (1+m))
K_t(m) = product from i=1 to t of [1 + λ_N(m)(X_i − m)]
```

The two coefficients are 0.394720 at N = 250 and 0.304533 at N = 420. Every factor is at least 0.05, increases with X and is nonincreasing in m. For the capped branch, write the factor as `0.05 + 0.95(1+X)/(1+m)`. The branches agree at their join. The lower limit is the last candidate with K strictly greater than 80 on a grid spaced 0.001 apart. It defaults to −1. Reflect X and negate the lower limit for the upper end. The grid rounds outward. Extreme true means force the corresponding extreme scores almost surely.

At t = N, if the average of the independent expectations is at most m, then the expectation of the product is the product of the expected factors. Their arithmetic mean is at most one. By the arithmetic–geometric mean inequality their product is at most one. Markov's inequality bounds the chance of crossing 80 at the true mean by 1/80. Four tails, covering two directions and two regions, give a simultaneous error bound of 4/80 = 0.05. No cross-region independence is required. Assign unknown outcomes their least favorable values for each limit separately. Monotonicity then ensures the resulting box contains the complete-data box.

The statistical guarantee is unconditional for one prespecified procedure under its assumptions. It does not imply 95% coverage conditional on a decision, an 80% chance of deciding, or evidence of equality after an inconclusive result. Computing the fixed rule again with a new coefficient at each look and reporting the first success falls outside this proof.

## Two adaptive designs

Only the stopping time changes. There is no adaptive reallocation of poses, change of model, replacement of failures, change in margin or increase of the cap. The [plan](plan.json) schedules complete-session checks at the floor of 40%, 50%, 60%, 70%, 80%, 90%, 95%, 98% and 100% of N.

| Cap | Eligible complete-session counts |
| ---: | --- |
| 250 | 100, 125, 150, 175, 200, 225, 237, 245, 250 |
| 420 | 168, 210, 252, 294, 336, 378, 399, 411, 420 |

### Preserve the final decision

At a look with t sessions, compute the full-cap lower and upper limits for each region with N−t additional scores all set to −1. Call these limits L− and U−. Repeat with all scores +1 to obtain L+ and U+. For any possible continuation, including an outcome recorded only as a range, its final limits satisfy

```text
L− ≤ L ≤ L+    and    U− ≤ U ≤ U+.
```

This follows from monotonicity in every session score, including reflection for the upper end. Keep the existing missing-outcome bounds fixed. Latent continuations must be well defined under the original schedule. A slot never run because of a planned stop is distinct from an observed failure.

1. Test the most favorable separate limits (L+, U−). If any minimum width exceeds 0.20, or either endpoint cannot support either policy even at these extremes, no continuation can pass. Stop with no decision. The inner limits may cross and may be jointly unattainable. **Never report them as an interval.**
2. Otherwise test the outer limits (L−, U+). If the two widths and endpoint choices pass, report only this outer box and stop. Every possible full box lies inside it. Narrowing cannot erase an endpoint preference or reverse its sign.
3. Otherwise continue. At N use the fixed rule without alteration.

The reasoning is deterministic. A sufficient certificate can miss an opportunity to stop but cannot alter the final release status or endpoint signs. The numerical limits and the set of supported interior shares can change. If an early outer box is wrong anywhere, the latent final box is also wrong there. Under the fixed design assumptions this bounds the unconditional probability of any incorrect issued preference by 0.05, without repeated testing of prefix means. Dependence can invalidate the statistical guarantee even when the pathwise identity still holds.

### Stop on a confidence sequence

This rule requires, for each region, `E[X_i | full joint history up to i−1] = m` for the same regional m at every session. Include all information available for deciding when to stop. Independent identically distributed session vectors suffice. Independence with time-varying means alone is insufficient.

At the true m the next factor has conditional expectation one. The nonnegative product with initial value one is a martingale. Ville's inequality bounds the probability it ever crosses 80 by 1/80. Reflection and the union bound cover both regions at all scheduled looks. The coefficient uses N throughout. Stop at the first qualifying prefix, otherwise report the result at N. This rule never stops early for futility. It can issue different decisions from the fixed rule.

A concrete violation uses a deterministic sequence of 125 scores of +1 followed by 125 of −1, in both regions. These scores are independent in the degenerate sense, with nonidentical means. The average expected gap is zero. At t = 100 the prefix intervals are [0.886, 1.000] and the stable rule favors SmolVLA. The completion rule closes without a preference at 225. At 250 the fixed intervals are [−0.232, 0.232]. A second illustration with random outcomes appears below. An absence of detected drift in a short pilot cannot justify the conditional-mean assumption.

## Numerical audit of 01D

[replication.py](replication.py) compares the original [sensitivity table](../01d-experimental-efficiency/sensitivity.csv) with new calculations. Its five-component implementation uses the same fixed fractions as 01C, (0.10, 0.25, 0.50, 0.75, 0.95), and tests whether the sum of the five products exceeds 400. [stopping.py](stopping.py) computes the 01D coefficient using a high-precision decimal square root and finds the last rejected candidate by binary lifting. Both algorithms use integer products for close calls. The fast log paths switch to integers within 10⁻⁸ on the log scale for 01D or 10⁻⁶ on the component sum for 01C. These tolerances are numerical safeguards. The integer comparison defines the test.

The simulation engines do not import 01C or 01D code. [Tests](test_adaptive.py) import those versions as oracles, verify Git blob identities and compare exact intervals. We sample each paired difference directly. 01D sampled convolved session distributions. Within a simulated trajectory, methods share outcomes and each larger budget extends the same path.

The four cases each use 6,000 independent simulated trajectories with seeds 620000 to 620003 in table order. Each path supplies 49 budgets from 200 to 600 by tens and 650 to 1,000 by fifties for both methods. This gives 24,000 trajectories and 392 correlated cells. At each budget the test uses that fixed budget as N. These evaluations estimate separate planning probabilities. They do not form a sequential test.

The [replicated grid](replication.csv) uses the combined 01D outcome. For these four mechanisms, both true endpoint choices are nonzero. A decision meeting both width checks and making no wrong directional claim anywhere is equivalent to passing the original combined check. With M = 392 and R = 6,000, the original screen requires a simulated fraction of at least `0.80 + sqrt(log(2M/0.05)/(2R))`, or 4,971 successes. A Monte Carlo allowance concerns the simulation, separately from the four-tail statistical guarantee.

| Disputed point, scaled rule | 01D count | Fresh count | Implication |
| --- | ---: | ---: | --- |
| 80% discordance, 420 sessions | 4,995 | 4,905 | First passing point moves to 430, with 5,025. |
| Weak switch, 900 sessions | 4,957 | 4,973 | First passing point moves down from 950. Two counts separate the fresh result from the minimum passing count. |

For a diagnostic comparison under equal per-cell probabilities and independent old and new streams, apply Hoeffding to the difference of two averages. The sum of squared ranges for the 2R contributions is 2/R. A two-sided union bound gives a simultaneous radius of `sqrt(log(2M/0.05)/R)`, or 4.013 percentage points. The largest observed absolute change was 2.05 points, at 700 sessions for the weak switch with the scaled rule. This is compatible with Monte Carlo variation. It does not demonstrate equivalence, validate the generating assumptions or identify a unique minimum.

## Synthetic stopping experiment

In [plan.json](plan.json) each case lists central gap, lateral gap, discordance q and shock amplitude in thousandths. At each independent session draw one equally likely positive or negative shock H shared across regions. Given H, draw the four individual differences independently. For a regional gap g use

```text
P(D = +1) = (q + g + H)/2
P(D = −1) = (q − g − H)/2
P(D =  0) = 1 − q.
```

This law specifies the paired contrast. It leaves the split between joint success and joint failure unidentified. It does not simulate images, trajectories of the arm, systematic differences within a region, policy order effects or time per attempt.

| Case | Expected gaps in percentage points | Discordance | Special mechanism |
| --- | --- | ---: | --- |
| switch / medium_discordance / high_discordance | +30, −30 | 50% / 65% / 80% | Standard shock ±20 points |
| weak_switch | +20, −20 | 50% | Standard shock |
| advantage | +25, +25 | 50% | Standard shock |
| tie / boundary | 0, 0 / +5, +5 | 50% | Standard shock |
| missing | +25, +25 | 50% | With the standard shock, hide the SmolVLA outcome in 40% of its sole successes. ACT's failure is known, so the possible difference is [0, 1]. |
| reversal | 0, 0 over N | 50% | Use a deterministic +50-point shift in the first half and −50 in the second. New independent pairs each session. The stable rule is outside its assumptions. |
| same_day | 0, 0 | 50% | Share a random ±40-point shift across five consecutive sessions. All three session-level analyses are outside their assumptions. |

Seeds 510000–510009 cover N = 250 and 510100–510109 cover N = 420 in plan order. We chose the two caps from the earlier study and kept them after seeing the replication. There are 5,000 trajectories per case and cap, 100,000 in total. The three rules see the same prefixes. Only the simulator continues a stopped path to compare it with the fixed horizon. The decision function receives histograms, the cap and the rule. It has no access to the case, true gaps, future observations or earlier study counts.

### Operating characteristics

Each cell below gives mean sessions followed by the count of correct releases out of 5,000 for N = 420. The [outcome file](outcomes.csv) includes both caps, Monte Carlo standard errors, paired differences and terminal reasons. [Stopping counts](stops.csv) give the full empirical distribution.

| Case | Fixed | Preserve final decision | Stable mean |
| --- | ---: | ---: | ---: |
| Switch | 420 / 4,985 | 412.23 / 4,985 | 261.62 / 4,989 |
| Medium discordance | 420 / 4,785 | 419.94 / 4,785 | 314.29 / 4,841 |
| High discordance | 420 / 4,100 | 419.52 / 4,100 | 382.18 / 4,274 |
| Weak switch | 420 / 457 | 414.35 / 457 | 414.72 / 599 |
| Constant advantage | 420 / 5,000 | 411.42 / 5,000 | 253.69 / 5,000 |
| Tie | 420 / 0 | 378.55 / 0 | 420 / 0 |
| Boundary | 420 / 0 | 390.11 / 0 | 420 / 0 |
| Selective loss | 420 / 0 | 406.51 / 0 | 420 / 0 |
| Reversal | 420 / 0 | 384.62 / 0 | 210 / 0, invalid |
| Shared day | 420 / 0, invalid | 383.64 / 0, invalid | 419.27 / 0, invalid |

No issued preference was wrong in the in-scope cells. This is a finite simulation observation. For example, with 420 sessions in the switch case the full intervals missed at least one true gap on 13 fixed releases, seven completion releases and ten stable releases. Missing a gap need not cause a wrong preference. In the reversal case all 5,000 stable releases at 210 sessions were wrong for the full target. In the shared-day case the three rules issued 9, 9 and 35 wrong preferences respectively. A low observed error count under violated assumptions does not justify using the procedure.

A single proportion has estimated Monte Carlo standard error `sqrt(p(1−p)/5000)`, at most 0.71 percentage points. For all 60 combined fractions, the same Hoeffding calculation gives a simultaneous descriptive radius of 2.79 points. At N = 420 and q = 50% the Monte Carlo standard errors of mean duration are 0.044 sessions for the completion rule and 0.393 for the stable rule. A difference of four extra correct decisions in 5,000 paired runs is too small to motivate a change by itself. The experiment is exploratory. We have not selected a winning design using these proportions.

### Checks independent of the random trajectories

- Compare exact integer intervals from both implementations on extreme and mixed histograms. Check monotonicity on all interior grid candidates, reflection, strict margin equality, interior false claims, missing records and malformed inputs.
- For three prefixes of length 245, enumerate all 126 histograms of the five remaining scores in each region. Evaluate the 15,876 joint possibilities per prefix with the original 01D integer implementation. The tested early decisions agree with every continuation. During simulation, also check endpoint equality and outer containment on every path.
- For one region with independent equiprobable scores ±1, count the sign strings crossing either product threshold at the true mean zero at any scheduled look. Propagate surviving counts by binomial convolution and remove first crossings using integer arithmetic. The exact counts divided by 2ᴺ give 0.298174% at 250 and 0.363695% at 420, rounded. The reference bound for two tails is 2/80. This tests a specific law and a product boundary, separately from the width and decision gates.

## How to read the tables

| File | Fields and denominators |
| --- | --- |
| [replication.csv](replication.csv) | Each row identifies the case, fixed sessions, rule, seed and replicate count. `published` and `fresh` count combined passes. `change_pp` is fresh minus published in points. `fresh_covered` and `fresh_wrong_anywhere` count joint containment and false claims anywhere before applying the release gate, as in 01D. |
| [outcomes.csv](outcomes.csv) | Each case, cap and rule has a scope label, seed and 5,000 paths. The four counts `early_yes`, `early_open`, `cap_yes`, `cap_open` partition those paths. `released = combined + wrong_anywhere`. Only actual releases enter the wrong count here. `miss_on_release` counts paths with both a release and a joint coverage failure. Divide these counts by all paths for unconditional rates. |
| Duration and paired fields | Totals and sums of squares refer to sessions used. `mcse_sessions` is the sample standard deviation divided by the square root of the path count. Quantiles use nearest ranks. Mean attempts equal eight times mean sessions. Savings use that row's cap. `only_fixed_combined` and `only_this_combined` count opposite directions of paired disagreement on combined success. |
| [stops.csv](stops.csv) | Each row counts releases and open outcomes terminating at one look, including zero counts. Sum over the nine looks for the corresponding outcome row. |

## Before any physical study

Keep the upstream minimum of 20 attempts per condition as a separate feasibility proposal. Even with perfect pairing it yields only five four-pose sessions. Identify the independent unit, record the four joint cells, verify resets, measure missingness, order, learning, time and shared environmental effects, and agree on the relevant workloads and loss for wrong decisions. A pilot cannot by itself rule out drift. Pick a single rule, a justified cap and a response to protocol violations before seeing confirmatory data. Do not use the same outcomes to choose an analysis and certify it. Any interruption required by the upstream safety protocol takes precedence. An interrupted or compromised study cannot be converted into a statistical success by these rules.

## Methodological references

- [Law, Grayling and Mander, Introduction and §2.1](https://doi.org/10.1002/pst.2067) distinguish stopping when the final decision is determined from stopping on a prediction. Our extreme-completion argument concerns two regional intervals and a continuum of workloads.
- [Waudby-Smith and Ramdas, §§2 and 4](https://arxiv.org/abs/2010.09686v7) develop product tests and confidence sequences under bounded observations and a common conditional mean. The coefficient, reflection and decision rules here follow the project specifications above.
- [Howard et al., §1](https://doi.org/10.1214/20-AOS1991) discuss time-uniform coverage and monitoring. The full-schedule argument and the counterexample here distinguish two different targets.
- [Hoeffding, Theorems 1 and 2](https://doi.org/10.1080/01621459.1963.10500830) supply the bounded independent deviation inequalities used for the simulation diagnostics.
- [01C protocol](../01c-experimental-design/protocol.md) and [01D methods](../01d-experimental-efficiency/review.md) specify the original comparison, operational caveats, planning variance and predecessor analyses.
