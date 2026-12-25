# Can different joint responses produce identical recorded data?

[Research index](../) · **VLA-POLICIES-01F.5** · 25 December 2026 · [Quaderno in italiano](quaderno.it.md)

**Shared Dynamics & Model Identifiability**

Two simulated systems with different delays and gains produce exactly the same stored inputs and outputs on all 448 rows of a small-step test. The best shared model with a fractional delay and output rounding has a relative error below 0.000001, yet **254 parameter pairs** fall within 2% of its minimum. A second test with varied input amplitudes leaves just one pair inside the same band. How much the input varies matters when interpreting a good fit.

This study extends [01F.4 at 860e97e](https://github.com/OpenRGD/vlapolicies.org/tree/860e97ecdde52ba808ef1be4af50422f773f16db/researches/01f4-response-dynamics). The [results table](synthetic.csv) contains **nine synthetic cases only**, including the two observationally identical constructions. No operator data, fitted laboratory values, physical trials, pilot decision or policy outcome are in this archive.

## Eight comparisons

Each of four channels has a recorded input u and a target s. Subtract the first value of each, set earlier inputs to zero and hold the initial displacement at zero. For row t, set d = m + f with integer m and 0 ≤ f < 1. Run the following recurrence from the start without feeding back later target states.

```text
x[t] = u[t] − u[0]
w[t] = (1 − f) x[t − m] + f x[t − m − 1]
z[t] = z[t − 1] + α (w[t] − z[t − 1])
```

| Family | Delay indices | Output | Candidates per fit |
| --- | --- | --- | ---: |
| I | 1 through 12, integer | z | 504 |
| F | 1 through 12 in eighths, including integers | z | 3,738 |
| IQ | As I | q round(z / q) | 504 |
| FQ | As F | q round(z / q) | 3,738 |

Each family has an **individual** fit with one pair (d, α) per channel and a **shared** fit with one pair for all eligible channels. The 42 gains from 01F.4 are 1/40 through 39/40 plus 1/6, 1/3 and 2/3. I includes the one-index first-order model G and the longer-lag model DG. This permits testing the lower boundary of DG. The pure copy with α = 1 remains a separate [01F.4 comparator](../01f4-response-dynamics/README.md#four-hypotheses). Linear interpolation is a causal numerical model. Its step size gives no information about physical clock precision.

For IQ and FQ only the output is rounded to nearest, ties to even. The hypothetical pitch q = 360/4095 and its [source rationale](../01f4-response-dynamics/README.md#four-hypotheses) are unchanged. Keep scale one and phase zero during selection. Test rounding phases −0.25, 0, +0.25 at fixed full-fit FQ parameters separately. A poor score for a phase-zero model cannot rule out discretization.

## What is compared

The primary loss for channel j is the sum of squared errors on predicted increments divided by the sum of squared observed increments over the same intervals. A shared fit minimizes the arithmetic mean of these ratios, giving channels equal weight. Report the square root of that mean. For each channel, a prediction with no motion scores one when target energy is positive. Within a family exact ties select the lowest delay, then the lowest gain. Comparisons among families preserve ties after seven significant digits.

1. **Descriptive fit.** Use 447 increments across 448 rows. Fit all four channels. Also estimate one pair on three entire channels and test it on the fourth, rotating the held-out channel. This probes transfer within the episode. It uses the whole time range of the other channels.
2. **Paired forward test.** The first 15 intervals precede 27 potential blocks of 16. For a block beginning at b require at least 12 nonzero changes in both input and target in [0,b−12) for each participating channel. Require at least two such channels. Freeze these memberships in both passes. Train on [0,b) or [0,b−12), then score [b,b+16) using prior recorded inputs. Never restart from a test target. Pool squared errors and energies over all scored blocks within each channel before averaging ratios across channels. A separate score requires four eligible channels in a block.
3. **Sensitivity.** Remove one scored time block at a time across all four channels, keeping fitted predictions fixed. The same episode supplies every score. No independence, uncertainty interval or generalization to new episodes is implied. A zero denominator on any channel suppresses the macro score and ranking. Per-channel scores remain available wherever defined.
4. **Identifiability.** For F and FQ, retain full-fit pairs with error ≤ 1.02 times the minimum plus 10⁻¹². Report their count and projections onto d, α and d + (1−α)/α. The last expression is the centroid of the unrounded impulse response in index units. Projections may have gaps. This is a descriptive tolerance, with no probability attached.
5. **Residuals.** For the shared F forward simulation, measure lag-one correlation within blocks and signed mean and RMS by sign and size of the most recent prior input increment. Bands use 4q as a numerical split. Counts accompany every band. Neither the split nor the signed associations identify physical speed or direction effects.

The optional retrospective reference, if requested at assembly, stays outside every fit, selection and ranking. The raw DG reproduction uses its original eligibility, so its score can have a different denominator from the paired comparison.

## A check between grid points

Write Pₘ for the predicted increment vector at delay m and a fixed gain, y for the observed increments, and use the equal-channel norm above. Filtering commutes with the two-tap interpolation under the stated initialization. Therefore the following identity holds before rounding.

```text
P(m+f) = (1−f) Pₘ + f Pₘ₊₁
E(m+f)² = (1−f) E(m)² + f E(m+1)² − f(1−f) ‖Pₘ₊₁ − Pₘ‖²
```

Let Rₘ² be the mean of the per-channel minima at integer m, allowing each channel its own gain. Let L be the norm of the input second differences, with an initial zero prepended to the input increments before differencing. The latent update is a nonnegative weighted sum of shifted inputs with weight sum at most one. A zero-filled shift cannot increase the Euclidean norm. Hence the last norm is at most L.

For each adjacent interval, minimize (1−f)Rₘ² + f Rₘ₊₁² − f(1−f)L² over [0,1], clip below at zero and take the square root. This lower bound covers **all** interpolations in the interval for the tested gains. Rounding can move a displacement by at most q/2 at zero phase and each increment by at most q. Subtract q times the square root of the mean of 447/‖yⱼ‖² across channels, clipping at zero, for a conservative rounded bound. The [implementation](scoring.py) reports both grid minima alongside the latent bounds. These results concern the full fit only.

## Constructed evidence

The [generator](controls.py) filters at zero delay and then interpolates the output, independently of the input-interpolation implementation. It stores both channels in binary32. All values below are paired forward relative errors from [synthetic.csv](synthetic.csv). Lower is better. The ninth case duplicates the observed rows of the eighth by construction.

| Constructed inputs and response | I shared | F individual | F shared | FQ shared |
| --- | ---: | ---: | ---: | ---: |
| Common integer delay | <0.000001 | <0.000001 | <0.000001 | 0.037109 |
| Common fractional delay | 0.453106 | <0.000001 | <0.000001 | 0.057095 |
| Four different fractional responses | 0.917784 | <0.000001 | 0.914335 | 0.919037 |
| Rounded integer delay | 0.037010 | 0.037010 | 0.037010 | <0.000001 |
| Rounded fractional delay | 0.455153 | 0.056899 | 0.056899 | <0.000001 |
| Rounded off-grid response, nonzero phase | 0.468209 | 0.405843 | 0.403116 | 0.588722 |
| Noisy shared response | 0.644365 | 0.613390 | 0.612510 | 0.678884 |
| Single-pitch steps A and B | 0.034829 | 0.034829 | 0.034829 | <0.000001 |

- **Pooling.** With different underlying pairs, enforcing a common pair raises error sharply. In the noisy example the difference between individual and shared fits is small. A controlled example cannot estimate the benefit in a second episode.
- **Rounding.** The matched rounded fractional case recovers (2.375, 0.5). In the off-grid case the generator uses (2.36, 0.37) with a quarter-pitch phase. A continuous model wins despite the rounded observations.
- **Non-uniqueness.** With input changes of one pitch every 12–15 rows, (2.25, 0.5) and (3, 0.75) cross each threshold on identical rows. Their recorded traces match exactly. The best pair printed by a tie rule cannot resolve the generating mechanism.

## Reproduction

From the repository root with trusted sources, Python 3.9+ and the preceding studies in place, run either command.

```sh
python3 -I -B -S researches/01f5-shared-dynamics/reproduce.py
python3 -I -B -S researches/01f5-shared-dynamics/reproduce.py --parquet
```

The first command runs 21 standard-library tests and regenerates the 72-row CSV in memory. The second runs 32 tests on Linux with PyArrow already installed. It exercises only synthetic temporary homes. Both report nine cases, zero historical rankings and zero physical trials. [Numerical tests](test_scoring.py) · [Reader tests](test_portable.py) · [Portable assembly](pack.py) · [Local guide](quaderno.it.md)

The offline operator script requires a separate explicit invocation. No record is shifted or rewritten. A score does not establish synchronization, latency, applied commands, physical units, calibration, safe operation or a policy choice. ChatGPT assisted with implementation, mathematical checks and writing.
