# How far does a residual correction help?

**VLA-POLICIES-01F.8 · Hybrid dynamics and prediction horizons · 30 December 2026**

[Research index](../) · [Italian notebook](quaderno.it.md) · [Numerical results](synthetic.csv) · [Model](horizons.py) · [Reproduction](reproduce.py)

A recent measurement can help predict the next change. How long does that advantage survive when the next command is unknown? We also ask a separate question. How often must a model receive a fresh observation to predict **one** step ahead?

These are six constructed experiments. All values below come from the deterministic generator in this directory. Physical testing, device latency, safety and policy ranking remain outside this evidence.

## What changes with the information available

The hybrid example contains both a direction-dependent response and a persistent disturbance. Lower relative error is better. The first four rows score the increment at the indicated horizon. The final row scores one step ahead with sparse state updates.

| Information available | Steps | I | AR | DA | DA + AR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Last command held | 1 | 0.2462 | 0.2297 | 0.1967 | **0.1359** |
| Last command held | 3 | 0.2457 | 0.2432 | 0.1967 | **0.1790** |
| Last command held | 12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Known future commands, diagnostic replay | 12 | 0.2466 | 0.2466 | 0.1978 | 0.1977 |
| State supplied every 12 steps, one-step forecast | 12 | 0.2462 | 0.2449 | 0.1967 | 0.1940 |

A score of one matches the error of predicting zero change. At twelve steps the terminal increment is hard to predict even when the response law is exactly known. The generator draws independent command changes and uses a three-step delay. For horizons 1–3, every required command is already available. From step four on, some commands are unknown. This explains the separation between forecast and replay in the example. It cannot locate a physical delay.

## Design

For each case, seeds 9001 and 9002 supply the training episodes. Seeds 9003 and 9004 supply the held-out episodes. Each has 601 positions. Fit once per case. Reset the latent state and residual history at episode boundaries. Common origins are zero-based indices 24 through 588, giving 565 per test episode. Adjacent forecasts overlap. The 1,130 origins are not independent replications.

Let `u` denote the command, `s` the observed level and `y` the displacement of the simulated response from the episode start. All series use the same arbitrary step scale. At step `t` the observation and command through `t` are available. The response starts at zero. Use `u[0]` before the episode begins.

- **I** uses `y[t] = y[t−1] + a (u[t−d] − u[0] − y[t−1])` with `d=3` and `a=0.5` in the controls.
- **DA** lets the gain depend on the sign and magnitude of the change at the delayed input. Nonzero changes are split at four units, with four included in the smaller band. Both signs need 12 training changes each in a band. Otherwise use the baseline. For supported bands, choose the gains jointly from `a` and `a ± 0.075` within (0,1) by minimizing training increment SSE. The first minimum wins. Zero changes keep the baseline.
- **AR** subtracts `rho^h e[t]` from the baseline increment forecast at horizon `h`. The residual is simulated minus observed increment. Fit `rho` through the origin from adjacent residual pairs within training episodes, clipped to ±0.95. Zero regressor energy gives zero correction.
- **DA_AR** uses the same rule with residuals from the fitted DA model. The correction never changes the latent response. Each family estimates its own coefficients.

The fixed anchor isolates the two added mechanisms. A separate optional function fits a baseline on training episodes only, for a different sampling regime. This helper is tested independently and does not generate the table.

## Four measurements

1. `hold_increment` scores the terminal increment at horizons 1, 2, 3, 5, 8 and 12. Future commands take the value at the origin. No future observations enter the forecast.
2. `hold_displacement` scores the cumulative change from the origin to the endpoint, summing all intermediate corrections.
3. `replay_increment` uses the actual future command sequence. It only diagnoses how much information the command sequence provides. It is ineligible for forecast ranking.
4. `refresh` keeps the horizon fixed at one. For each interval `k` train a slope from the sum of the previous `k` residuals to the next residual. At the last refresh `r` this sum needs only the endpoints of the simulated and observed displacement over `[r−k,r]`. Propagate the correction by `rho^(t−r)`. Average squared error equally over all `k` possible sampling phases at each origin. A refresh every step reproduces the one-step score.

Pool squared errors over the two test episodes, divide by the sum of squared targets and take the square root. A zero denominator yields `NA`. Inspect each episode separately before interpreting pooled differences. The CSV rounds to seven decimals and displays magnitudes below 1e−12 as zero.

## Reproduction

Run in this directory with Python 3.9 or later and its standard library.

```sh
python3 -I -B -S reproduce.py
python3 -I -B -S reproduce.py --csv > regenerated.csv
diff -u synthetic.csv regenerated.csv
```

The controls cover a first-order response, persistent increment disturbances, gain variation, their combination, noise on levels and one-sided inputs. The last case tests fallback when a sign is absent. The level-noise case illustrates why predictable increment errors alone cannot identify physical memory. The tests check access to future inputs, sparse endpoints, episode resets, recovery and the published table.

[Previous experiment on one-step predictability](../01f7-residual-predictability/)
