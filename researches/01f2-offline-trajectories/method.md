# Interpreting a recorded trajectory

[Study 01F.2](README.md) · 23 December 2026

## Question and evidence

How much can we learn from stored values if capture clocks, action application and physical units have no qualified binding? The target is episode zero of the [reported SO-101 recording](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json), observation `SO101-OP-20260830-DATASET-SMOKE`. The source is an operator report. Its 15 s window and 448 samples do not determine the physical sampling rate.

This method has two inputs with distinct uses.

* [Synthetic columns](examples.py) exercise the arithmetic. Only those columns produce the numbers in [synthetic.csv](synthetic.csv) and [report.it.html](report.it.html).
* A local user can run the assembled reader on a trusted, stationary cache. Output describes the files selected at that time. The files are never sent to this repository. A match on size, time or names cannot authenticate a particular historical recording.

## Source review before implementation

| Existing work | Reused here | Why other outputs remain separate |
| --- | --- | --- |
| [01F.1, pinned revision](https://github.com/OpenRGD/vlapolicies.org/tree/41f11b91326689f60eafaabd3c6c35a3e5f27e3c/researches/01f1-local-evidence) | `pack.py` verifies `audit.py` before taking its bounded directory walk, regular-file reads and strict JSON decoding. The 01F.1 companion's Parquet checks are retained in `reader.py`. | The program does not inspect software checkouts, archived reports or calibrations. No new trial CSV parser is introduced. |
| Motion 0.1.13.dev0, `quintic.evaluate` and `tracking.observation_reference_time` | The quintic is a mathematical control. Keep the reference and the time basis explicit. Count repeated values and changes by sign. | A planned path and qualified acquisition or completion times are missing. The planner, the executor and their tracking claims stay outside this method. |
| [Proprioception, source acceptance](https://github.com/OpenRGD/rgd-proprioception/blob/348f86fd97fa19fd911e0ca4a6bc82079416e16a/docs/PROP-01D5-2A1-OWNER-CLOSURE.md) and [directional fixtures](https://github.com/OpenRGD/rgd-proprioception/blob/348f86fd97fa19fd911e0ca4a6bc82079416e16a/src/rgd_proprioception/directional_response.py) | Retain direction, support and missing results. Keep observed values separate from any applied reference or model prediction. | The earlier embodied-runtime 0.9.3 `learning.analyze_joint_episode` requires action results with requested and observed deltas, before and after states. No such records are manufactured. Physical rows never become `SyntheticTrial` objects or admitted observations. |
| SimToReal S2R-01B.5, `workcell.json` and `accept.py` | Check the six labels and order against the nominal workcell. | That readback used a virtual time step and radian coordinates. A label match cannot supply a unit, origin, sign, gripper transform or validated twin. No simulation replay or parameter fitting. |

The Motion and SimToReal artifacts are local reference materials. Public reproduction uses the polynomial below and explicit labels. The code has no runtime dependency on either package. No historical controller setting, motion limit, response delay or resolution is imposed on the 448 samples.

## Construction of the public controls

Let `p(u) = 10u³ − 15u⁴ + 6u⁵`. For each of three successive 144-interval sections evaluate `p(k/144)` at `k = 0,…,143` using exact rational arithmetic before conversion to binary64. Replace the middle section by `1 − p`. Rows 432 to 447 equal 1. The reference rises, returns and rises again. It contains 432 intervals with a change, followed by 15 unchanged intervals. Holding one sample in four keeps exactly 108 changing intervals and 339 unchanged intervals. Both paths are monotone on each section with total variation 3. The velocity peak ratio is approximately 3.992. This is a property of the constructed sequences.

The first five channels are transformations of this same curve. They are dependent examples. The sixth constant channel checks treatment of undefined comparisons. No outcomes, trials, physical error rates, statistically independent samples or inferential claims follow from these examples.

## Input and time checks

The [LeRobotDataset v3 layout](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) separates rows from episode offsets. The reader selects metadata, one data file and one episode file in the known local cache. It never uses a path from dataset metadata. It checks episode index 0, a single nonnegative task index, global and within-episode indices exactly 0 through 447, length 448, half-open bounds [0,448), file and chunk pointers, and no declared visual features. Check both six-element lists for finite numbers on every row. Compare the ordered feature names for state and action after removing one optional `.pos` suffix.

The required order is `shoulder_pan`, `shoulder_lift`, `elbow_flex`, `wrist_flex`, `wrist_roll`, `gripper`. The last channel stays independent. No conversion to degrees, radians, percent or physical aperture is inferred. A repeated value is an exact equality in the stored representation. No threshold from a different experiment is transferred.

This reader is deliberately scoped to a nominal 30 Hz table. Require timestamps to be finite, nonnegative, strictly increasing and within half an interval of the corresponding nominal index relative to the first timestamp. This is a file consistency diagnostic. The nominal span is 447/30 = 14.9 s. Separately test exact equality at all 448 indices to `i/30` rounded to binary32 and binary64, starting at zero. Either sequence can be synthesized from a frame counter. Neither establishes the actual device rate or synchronization.

A second pass compares the selected names and byte digests with the first. This catches many concurrent changes. It cannot prove a globally atomic snapshot, provenance or equality with an earlier inspection. On a selection or validation failure the output is `withheld`, without per-axis results. The reader checks specified columns only. It does not validate all possible Parquet metadata, task labels, or the absence of media elsewhere.

## Descriptors

For each channel, analyze state and action separately in their stored coordinates. Use `d[i] = x[i+1] − x[i]` for indices 0 to 446. Use all intervals without smoothing or interpolation.

| Field | Definition |
| --- | --- |
| `lo, hi, span, travel, net` | Minimum, maximum, their difference, sum of absolute steps, final minus initial. |
| `up, flat, down` | Counts of strictly positive, zero and strictly negative steps. Sum is 447. |
| `flat_run_frames, turns` | Longest run of equal samples, including its first sample. Count changes of sign in the sequence with zero steps removed. |
| `min_step, up_med, down_med` | Smallest nonzero absolute step, median positive magnitude and median negative magnitude. Empty subsets give null. The minimum does not identify encoder resolution. |
| `v95, vmax, peak_step_end` | Nearest-rank 95th percentile and maximum of 447 absolute nominal slopes `30 × abs(d)`. The index is the zero-based end of the first largest step, null on a constant series. |
| `a95, amax, a_rms` | Nearest-rank 95th percentile and maximum absolute value, and root mean square, of 446 nominal second differences `900 × (d[i+1] − d[i])`. |
| `changed_axes_histogram` | Entry k counts intervals where exactly k out of six coordinates change, for k from zero to six. No cross-axis sum of magnitudes. |

Percentiles include zero steps. Numeric summaries use seven significant digits. Nominal derivatives amplify noise, quantization and representation changes. They describe the recorded sequence on the declared grid. They are unsuitable for physical acceleration limits, mechanical diagnosis or gain tuning.

## Comparing the two columns

* **Amplitude-free shape.** Map each series to [0,1] independently using its own minimum and span. `shape_mae` and `shape_p95` summarize 448 absolute differences between corresponding mapped rows. If either series is constant both results are null. No same-unit subtraction, tracking error or gain is reported.
* **Directions.** `sign_table` has action increments as rows and state increments as columns. Both axes are ordered negative, zero, positive. The nine cells sum to 447. A sign relation describes the coordinate conventions as well as the signal.
* **Index sensitivity.** For k in −2, −1, 0, 1, 2 report Pearson correlation of `d_action[i]` with `d_state[i+k]`. Use the same 443 action indices 2 through 444 for all offsets. The state indices remain inside 0 through 446. No wraparound, padding, optimization or automatic realignment. A constant increment vector gives null. Overlap, autocorrelation, smooth trends, unknown filters and clocks prevent interpreting this as a latency estimator.

Inspect intervals with repeated values, large steps, reversals or opposing directions before proposing an explanation. The shape score omits offsets and scale. The full episode can contain ordinary pauses, discontinuities in representation or changed task conditions. A raw series, acquisition log and independent context would be needed to distinguish them. No calibrated corridor, current pose, fault or physical cause is inferred.

## What would change the interpretation?

A same-quantity analysis would require episode-specific units, signs, coordinate origins, calibration and action processing for both arrays. A physical response analysis additionally needs an admitted applied reference, timestamp provenance and an independent association to observations. A simulation comparison needs a validated transform, initial conditions, controller and trace protocol. None of those qualifications follows from this offline analysis. The [pilot readiness record](../01f-pilot-readiness/readiness.csv) stays separate.
