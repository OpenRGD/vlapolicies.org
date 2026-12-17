# Can we stop an ACT versus SmolVLA comparison early?

[Research index](../) · **VLA-POLICIES-01E** · Opened 17 December 2026 · [Quaderno in italiano](#quaderno-in-italiano)

**Independent Methodology Review & Adaptive Experimental Design**

We reimplemented the statistical tests in [01D](../01d-experimental-efficiency/) and studied two ways to stop a synthetic SO-101 comparison. The first preserves the decision that would have been reached at the end of a fixed schedule. The second can finish substantially sooner if the expected advantage stays constant given the history of the experiment.

**Recommendation.** Keep the fixed design as the reference. Review the first stopping rule for possible use when sessions are independent but performance can change. Keep the second as a sensitivity analysis until there is a credible case for stability. We have no measured cost, physical sample size or approval to start a trial.

| Review activity | Status |
| --- | --- |
| Repeat 01C and 01D with their original scripts | Reproduced |
| Recalculate all 392 cells in the 01D sensitivity study with separate code and fresh draws | Complete. Two first qualifying budgets moved. |
| Check early decisions with exact arithmetic, enumeration and 100,000 synthetic schedules | Complete. The stability assumption is consequential. |
| Independent external assessment | **Open**. [Reviewer brief and response form](reviewer.md) |

The reimplementation belongs to the same project. Its authorship does not constitute external review. [Methods, evidence and limitations](review.md) · [Plan](plan.json) · [Replication](replication.csv) · [Outcomes](outcomes.csv) · [Stopping times](stops.csv)

## How much work could we avoid?

For illustration, suppose synchronous SmolVLA leads ACT by 30 percentage points at central starts and trails it by 30 points at lateral starts. Only one policy succeeds in 50% of matched pairs. Both regions get two pairs per session, or eight individual attempts in total. Each row for a given cap uses the same 5,000 simulated schedules.

| Session cap | Rule | Mean sessions | 90th percentile | Mean saving vs cap | Correct decisions out of 5,000 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 250 | Fixed | 250.00 | 250 | — | 4,162 |
| 250 | Preserve the final decision | 249.74 | 250 | 0.105% | 4,162 |
| 250 | Assume a stable conditional mean | 227.62 | 250 | 8.95% | 4,277 |
| 420 | Fixed | 420.00 | 420 | — | 4,985 |
| 420 | Preserve the final decision | 412.23 | 420 | 1.85% | 4,985 |
| 420 | Assume a stable conditional mean | 261.62 | 294 | 37.71% | 4,989 |

A decision requires sufficiently narrow intervals for both regions and a preferred policy at both 20% and 80% lateral starts. A correct decision also avoids every false directional claim between these workloads. The simulator checks correctness after stopping. An open result leaves the question unsettled.

**The denominator matters.** The 37.71% saving uses a 420-session ceiling. The resulting average still exceeds the shorter fixed plan of 250 sessions. Under 80% discordance, the stable rule averages 382.18 sessions at the larger cap. With a true tie, preserving the final decision saves 9.87% by recognizing that a decision has become impossible. There is no preferred policy in that case.

## When an early decision fails

Imagine 250 sessions in which only SmolVLA succeeds for the first 125, followed by 125 where only ACT succeeds. Both regions finish tied. The rule that assumes stability backs SmolVLA after just 100 sessions. The rule that preserves the final decision stops at 225 without selecting a policy. The fixed plan reaches the same conclusion at 250.

In a separate **randomized stress scenario** with an expected gain of 50 points reversing halfway through 420 sessions, the rule that assumes stability issued a false preference in all 5,000 runs. Its assumption is deliberately violated. Neither of the other rules issued a preference. The example shows why an attractive stopping time alone cannot select the method.

## What survived replication?

Each entry below is the first tested session count to clear 01D’s simulation criterion after its allowance for Monte Carlo uncertainty. We compared the five-component method from 01C with the sample-size-dependent rule from 01D under the same scenarios and the same grid.

| Scenario | 01C published | 01C fresh | 01D published | 01D fresh |
| --- | ---: | ---: | ---: | ---: |
| ±30 points, 50% discordant | 310 | 310 | 250 | 250 |
| ±30 points, 65% discordant | 420 | 420 | 330 | 330 |
| ±30 points, 80% discordant | 520 | 520 | 420 | **430** |
| ±20 points, 50% discordant | None through 1,000 | None through 1,000 | 950 | **900** |

The relative advantage of 01D held in these cases. Precise cutoffs can move with the random sample. The 310 and 250 results concern the 01D follow-up. The earlier 01C study used its own screening design. We kept both original studies and both current ceilings unchanged.

## Reproduce

Use the repository checkout with the sibling 01C and 01D folders. From this folder, run the following command using Python 3.9+ and the standard library. The reference run used CPython 3.12.16.

```sh
python3 -B reproduce.py --workers 4
```

Expect 17 tests, two exact crossing probabilities, 392 replication rows, 60 outcome rows, 540 stopping-time rows and a notebook data match. Omit `--workers 4` for serial execution. Use `--quick` to skip full simulation regeneration. The scripts run offline and do not write to the checkout.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Puoi cambiare il limite di sessioni e lo scenario, confrontare le tre regole e verificare cosa succede se il vantaggio si inverte nel tempo. I dati sono incorporati nel file.

[Previous study · Experimental efficiency and critical review](../01d-experimental-efficiency/)
