# VLA Policies

**When would you choose a different policy for the same robot?**

This public research archive from [OpenRGD](https://openrgd.org/vla) examines how the choice of a vision-language-action (VLA) policy depends on the work a robot will do. Each note pairs its conclusion with the observations, assumptions and calculations behind it.

## Latest study

[**How much evidence would justify a choice between ACT and SmolVLA?**](researches/01c-experimental-design/) · 17 December 2026

Twenty attempts per policy give only five sessions in our proposed four-pose design. Even a perfect run cannot settle the comparison under the chosen statistical rule. Our [offline validation](researches/01c-experimental-design/protocol.md) examines nine synthetic scenarios, including missing outcomes, a change in the preferred policy and an error caused by counting the same sessions repeatedly.

[Browse the research index](researches/) · [Quaderno 01C in italiano](researches/01c-experimental-design/#quaderno-in-italiano)

## Prior evidence

[**When does the starting position change which policy to choose?**](researches/01b-state-of-the-art/) · 17 December 2026

On ten SO-101 layouts, SmolVLA completed 56 transfers. Its success rate was 52.83% among trials where the arm started and 28% across all assigned attempts. That choice of denominator changes which policy appears to lead. A [review of 24 works](researches/01b-state-of-the-art/review.md) identifies what we still need to measure to compare central and lateral starts.

[Quaderno 01B in italiano](researches/01b-state-of-the-art/#quaderno-in-italiano)

## First study

[**How task mix changes a policy comparison on the SO-101**](researches/01a-so101-task-mix/) · 17 December 2026

In a comparison of π₀.₅ and Wall-X, changing the share of precision placements reverses the order of the two scores. The [first note](researches/01a-so101-task-mix/) shows where they tie, why one additional success matters, and how to repeat the analysis.

[Quaderno 01A in italiano](researches/01a-so101-task-mix/#quaderno-in-italiano)

## Reproduce the analyses

From the repository root, run these commands with Python 3.9 or later. All three scripts use the standard library and run offline.

```sh
python3 researches/01a-so101-task-mix/reproduce.py
python3 researches/01b-state-of-the-art/reproduce.py
python3 -B researches/01c-experimental-design/reproduce.py
```

For background on the robot and its evaluation protocol, see the [OpenRGD SO-101 evaluation](https://openrgd.org/lerobot/so101-evaluation). Each note identifies which results come from other authors, which calculations we performed and which experiments remain proposals.
