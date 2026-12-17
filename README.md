# VLA Policies

**When would you choose a different policy for the same robot?**

This public research archive from [OpenRGD](https://openrgd.org/vla) examines how the choice of a vision-language-action (VLA) policy depends on the work a robot will do. Each note pairs its conclusion with the observations, assumptions and calculations behind it.

## Latest study

[**Can we stop an ACT versus SmolVLA comparison early?**](researches/01e-adaptive-design/) · Opened 17 December 2026

A separate calculation of 392 planning results moved two sample-size thresholds. Across 100,000 synthetic schedules, one early stopping rule preserved the fixed plan’s decision at both workload endpoints. A faster rule relied on a stable expected advantage and failed when that advantage reversed. The [independent review](researches/01e-adaptive-design/reviewer.md) remains open.

[Browse the research index](researches/) · [Quaderno 01E in italiano](researches/01e-adaptive-design/#quaderno-in-italiano)

## Experimental efficiency

[**Can we cut the cost of choosing between ACT and SmolVLA?**](researches/01d-experimental-efficiency/) · 17 December 2026

Under three synthetic scenarios with the same regional advantages, changing the statistical rule reduced the first qualifying budget by about one fifth. The number of pairs where just one policy succeeded mattered more. The [methods review](researches/01d-experimental-efficiency/review.md) explains when that saving applies and why a small rehearsal cannot determine a physical sample size.

[Quaderno 01D in italiano](researches/01d-experimental-efficiency/#quaderno-in-italiano)

## Proposed experiment

[**How much evidence would justify a choice between ACT and SmolVLA?**](researches/01c-experimental-design/) · 17 December 2026

Twenty attempts per policy give only five sessions in our proposed four-pose design. Even a perfect run cannot settle the comparison under the chosen statistical rule. Our [offline validation](researches/01c-experimental-design/protocol.md) examines nine synthetic scenarios, including missing outcomes, a change in the preferred policy and an error caused by counting the same sessions repeatedly.

[Quaderno 01C in italiano](researches/01c-experimental-design/#quaderno-in-italiano)

## Prior evidence

[**When does the starting position change which policy to choose?**](researches/01b-state-of-the-art/) · 17 December 2026

On ten SO-101 layouts, SmolVLA completed 56 transfers. Its success rate was 52.83% among trials where the arm started and 28% across all assigned attempts. That choice of denominator changes which policy appears to lead. A [review of 24 works](researches/01b-state-of-the-art/review.md) identifies what we still need to measure to compare central and lateral starts.

[Quaderno 01B in italiano](researches/01b-state-of-the-art/#quaderno-in-italiano)

## First study

[**How task mix changes a policy comparison on the SO-101**](researches/01a-so101-task-mix/) · 17 December 2026

In a comparison of π₀.₅ and Wall-X, changing the share of precision placements reverses the order of the two scores. The [first note](researches/01a-so101-task-mix/) shows where they tie, why one additional success matters, and how to repeat the analysis.

[Quaderno 01A in italiano](researches/01a-so101-task-mix/#quaderno-in-italiano)

## Reproduce the analyses

From the repository root, run these commands with Python 3.9 or later. All five scripts use the standard library and run offline. Keep the 01C and 01D directories in place for the later studies. For the last three studies, append `--quick` to skip regenerating the Monte Carlo counts.

```sh
python3 researches/01a-so101-task-mix/reproduce.py
python3 researches/01b-state-of-the-art/reproduce.py
python3 -B researches/01c-experimental-design/reproduce.py
python3 -B researches/01d-experimental-efficiency/reproduce.py --workers 4
python3 -B researches/01e-adaptive-design/reproduce.py --workers 4
```

For background on the robot and its evaluation protocol, see the [OpenRGD SO-101 evaluation](https://openrgd.org/lerobot/so101-evaluation). Each note identifies which results come from other authors, which calculations we performed and which experiments remain proposals.
