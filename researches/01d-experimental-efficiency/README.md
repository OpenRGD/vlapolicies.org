# Can we cut the cost of choosing between ACT and SmolVLA?

[Research index](../) · **VLA-POLICIES-01D** · Experimental Efficiency, Sample Size Optimization & Critical Methodology Review · 17 December 2026

**Keep the four starting positions. Test a sample-size-dependent rule. Measure how often the policies disagree.** In a synthetic comparison with the same four positions and the same decision requirements, the new rule needed about one fifth fewer attempts across three disagreement settings. The size of the assumed advantage mattered far more than that saving.

This is an **offline simulation and internal methods review**. We did not run either policy, collect SO-101 trials, estimate real costs or commission an experiment. The [OpenRGD comparison SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) remains unmeasured.

[Critical review and proof](review.md) · [Simulation settings](plan.json) · [Reproduce](#reproduce) · [Quaderno in italiano](#quaderno-in-italiano)

## What would count as a useful answer?

In [01C](../01c-experimental-design/) we asked whether the preferred policy changes with the share of lateral starts. The ACT baseline and synchronous SmolVLA each attempt the same transfer. A matched pair contains one attempt by each. A pair is **discordant** when only one succeeds. Both failures and both successes contribute zero to the paired difference. Non-starts, interventions and aborts count as failures.

The simulation gives SmolVLA a 30 percentage point (pp) advantage centrally and ACT a 30 pp advantage laterally. The corresponding gaps at 20% and 80% lateral starts are +18 and −18 pp. A simulated study passes only if all three conditions hold.

1. Both endpoint choices are correct and each clears the five-point margin with simultaneous uncertainty accounted for.
2. Both regional intervals have full width at most 20 pp.
3. No share between the endpoints supports a choice that fails the true margin.

We look for an 80% chance of passing this combined check after allowing for Monte Carlo uncertainty. This target concerns the study's ability to answer a question. It is separate from task success and from the 95% simultaneous coverage target.

## The same schedule under two statistical rules

Each independent session has two central and two lateral pairs, eight individual attempts. The original rule uses a fixed mixture of five fractions. The candidate sets its coefficient from the planned sample size before any outcomes. Both use the same paired data, workload range, margin, confidence target and precision requirement.

The [follow-up grid](sensitivity.csv) used 6,000 replicates per point on fresh random streams. Each entry below is the first **tested** budget to clear the simulation error allowance.

| True regional gaps | Discordant pairs | 01C sessions | 01D sessions | Attempts, 01C → 01D | Reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| +30 / −30 pp | 50% | 310 | 250 | 2,480 → 2,000 | 19.4% |
| +30 / −30 pp | 65% | 420 | 330 | 3,360 → 2,640 | 21.4% |
| +30 / −30 pp | 80% | 520 | 420 | 4,160 → 3,360 | 19.2% |
| +20 / −20 pp | 50% | No pass through 1,000 | 950 | No pass → 7,600 | Undetermined |

At 250 sessions the 01D pass rate fell from **5,120/6,000** to **132/6,000** to **0/6,000** as discordance increased from 50% to 65% to 80%. The average gap stayed fixed. The difference in the two success percentages cannot tell us how often the members of each pair disagree.

**Why did 01C previously show 320 sessions?** Its original grid jumped from 240 to 320. Our first screen also selected 320 after a conservative allowance for simulation error. A separate check found that 310 could suffice. The follow-up above used a finer grid than the original 01C study and more replicates per point than the first screen. The thresholds depend on grid resolution and simulation precision. None is a proven minimum.

## What changes when preparation takes time?

The [first screen](screen.csv) selected one budget per design in the 50% discordance case. We kept these selections fixed for the [fresh check](check.csv) and for the cost comparison. The following rates use 12,000 replicates per selection. All five cleared the same 80% target. They offer different amounts of assurance above it.

| Method | Pairs per region per session | Sessions | Individual attempts | Combined pass rate |
| --- | ---: | ---: | ---: | ---: |
| 01C reference | 2 | 320 | 2,560 | 88.19% |
| 01D randomized subset | 1 | 440 | 1,760 | 85.32% |
| **01D original four poses** | **2** | **250** | **2,000** | **85.02%** |
| 01D two repeats per pose | 4 | 160 | 2,560 | 87.26% |
| 01D four repeats per pose | 8 | 110 | 3,520 | 91.23% |

Let **h** be the time to prepare a session divided by the time for one attempt including reset. Among these selected plans that retain all four poses, the least total time is obtained with the following schedules.

| Session overhead | Attempts per session | Sessions |
| --- | ---: | ---: |
| Below 56/9 ≈ 6.22 attempt times | 8 | 250 |
| Between 56/9 and 96/5 | 16 | 160 |
| Above 96/5 = 19.2 attempt times | 32 | 110 |

Adjacent schedules tie at the boundaries. The randomized subset costs least below 24/19 ≈ 1.26 attempt times if we allow it. It loses exact within-session balance. Our default keeps all four poses. The model assumes equal times per attempt, no extra fatigue, and no calendar limit on independent sessions.

## Three reasons to delay a physical sample-size decision

- **Dependence.** In a [shared-day negative control](stress.csv), 250 sessions had only 50 independent day effects. Treating the sessions as independent gave 89.28% simultaneous coverage. Analyzing the same outcomes by day gave 99.56%. The regrouped analysis met the precision criterion in zero of 12,000 runs.
- **Missing outcomes.** Selectively hiding 40% of SmolVLA-only successes in a constant-advantage case defeated the combined check at every selected design. That stress test illustrates why we must retain both partners and account for unknown outcomes.
- **Method limits.** The 01C rule can retain a width floor. At modest budgets the new rule can still be wider. [The counterexample and assumptions](review.md#what-the-new-rule-fixes) bound what this comparison establishes.

**Recommendation.** Keep the first 20 attempts per policy for feasibility. Measure setup and reset time, actual independence, unsuccessful starts, missingness and the paired outcome counts. Use those observations to bound plausible scenarios. A small rehearsal alone cannot determine a final sample size. Keep it separate from a later confirmatory analysis.

## Reproduce

Use the repository checkout including the sibling 01C directory. All code uses the Python 3.9+ standard library offline. From this folder run the following.

```sh
python3 -B reproduce.py --workers 4
```

Expect 20 checks, then regenerated counts for 305 screening rows, 14 verification rows, four paired comparisons, 52 stress rows and 392 follow-up rows. The last grid returns session pairs of `[310, 250]`, `[420, 330]`, `[520, 420]` and `[None, 950]`. Omit the workers option to run serially. Use `--quick` to check the stored data and notebook without regenerating the simulations. Run [audit.py](audit.py) separately to print the exact cost boundaries and binomial controls.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Puoi cambiare i minuti di preparazione, il tempo medio di una prova e la frequenza degli esiti discordanti. Il calcolo funziona offline.

[Previous study · Experimental design and offline validation](../01c-experimental-design/)
