# How much can residuals tell us about a shared response?

[Research index](../) · **VLA-POLICIES-01F.6** · 29 December 2026 · [Quaderno in italiano](quaderno.it.md)

**Residual Structure & Excitation Coverage**

A correct response model can leave strongly correlated errors. In a constructed example, adding noise to recorded levels gives a lag-one correlation of **−0.526** between successive increment errors. Adding a slowly accumulating offset instead gives **+0.879**. The input and the underlying response stay identical.

A second experiment preserves the number, sign and size of every input change. Reordering those changes increases the separation of two nearby models by **9.86 times** after allowing for a different gain. Counts alone miss how much a sequence reveals about dynamics.

The [six rows](synthetic.csv) describe synthetic examples only. This study extends [01F.5 at c1514bb](https://github.com/OpenRGD/vlapolicies.org/tree/c1514bb3f666a9b9f1fed7ae0150d9c5b7eb54de/researches/01f5-shared-dynamics). No laboratory data, fitted laboratory values or private identifiers are included. There were no physical trials. Policy selection and pilot readiness remain open.

## What produces a pattern in the residuals?

For 448 rows, form 447 increments indexed by i from 0 to 446. Use the same first-order response as in 01F.5. Subtract the initial input level, use zero before row 0 and start the predicted displacement at zero. With an integer delay d and gain α, update each row t from 1 to 447.

```text
x[t] = u[t] − u[0]
z[t] = z[t−1] + α (x[t−d] − z[t−1])
e[i] = (z[i+1] − z[i]) − (s[i+1] − s[i])
```

Here s is the recorded target. A positive residual means that the predicted increment is more positive than the recorded increment. The reference never uses a later target as an input. An optional check rounds each predicted displacement to a multiple of q = 360/4095 before differencing, with ties to even. This numerical scale carries no calibration or physical-unit claim.

[examples.py](examples.py) builds a known displacement first and solves for an input that produces it exactly with d = 3 and α = 1/2. All values are dyadic. The generator and fit use different calculations. With 15 initial intervals followed by 27 blocks of 16, we obtain the following Pearson correlations.

| Change to the recorded target | RMS error / q | All 446 pairs | 419 pairs within blocks | After local centering |
| --- | ---: | ---: | ---: | ---: |
| None | 0.000 | Undefined | Undefined | Undefined |
| Noise on levels | 0.572 | −0.526 | −0.540 | −0.544 |
| Alternating drift per block | 0.355 | +0.879 | +1.000 | Undefined |
| Both together | 0.675 | −0.149 | −0.121 | −0.544 |

The noise is a reproducible sequence from the generator in 01F.5, scaled by 1/16. For independent level noise of variance V, successive differences have covariance −V and variance 2V because they share one level with opposite signs. The ideal population correlation is −1/2. The example is a finite sequence. No noise law is being estimated for a robot.

Drift adds a slope of alternating sign, with magnitude 1/32 per interval. Within each block, this alone makes both endpoints of every pair equal. Removing the two endpoint means separately within each block removes that constant component. With both perturbations present, local centering recovers the same correlation as for noise alone. Centering also removes genuine slow variation and can affect small-sample correlations. Use it as a sensitivity check.

## How much information does the input carry?

Both inputs below have 224 positive and 223 negative unit increments. They start at zero and end at one. Compare the simulated increments of the reference above to those of a second model delayed by another 1/8 row. Interpolate adjacent past inputs linearly as in 01F.5. First keep the same gain, then choose the closest of that study’s 42 gains, separately for this input. No target state enters this calculation.

| Input order | Turns | Same gain, RMS / q | Closest gain | Closest RMS / q | Largest block share | Blocks for 90% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All increases first | 1 | 0.08682 | 0.550 | 0.04517 | 80.0% | 2 |
| Deterministic shuffle | 248 | 0.84346 | 0.575 | 0.44543 | 4.9% | 25 |

The last columns describe concentration of squared differences at the closest gain. The 9.86 ratio applies to these two inputs and this grid. The offline calculation examines both −1/8 and +1/8. This probes local separation for a given input. It cannot certify identifiability over continuous parameters, separate a physical delay from a timestamp convention or assign a cause to the errors.

## Offline diagnostic protocol

[diagnostics.py](diagnostics.py) separates three comparisons.

1. **Fixed reference.** Supply an interior integer delay and a gain from the grid. Treat it as retrospective, even when examining just the later windows. Report RMS in q, relative error ‖e‖₂/‖Δs‖₂, signed mean, nearest-rank 95th absolute percentile, counts exceeding q and concentration of squared errors. Correlate available pairs at lags 1, 2, 3, 4, 8 and 12. For lag one also omit each time block in turn, retaining only pairs with both original endpoints. Compare e[i] to Δu[i−k] for k from 1 through 6, always using i from 6 through 446.
2. **Response phases and input coverage.** Group by changes in Δu[i−d], treating prehistory as zero. Distinguish intervals before the first change, changes themselves, 1–12 intervals after the most recent change, and longer rests. Disclose changed inputs whose first tap lies beyond the episode. Contrast sign and size, recent versus all adjacent pairs, and simultaneous residuals between axes on both full and jointly recent supports. Report travel by sign, turns ignoring exact zeros, single-axis and concurrent changes, concentration and the number of isolated starts using [01F.4](../01f4-response-dynamics/). The number (Σ|Δ|)² / ΣΔ² measures concentration by magnitude. It is not a count of independent observations. Count strict exceedances of 2q, 4q and 8q and disclose values within 0.001q of each boundary.
3. **Common forward windows.** Use the exact paired schedule of 01F.5. A joint needs 12 or more changes in both input and target before the 12-interval gap. At least two joints must qualify. Fit one common parameter pair to the eligible axes, giving each axis equal weight after normalizing its prefix squared error by its own prefix increment energy. Repeat for integer I and fractional F with zero gap and with a 12-interval gap. Simulate from the original start, including through the gap. Compare the same 16-interval blocks for the fixed, I and F responses. Accumulate 15 adjacent pairs per block without connecting blocks. For I, repeat the correlation leaving out one scored block at a time with the original predictions held fixed.

For each of the first four axes the paired support can differ. The other two channels supply change counts only. There are no significance thresholds or independent replications here. Undefined correlations, missing means and ratios with zero denominators are null. A single episode cannot demonstrate mechanical coupling, onset, physical latency or deployment readiness.

## Reproduce

From the repository root with Python 3.9 or later and the preceding study folders intact, run the standard-library suite. The optional second command adds isolated Linux tests with an existing PyArrow installation and temporary synthetic Parquet files.

```sh
python3 -I -B -S researches/01f6-residual-coverage/reproduce.py
python3 -I -B -S researches/01f6-residual-coverage/reproduce.py --parquet
```

Expected totals are **12** and **23** passing tests respectively. Both regenerate and check [synthetic.csv](synthetic.csv). The optional tests also check the three-file reread, missing or malformed inputs, timeline, order, support and disclosure boundaries. See [the Italian field guide](quaderno.it.md) for private offline use and the JSON schema. The portable assembler verifies the previous assembly before reusing its file reader and model code.
