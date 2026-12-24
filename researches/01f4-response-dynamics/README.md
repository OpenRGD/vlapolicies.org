# Can four different responses share the same correlation peak?

[Research index](../) · **VLA-POLICIES-01F.4** · 24 December 2026 · [Quaderno in italiano](quaderno.it.md)

**Offline Response Dynamics & Delay Disambiguation**

A three-sample peak occurs in all four matched examples below. The error on later blocks distinguishes the four constructed responses. Two different queue placements, however, yield identical observations and identical scores. Even perfect prediction cannot tell those placements apart from these two channels.

This study extends [the acquisition reconstruction](../01f3-acquisition-provenance/) and the [offline reader](../01f2-offline-trajectories/). This directory reports synthetic results only. Zero physical trials. No local time series, local results, calibration files, fitted hardware constants, physical latency or policy outcome.

## Four hypotheses

We index rows from 0 through 447. A read precedes a send in the selected recording path. The first regular read that could reflect an input at t is t+1. A lag d includes this first index separation. Two extra cycles correspond to d = 3. The models condition on the **recorded** input u. Its application has no independent confirmation.

Set x[t] = u[t] − u[0] and x[t] = 0 before the episode. Start z at zero. Simulate all 448 displacements from the input alone, with no later observed state fed back. The observation reference is s[t] − s[0]. A held initial input, an initially settled output, and a unit positive scale between numerical displacements are assumptions. Offsets cancel. Gain errors, pre-episode motion, initial load and time-varying calibration can invalidate this setup.

```text
z[t] = (1 − α) z[t−1] + α x[t−d]
```

| Family | Integer d | α | Observed displacement | Candidate count |
| --- | --- | --- | --- | ---: |
| D · pure delay | 1–12 | 1 | z | 12 |
| G · first-order | 1 | grid | z | 42 |
| DG · extra delay with first-order response | 2–12 | grid | z | 462 |
| Q · first-order with quantized observation | 1 | grid | q × round(z / q) | 42 |

The grid is 1/40 through 39/40 at steps of 1/40 plus 1/6, 1/3 and 2/3. Rounding is nearest with ties to even. The latent update stays continuous. The working pitch q = 360/4095 follows the selected [conversion](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/motors/motors_bus.py#L874-L877) and [resolution](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/motors/feetech/tables.py#L187-L192). It is a numerical hypothesis for position channels. Neither encoder origin nor physical units are inferred. Q has no extra delay. A delayed, quantized system can fall outside all four families.

## Scoring and prediction

1. **Descriptive fit.** Let Δs[i] = s[i+1] − s[i]. Choose each family's minimum sum of squared increment errors on all 447 intervals. Report its square root divided by the Euclidean norm of the observed increments. An unchanged prediction scores 1 when that norm is positive. The secondary position MAE is a percentage of the observed span on all 448 rows, using the same fitted parameters. The 423-pair correlation check from 01F.3 stays separate, with positive offsets 1 to 12, action indices 12 through 434. No row is rewritten.
2. **Forward check.** Partition the 447 intervals into a first prefix of 15, followed by 27 blocks of 16. For a test block [b,b+16), choose parameters with the smallest cost on [0,b). Only start scoring after at least 12 nonzero changes in each prefix series. All models see exactly the same blocks. A prediction at t can use recorded inputs up to t−d. It never uses a later state to restart the filter. This is prediction conditional on available input, not a forecast of the operator. Pool squared errors and state energy across the scored increments before taking the square root.
3. **Sensitivity.** Repeat using a gap of 12 increments between parameter estimation and scoring. The gap limits adjacency in the target data, while the simulated state continues to evolve. The two runs may have different coverage. Removing a single test block from pooled scores reuses existing predictions without retraining. The resulting counts are sensitivity checks, not independent trials or confidence intervals.
4. **Ties and exclusions.** Within a family exact cost ties choose lower d then lower α. Across families all ties at seven significant digits are retained. Empty or zero-energy test sets produce null scores and no ranking. Axes with fewer than 12 changes of either series are left descriptive, as are the final two channels by design. A single moving block or a small gap between scores warrants caution. The 12-change and 16-step choices are analysis settings, not empirical sufficiency thresholds.

## Results on constructed data

Each row here uses the same three smooth ramps from 01F.3, scaled to 80 synthetic units. The table shows forward relative increment error, lower is better. Bold marks the smallest value in a row.

| Generating process | Positive peak | D | G | DG | Q | Scored steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Two additional command cycles | +3 | **0** | 0.003271 | 0.000614 | 0.053528 | 432 |
| Two additional observation cycles | +3 | **0** | 0.003271 | 0.000614 | 0.053528 | 432 |
| Gradual update, α = 1/3 | +3 | 0.002908 | **0.000003** | 0.002298 | 0.053492 | 432 |
| One extra cycle, α = 1/2 | +3 | 0.000995 | 0.002428 | **0.000003** | 0.053501 | 432 |
| Gradual update, α = 1/3, observed on grid | +3 | 0.053230 | 0.053176 | 0.053215 | **0.000003** | 416 |

The matched cases are correctness controls. They use known parameters from the candidate grid. Independent constructions include the 01F.3 channel and a direct convolution. Tiny residuals arise from storing synthetic signals in binary32. The [full table](synthetic.csv) includes three more controls.

- **Off-grid dynamics.** A delayed response with α = 0.37 and quantization gives DG the lowest forward error, 0.05521, close to G at 0.05530. A winning family can omit part of the actual mechanism.
- **Changing delay.** A switch from 1 to 6 at row 304 produces a peak at +3. G minimizes full-fit error and DG minimizes forward error. The generator is a switching delay.
- **Late burst.** Only one block has an eligible prefix. Two models tie on that block and the guarded run has no score.

These tests do not locate the first physical effect. They cannot separate a change in the drive, a change in visibility and a different operator waveform on their own. Keep the labels untouched. The procedure provides no evidence for a fixed time correction, training decision or pilot admission.

## Reproduction

From the repository root, using trusted project files and Python 3.9 or later.

```sh
study=researches/01f4-response-dynamics
python3 -I -B -S "$study/reproduce.py"
python3 -I -B -S "$study/reproduce.py" --parquet
```

The first command runs 18 standard-library tests. The optional second command runs 24 tests on Linux with PyArrow already installed. It exercises the assembled script on temporary synthetic episodes under a temporary HOME. Neither command inspects an operator dataset. The operator path is a separate, explicit local run described in the [Italian notes](quaderno.it.md). The default test checks the portable file digest and all 32 rows of the synthetic table.

[Scoring](response.py) · [Control generators](controls.py) · [Reader assembly](pack.py) · [Operator entry](operator_tail.py) · [Tests](test_response.py) · [Parquet integration](test_portable.py)

The procedure is exploratory. The earlier sensitivity study informed the range of offsets and the channel selection. ChatGPT assisted with implementation, numerical checks and writing.
