# Can the previous residual help predict the next increment?

[Research index](../) · **VLA-POLICIES-01F.7** · 30 December 2026 · [Quaderno in italiano](quaderno.it.md)

**Residual Predictability & Dynamic Model Adequacy**

A one-step residual correction reduces relative error by **29.1%** on a synthetic sequence with persistent disturbances. If we stop supplying new observations at the training cutoff, the same correction increases error by **0.2%**. That contrast measures the value of fresh state observations in this example. It does not show that the underlying response model has improved.

A second example adds independent-looking noise to levels before differencing. The correction again helps, by **13.1%**, even though the simulated dynamics have not changed. All seven examples use constructed data only. No operator data, fitted laboratory values or physical trial results are included. No policy is selected.

[01F.6 at e917d70](https://github.com/OpenRGD/vlapolicies.org/tree/e917d702007c020deef8295c5c83510224c9888b/researches/01f6-residual-coverage) defines the preceding diagnostic and the portable reader. This extension retains the same integer baseline and paired windows.

## Results on constructed data

The entries below are relative root errors, smaller being better. The primary comparison leaves 12 intervals between the fitted prefix and the test block. [All 21 rows](synthetic.csv) also include fits on the complete record and the comparison without a gap.

| Synthetic case | I | AR | S2 | DA | AR without updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| Matched, stored as float32 | 0.00000116 | 0.00000098 | 0.00000116 | 0.00000116 | 0.00000116 |
| Uncorrelated step generator | 0.11409 | 0.11471 | 0.11409 | 0.11511 | 0.11409 |
| Persistent step generator | 0.15969 | 0.11330 | 0.15969 | 0.15987 | 0.16003 |
| Noise on levels | 0.16313 | 0.14183 | 0.16313 | 0.16480 | 0.16313 |
| Second-order dynamics | 0.27772 | 0.26277 | 0.00000091 | 0.25817 | 0.27772 |
| Sign and size dependence | 0.15443 | 0.15067 | 0.15443 | 0.05920 | 0.15443 |
| Only positive changes | 0.00001013 | 0.00000825 | 0.00001013 | 0.00001013 | 0.00001012 |

Three checks matter when interpreting the table.

- **Fitting can reward excess complexity.** With independent step disturbances, AR improves the fit on all 447 increments and worsens the score on later blocks. Near the numerical floor, small changes can also look large as percentages.
- **An error can be predictable for more than one reason.** Differencing successive noisy levels creates a shared term with opposite signs in adjacent increments. An AR improvement alone cannot locate a physical mechanism.
- **Coverage matters.** DA reduces the error by 61.7% in the sign-and-size case. For positive-only inputs, DA admits no class and returns I on every block. An equality produced by this fallback gives no evidence about the missing direction.

## Four models and their information sets

Each series has 448 levels and 447 first differences. At interval i predict the change from row i to i+1. Define x[t] = u[t] − u[0] with zero prehistory. Start simulated displacement and velocity at zero. The delayed target at row t is x[t−d]. A residual e[i] is the predicted increment minus the recorded state increment. Every input tap precedes its target row.

**I · shared response.** Reuse the integer family in [01F.5](../01f5-shared-dynamics/scoring.py). Fit one d and α across eligible axes. Try integer delays 1 through 12 and 42 gains, consisting of j/40 for j from 1 through 39 plus 1/6, 1/3 and 2/3. The update is z[t] = z[t−1] + α (x[t−d] − z[t−1]). The same prefix supplies the baseline for AR and DA.

**AR · one-step residual prediction.** On each axis use the current I fit to recompute the prefix residuals. Regress e[i] on e[i−1] through the origin on this prefix, clipping ρ to [−0.95, 0.95] and using zero for a zero denominator. Subtract ρ e[i−1] from the I prediction. The last *observed* baseline residual is available after row i, before the target at i+1. This updates information every step, including through the gap. It never refits ρ inside the block. The first interval has zero correction.

For the **no-update control**, let h denote the exclusive training endpoint. Subtract ρ^(i−h+1) e[h−1] from the I prediction instead. No later recorded state enters. Recorded past actions continue to arrive in all comparisons. This is a sensitivity check on AR, not a fifth fitted family. None of these scores represents a blind forecast of future actions.

**S2 · shared second-order response.** Add β (z[t−1] − z[t−2]) to the I update and refit d, α and β jointly. Try β in the order 0, −0.15, +0.15, −0.30, +0.30, −0.45, +0.45. There are 3,528 candidates including I. The coefficients obey −1 < β < 1 and 0 < α < 2(1+β). The recursion feeds back simulated displacements only.

**DA · direction and amplitude.** Keep the I delay and base gain. At interval i classify the input increment at i−d into zero or one of four signed cells. Magnitude up to 4q is small, with q = 360/4095 used as a numeric convention. For each axis and size, require at least 12 tapped changes **of each sign** in the fitted prefix. Each eligible cell may use α, α−0.075 or α+0.075 inside (0,1). Search their joint combinations on prefix squared error. The initial setting, quiet steps and unsupported groups use the base gain. Earlier changes may still influence later responses through the simulated state. These local alternatives do not span every nonlinear plant.

## Evaluation and audit

- Use the paired schedule from 01F.5 for both comparisons. A qualifying joint has 12 or more changes in both input and state before the 12-interval gap. At least two joints must qualify. Fit once before each 16-interval block. Prefixes expand. Previously scored blocks may later enter training. Never reset the simulated state to a measurement.
- For a prefix, minimize the mean of per-axis squared errors divided by each axis's own state-increment energy. Equal scores retain the first candidate in iteration order. DA and AR fit separately per axis after selecting I. The 12-step separation excludes later data from parameter selection. Only the online AR correction uses fresh measured states.
- For testing, sum squared errors over scored blocks per axis, divide by the state-increment energy on those same blocks and take a square root. The macro score is the root mean square of the four relative errors. Report no macro if any axis lacks a denominator. The improvement is 100 × (1 − score / I), undefined when I is zero. Keep raw scores alongside gains.
- Report per-axis RMS in q, lag-one correlation within blocks and the RMS on tapped changes using the I delay for every method. A separate breakdown restricts all four scores to taps with DA support. Remove each scored time block once across eligible axes, keeping predictions fixed. The resulting range measures sensitivity, not sampling uncertainty.
- The complete record is also fitted separately for descriptive checks. No full-record estimate selects a forward parameter. One trajectory and reused windows cannot establish generalization to new episodes, hardware timing, actuator causality or pilot readiness. The public study never contacts a robot.

[experiments.py](experiments.py) constructs levels independently of the learner using deterministic sequences from 01F.5. Inputs change by ±0.125 or ±0.75. The baseline uses lag 3, gain 1/2. The controlled variants use an AR disturbance coefficient of 0.75, a second-order coefficient of 0.30 or sign-dependent changes of 0.075 in gain with opposite effects in the two size bands. All stored target levels are rounded to float32. Each case uses four fitted channels and two support-only channels. The examples demonstrate possible behavior with one deterministic realization each.

## Reproduce

Run from the root with Python 3.9 or later and the previous study directories in place. The first command uses only the standard library. The second adds Linux checks with PyArrow already installed and temporary synthetic files.

```sh
python3 -I -B -S researches/01f7-residual-predictability/reproduce.py
python3 -I -B -S researches/01f7-residual-predictability/reproduce.py --parquet
```

Expect 13 or 24 passing checks respectively, seven cases and 21 rows. The suite compares the output to [synthetic.csv](synthetic.csv). It perturbs future observations, actions and the gap, checks the no-update boundary, verifies the baseline against 01F.6 and exercises missing coverage. [The Italian guide](quaderno.it.md) documents the private reader. [The assembler](pack.py) checks the preceding build and discards its example parameters.
