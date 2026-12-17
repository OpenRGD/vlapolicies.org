# VLA Policies

**When would you choose a different policy for the same robot?**

This public research archive from [OpenRGD](https://openrgd.org/vla) examines how the choice of a vision-language-action (VLA) policy depends on the work a robot will do. Each note pairs its conclusion with the observations, assumptions and calculations behind it.

## Start here

[**How task mix changes a policy comparison on the SO-101**](researches/01a-so101-task-mix/) · 17 December 2026

In a comparison of π₀.₅ and Wall-X, changing the share of precision placements reverses the order of the two scores. The [first note](researches/01a-so101-task-mix/) shows where they tie, why one additional success matters, and how to repeat the analysis.

[Browse the research index](researches/) · [Dati e quaderno interattivo in italiano](researches/01a-so101-task-mix/#quaderno-in-italiano)

## Reproduce the first note

From the repository root, run the following command with Python 3.9 or later. The script uses the standard library and runs offline.

```sh
python3 researches/01a-so101-task-mix/reproduce.py
```

For background on the robot and its evaluation protocol, see the [OpenRGD SO-101 evaluation](https://openrgd.org/lerobot/so101-evaluation). Each note identifies which results come from other authors, which calculations we performed and which experiments remain proposals.
