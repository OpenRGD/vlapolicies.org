# Can an action–state correlation peak locate a delay?

[Research index](../) · **VLA-POLICIES-01F.3** · 24 December 2026 · [Quaderno in italiano](quaderno.it.md)

**Acquisition Pipeline & Temporal Provenance Reconstruction**

A read before a send means the first regular observation that could reflect that send is the next one. This ordering alone does not set the maximum of a correlation curve. In our synthetic controls, the maximum occurs three samples later under two different queues and under a gradual response with no queue. With the gradual response, switching from a smooth input to a step moves the maximum from three to one. The first state change is visible on the next read in both cases.

This note combines public source analysis and constructed examples. All numerical results on this page are synthetic. It contains zero physical trials. It has no historical checkout attestation, per-device capture clock, applied-action receipts, private files or policy outcome. The [01F pilot](../01f-pilot-readiness/) and [SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/98763b11c1cd2aafaed3e8473149dad15fc150e8/data/research/so101/evidence.json) stay separate.

## Which value goes into a row?

Two immutable source selections were checked. [LeRobot v0.6.1](https://github.com/huggingface/lerobot/tree/7e241bd630a3719a56157a497ce5d08f244784f1) declares 0.6.1. The [28 August main revision](https://github.com/huggingface/lerobot/tree/4aaff99be4a1d81568c08c8f0296b41b40c99ec4) declares 0.6.2 in its project file. The latter is a commit, with no release status assumed. Fourteen of 21 shared files in [the source manifest](sources.json) have identical bytes, including the follower driver, both bus files and the dataset writer. The second selection adds the timing utility. The recorder itself differs.

| Phase | Teleoperation with one SO-101 pair, scalar position channels and no cameras | Public source in v0.6.1 |
| --- | --- | --- |
| 1. Observe | Read follower positions, process the observation, construct its float32 vector. | [Recorder 289–296](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/scripts/lerobot_record.py#L289-L296), [follower 180–202](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/robots/so_follower/so_follower.py#L180-L202) |
| 2. Read the leader | Read its positions. The processed teleoperator action supplies `action_values`. Separately prepare the robot command. The default pipelines use identity steps. | [Recorder 298–307](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/scripts/lerobot_record.py#L298-L307), [leader 146–153](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/teleoperators/so_leader/so_leader.py#L146-L153), [processors](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/processor/factory.py#L46-L82) |
| 3. Submit | Optional relative clipping can add another position read. Goal positions go through conversion and a group write. A completed host write is insufficient evidence of each motor applying the command. | [Follower 219–230](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/robots/so_follower/so_follower.py#L219-L230), [bus 1221–1285](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/motors/motors_bus.py#L1221-L1285) |
| 4. Append | The recorder holds the return in `_sent_action`. Despite a nearby comment, the action vector comes from `action_values`. The two vectors enter a single frame together. A processor that mutates a shared object would need its own check. | [Recorder 328–338](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/scripts/lerobot_record.py#L328-L338), [feature conversion](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/utils/feature_utils.py#L110-L136) |
| 5. Pace the loop | An elapsed host clock governs iteration and termination. A late loop can alter which events get sampled. | [Recorder 348–358](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/scripts/lerobot_record.py#L348-L358) |
| 6. Save | The writer appends numeric values to lists. The episode is stacked, converted through Datasets and written to Parquet. | [Writer 202–269](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/datasets/dataset_writer.py#L202-L269), [stack 271–326](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/datasets/dataset_writer.py#L271-L326), [write 441–492](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/datasets/dataset_writer.py#L441-L492) |

The [August recorder](https://github.com/huggingface/lerobot/blob/4aaff99be4a1d81568c08c8f0296b41b40c99ec4/src/lerobot/scripts/lerobot_record.py#L287-L377) uses [CycleTimer](https://github.com/huggingface/lerobot/blob/4aaff99be4a1d81568c08c8f0296b41b40c99ec4/src/lerobot/utils/cycle_timer.py#L324-L436). The order and recorded action source above are shared in the tested branch. Other teleoperators, processors, camera paths or modifications require separate review.

## Which clock?

The [writer](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/datasets/dataset_writer.py#L223-L228) takes the current buffer length as the frame index and divides by nominal fps. [Timestamp storage](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/utils/constants.py#L81-L87) uses float32. [The no_stamp option](https://github.com/huggingface/lerobot/blob/7e241bd630a3719a56157a497ce5d08f244784f1/src/lerobot/configs/dataset.py#L74-L89) only affects naming. The frame timestamp is generated independently of the elapsed clock in the control loop. The index correlation below never reads a timestamp.

With a 15 s gate, 30 Hz nominal rate, no early exit and a fixed loop period of 1/30 s plus 200 microseconds, the last included iteration begins at 14.9894 s. The next would start at 15.02293 s. This yields 448 sequential rows with a nominal span of 447/30 = 14.9 s. An excess of 170 microseconds also yields 448 rows with exactly the same stored timestamp vector. This is a counterexample to inferring missed samples or command latency from a row count. Neither excess is a measured value.

## Synthetic controls

[experiment.py](experiment.py) reuses the [01F.2](../01f2-offline-trajectories/) quintic reference and correlation implementation. For each of 448 rows read the current value first, then submit an input. All scalars are dimensionless. The second input is a single step at index 224. Initial values and delay slots are zero. Update in binary64, then store the two streams separately in binary32. Use 423 action increments with indices 12 through 434 on every offset, from −12 to +12. Report all ties at seven significant digits for Pearson r between `Δaction[i]` and `Δstate[i+k]`. No padding of the scoring window, interpolation or shifting of recorded data.

| Synthetic condition | Construction | Smooth peak | Step peak | First changed state after step |
| --- | --- | ---: | ---: | ---: |
| Next read | Replace the internal value on submission | +1 | +1 | 225 |
| Input queue | Postpone update by two additional iterations | +3 | +3 | 227 |
| Observation queue | Update on submission, expose the reading two iterations later | +3 | +3 | 227 |
| Gradual | Update immediately by one third of the remaining difference | +3 | +1 | 225 |

[All 200 coefficients](synthetic.csv) · [Test cases](test_experiment.py)

Both queues produce identical stored arrays despite distinct internal states. The gradual system has impulse weights (1/3)(2/3)^(j−1) at positive lags j. The first weight occurs at one sample, the mean lag is three, and the peak depends on the input. This gain was chosen to illustrate the ambiguity. There is no estimate of a servo coefficient here.

## Reproduction

From the repository root, the default path uses only Python 3.9+ and the local studies.

```sh
python3 -I -B -S researches/01f3-acquisition-provenance/reproduce.py
```

Expect 16 tests and a synthetic-only result. The default checks the manifest and results table. To check upstream bytes and the call sequence, supply a clean local tree for either exact revision as a separate argument. The script does not check out code or use Git. File hashes cover only the paths in the manifest.

```sh
study=researches/01f3-acquisition-provenance
python3 -I -B -S "$study/reproduce.py" --revision tag_061 --source "$LEROBOT_061"
python3 -I -B -S "$study/reproduce.py" --revision aug_main --source "$LEROBOT_AUG"
```

For the optional integration run use a trusted environment. These runs used Python 3.12, Datasets 4.8.5, PyArrow 25.0.1 and NumPy 2.3.5. Pass the same two upstream trees separately. The optional code checks every selected digest before compiling any selected upstream function. It never imports LeRobot, a motor SDK or an installed project checkout.

```sh
python3 -I -B "$study/reproduce.py" --revision tag_061 --source "$LEROBOT_061" --parquet
python3 -I -B "$study/reproduce.py" --revision aug_main --source "$LEROBOT_AUG" --parquet
```

[roundtrip.py](roundtrip.py) runs the selected function bodies from each revision with decorators removed. Real upstream loop, single-arm read and send methods, frame conversion, validation, dataset delegation, buffer, stacking, Arrow conversion and Parquet writing are exercised. Fake buses supply alternating smooth and step channels. The clock adds a fixed synthetic sleep excess. Default processors are represented by pass-through functions. Device constructors, motor bus internals, calibration, plugin loading, metadata persistence, image handling, tensor support and episode statistics are outside this test.

Each revision produces five temporary Parquet files of 448 rows. Four use the table above. A fifth control changes the command by +8 in the synthetic robot processor and the return by another +16. The stored action still follows the earlier teleoperation value. Both revisions preserved all input frame indices, action vectors, observed vectors and nominal timestamps on readback. This rules out a fixed serialization shift in the tested path. It cannot certify a past installation.

## Evidence needed for physical attribution

Retain a binding to the actual imported source and configuration, per-cycle monotonic intervals for both reads and command submission, the command before and after each transformation, a per-target receipt or independent indication of application, and clock-qualified observations. A common time axis needs its own validation. A correlation maximum alone does not justify shifting training labels, subtracting a fixed latency or selecting a policy.

Source credits go to the LeRobot contributors. The source selection references the two public upstream trees without redistributing them. ChatGPT assisted with source review, synthetic implementation, numerical checks and writing.
