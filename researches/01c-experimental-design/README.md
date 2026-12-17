# How much evidence would justify a choice between ACT and SmolVLA?

[Research index](../) · **VLA-POLICIES-01C** · Experimental Design, Statistical Protocol & Offline Validation · 17 December 2026

**Use the first 20 attempts per policy to check the experiment.** With four matched poses per session, that budget gives five independent sessions at best. Even if one policy won every pair, our conservative simultaneous bounds would leave the choice open. This is a property of the proposed design and rule.

**All results here are synthetic.** No new robot trials, model training, hardware connection or benchmark ranking. The design is open for review. The [OpenRGD record for SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) still has no measured comparison.

[Statistical protocol](protocol.md) · [Open decisions](design.json) · [Example trials](synthetic.csv) · [Simulation counts](operating.csv) · [Quaderno in italiano](#quaderno-in-italiano)

## One job, four starting poses

A single SO-101 transfers an object to the same target. Freeze an ACT checkpoint and a synchronous SmolVLA checkpoint. Give each the same two central and two lateral starts in each session. Verify resets and balance which policy goes first. Keep both outcomes together. This builds on [01B](../01b-state-of-the-art/) and the existing [evaluation protocol](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json).

Suppose the two systems both complete **12 of 20** assignments. The deliberately constructed example below shows how different their work can look.

| Synthetic starts | Both succeed | ACT only | SmolVLA only | Both fail | ACT | SmolVLA | SmolVLA − ACT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Center | 4 | 1 | 4 | 1 | 5/10 | 8/10 | +30 pp |
| Lateral | 3 | 4 | 1 | 2 | 7/10 | 4/10 | −30 pp |

Four SmolVLA attempts never start. ACT has two aborted attempts. They stay in the totals. Restricting the comparison to observed starts gives SmolVLA 12/16 and ACT 12/20. That answers a different diagnostic question.

At lateral share `w`, the observed difference is `30 − 60w` percentage points (pp). It crosses zero at 50%. The simultaneous 95% bands are **−58.8 to +78.7 pp** centrally and **−78.7 to +58.8 pp** laterally. The interaction estimate is −60 pp with bounds −157.4 to +117.6 pp. A difference of two differences can span ±200 pp. No workload share in this example justifies preferring either policy.

## What happens as the budget grows?

We simulated nine scenarios at ten fixed budgets with 5,000 replicates per cell. The illustrations use a **five-point practical margin** and jobs with **20% to 80% lateral starts**. Neither value has been selected for the lab.

The hard case below assumes a true +30 pp advantage centrally and −30 pp laterally. The true advantages at the two workload endpoints are +18 and −18 pp. A correct switch requires support for both opposite choices. The last column also requires each regional interval to be at most 20 pp wide and no wrong choice anywhere in the range.

| Independent sessions | Attempts per policy | Both endpoint choices supported | Also meets the precision and error checks |
| ---: | ---: | ---: | ---: |
| 5 | 20 | 0 / 5,000 | 0% |
| 80 | 320 | 15 / 5,000 | 0% |
| 160 | 640 | 816 / 5,000 | 0% |
| 240 | 960 | 3,061 / 5,000 | 1.28% |
| 320 | 1,280 | 4,404 / 5,000 | 87.34% |
| 480 | 1,920 | 4,968 / 5,000 | 99.36% |

**Budget sensitivity.** At 160 sessions the same rule identifies a constant +25 pp advantage throughout the range in 94.50% of runs, yet supports both sides of the switch in only 16.32%. Even at 480 sessions a constant +10 pp advantage earns a choice across the whole range in only 1.28% of runs.

If one uses an exploratory 80% target for the combined check, **320 is the first tested session count** to reach it in the switch, constant +25 pp and drift scenarios. This costs 2,560 individual attempts. The small-effect and missing-outcome cases never reach the target on this grid. The grid cannot identify a minimum between adjacent entries. These are planning illustrations, conditional on the [chosen probability model](protocol.md#simulation-design). They give no estimate of the actual robot's effect or a feasible physical budget.

## Why an independent session matters

Coverage measures how often **both** regional intervals contain the two known synthetic means. Across the 80 cells that respect session independence the lowest observed coverage was 99.70%. The excess over the 95% target comes with wide intervals and many unresolved choices.

In the negative control the policies are equal. We copy eight independent sessions five times each. Treating all 40 labels as independent yields 66.78% coverage and a 10.00% chance of favoring a method somewhere in the workload range. [Exact enumeration](enumeration.py) gives **67.08% coverage and 9.58% risk**. Counting each source session once restores 100% coverage in this particular eight-session example, with no supported choice.

These percentages describe repeated synthetic experiments. At 5,000 replicates the maximum Monte Carlo standard error of any single percentage is 0.71 pp. Budgets share random draws within a scenario. The exact calculations have no Monte Carlo error.

## Recommendation for OpenRGD

Keep the operational minimum as a rehearsal budget. First establish which sessions could be independent, the attainable number of such sessions, how well the scene can be reset and how often records go missing. If the attainable budget cannot resolve the intended question, publish a descriptive pilot or revise the design before collecting confirmatory outcomes.

**Open for independent review.** The practical margin, actual workload, physical setup, time limit and final sample size remain unset. [The review checklist](protocol.md#before-a-physical-comparison) explains how to settle them. There is no change to the shared protocol, database, CMS or runtime.

## Reproduce

From this directory, with Python 3.9+ and the standard library only, run the following offline.

```sh
python3 -B reproduce.py
```

The command runs the unit tests, checks the notebook and synthetic records, repeats the enumeration and regenerates all 90 rows of simulation counts in memory. Expect 19 tests to pass, 4,367 combined successes for the switch at 320 sessions and exact negative-control coverage near 0.670809. Use `--workers 4` for parallel simulation or `--quick` to skip full regeneration. [paired.py](paired.py) prints the joint table and diagnostic counts when run separately.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Puoi cambiare il peso delle partenze laterali e confrontare il costo di cinque scenari. Il quaderno funziona offline. Tutti i dati sono sintetici.

[Previous study · Evidence and research gap](../01b-state-of-the-art/)
