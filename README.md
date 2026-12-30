# VLA Policies

**When would you choose a different policy for the same robot?**

This public research archive from [OpenRGD](https://openrgd.org/vla) examines how the choice of a vision-language-action (VLA) policy depends on the work a robot will do. Each note pairs its conclusion with the observations, assumptions and calculations behind it.

## OpenRGD ecosystem

This research archive asks how task demands and observation conditions affect policy choice. It complements, rather than replaces, the model taxonomy and predictive-action research of the World Action Models programme. The archive keeps offline analysis, synthetic controls and physical evaluation distinct.

- [OpenRGD Ecosystem](https://openrgd.org/ecosystem) — technical standards, related research projects and authoritative source references.
- [Italia Robotica — ecosystem (Italian)](https://italiarobotica.it/ecosistema-openrgd) — the applied research and laboratory perspective.
- [World Action Model research](https://worldactionmodel.org/) — predictive action selection and experimental design.
- [SimToReal](https://simtoreal.org/) — questions about simulation and physical transfer.

These contextual references do not establish policy superiority, physical pilot readiness or scientific validation. Cite the particular study and its limitations.

## Latest study

[**How far does a residual correction help?**](researches/01f8-hybrid-horizons/) · 30 December 2026

Six synthetic controls separate forecast horizon, future command information and observation frequency. In the hybrid example, relative error at twelve steps changes from 1.0000 with the last command held to 0.1977 when the future commands are supplied for diagnostic replay.

[Quaderno 01F.8 in italiano](researches/01f8-hybrid-horizons/quaderno.it.md) · [Synthetic results](researches/01f8-hybrid-horizons/synthetic.csv)

## Residual predictability

[**Can the previous residual help predict the next increment?**](researches/01f7-residual-predictability/) · 30 December 2026

A correction using the most recent measured state reduces the error by 29.1% on a synthetic series with persistent disturbances. The benefit disappears when new states are withheld. Seven examples compare four responses and a control without updates.

[Quaderno 01F.7 in italiano](researches/01f7-residual-predictability/quaderno.it.md) · [Synthetic results](researches/01f7-residual-predictability/synthetic.csv)

## Residual structure and excitation coverage

[**How much can residuals tell us about a shared response?**](researches/01f6-residual-coverage/) · 29 December 2026

A correct simulated response leaves either positive or negative residual correlation under two recording perturbations. Reordering the same input changes increases the separation of two nearby models by a factor of 9.86.

[Quaderno 01F.6 in italiano](researches/01f6-residual-coverage/quaderno.it.md) · [Synthetic results](researches/01f6-residual-coverage/synthetic.csv)

## Shared dynamics and model identifiability

[**Can different joint responses produce identical recorded data?**](researches/01f5-shared-dynamics/) · 25 December 2026

Two different simulated responses produce exactly the same observations on a sequence of small steps. Nine constructed cases compare shared and individual parameters, fractional delays and output rounding.

[Quaderno 01F.5 in italiano](researches/01f5-shared-dynamics/quaderno.it.md) · [Synthetic results](researches/01f5-shared-dynamics/synthetic.csv)

## Offline response dynamics

[**Can four different responses share the same correlation peak?**](researches/01f4-response-dynamics/) · 24 December 2026

Four constructed responses peak three samples later. Checking prediction errors on later blocks distinguishes the four matched controls. Two different queue placements remain indistinguishable, even with zero prediction error.

[Quaderno 01F.4 in italiano](researches/01f4-response-dynamics/quaderno.it.md) · [Synthetic results](researches/01f4-response-dynamics/synthetic.csv)

## Acquisition and temporal provenance

[**Can an action–state correlation peak locate a delay?**](researches/01f3-acquisition-provenance/) · 24 December 2026

In a synthetic system with no queue, gradual updates give a three-sample peak on a smooth input and a one-sample peak on a step. An offline reconstruction checks how two public LeRobot revisions pair observations and actions, generate timestamps and write numeric rows.

[Quaderno 01F.3 in italiano](researches/01f3-acquisition-provenance/quaderno.it.md)

## Offline trajectory characterization

[**What can one recorded episode tell us about motion?**](researches/01f2-offline-trajectories/) · 23 December 2026

Two synthetic traces have the same endpoints and path length. One has 339 unchanged intervals out of 447, the other only 15. The offline analysis separates stored changes, nominal derivatives and questions that require an independent physical reference.

[Quaderno 01F.2 in italiano](researches/01f2-offline-trajectories/#quaderno-in-italiano) · [Guida per Fedora](researches/01f2-offline-trajectories/operator.it.md)

## Local evidence recovery

[**Which SO-101 evidence can we recover without contacting the robot?**](researches/01f1-local-evidence/) · 18 December 2026

The offline reader checks candidate calibration files, dataset metadata, software versions, model files and historical references. The public examples use temporary fixtures. Matching an archived file can establish its provenance only as far as the reference itself is trusted. The physical pilot remains open.

[Browse the research index](researches/) · [Guida 01F.1 in italiano](researches/01f1-local-evidence/operator.it.md)

## Pilot design and readiness

[**Can the SO-101 lab run a matched ACT and SmolVLA pilot?**](researches/01f-pilot-readiness/) · 18 December 2026

The proposed five-session pilot pairs 40 attempts across four starting poses. The illustrative schedule changes policy 28 times. A [resource calculation](researches/01f-pilot-readiness/protocol.md#time-and-resource-model) shows how those changes affect the time needed. The [readiness review](researches/01f-pilot-readiness/readiness.csv) identifies what the lab still needs to verify before physical work.

[Quaderno 01F in italiano](researches/01f-pilot-readiness/#quaderno-in-italiano) · [Scheda operativa](researches/01f-pilot-readiness/operator.it.md)

## Adaptive design

[**Can we stop an ACT versus SmolVLA comparison early?**](researches/01e-adaptive-design/) · Opened 17 December 2026

A separate calculation of 392 planning results moved two sample-size thresholds. Across 100,000 synthetic schedules, one early stopping rule preserved the fixed plan’s decision at both workload endpoints. A faster rule relied on a stable expected advantage and failed when that advantage reversed. The [independent review](researches/01e-adaptive-design/reviewer.md) remains open.

[Quaderno 01E in italiano](researches/01e-adaptive-design/#quaderno-in-italiano)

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

From the repository root, run these commands with Python 3.9 or later. All thirteen default reproductions use the standard library and run offline. The 01F.1 file checks require Linux. Optional 01F.3 source tests use separate upstream trees, and its Parquet checks also need NumPy, Datasets and PyArrow. Optional 01F.2, 01F.4, 01F.5, 01F.6 and 01F.7 Parquet tests require Linux and an existing PyArrow installation. Keep the preceding studies in place for the later ones. For 01C through 01E, append `--quick` to skip regenerating the Monte Carlo counts.

```sh
python3 researches/01a-so101-task-mix/reproduce.py
python3 researches/01b-state-of-the-art/reproduce.py
python3 -B researches/01c-experimental-design/reproduce.py
python3 -B researches/01d-experimental-efficiency/reproduce.py --workers 4
python3 -B researches/01e-adaptive-design/reproduce.py --workers 4
python3 -B researches/01f-pilot-readiness/reproduce.py
python3 -B researches/01f1-local-evidence/reproduce.py
python3 -B -S researches/01f2-offline-trajectories/reproduce.py
python3 -I -B -S researches/01f3-acquisition-provenance/reproduce.py
python3 -I -B -S researches/01f4-response-dynamics/reproduce.py
python3 -I -B -S researches/01f5-shared-dynamics/reproduce.py
python3 -I -B -S researches/01f6-residual-coverage/reproduce.py
python3 -I -B -S researches/01f7-residual-predictability/reproduce.py
```

For background on the robot and its evaluation protocol, see the [OpenRGD SO-101 evaluation](https://openrgd.org/lerobot/so101-evaluation). Each note identifies which results come from other authors, which calculations we performed and which experiments remain proposals.
