# Which SO-101 evidence can we recover without contacting the robot?

[Research index](../) · **VLA-POLICIES-01F.1** · 18 December 2026 · [Guida in italiano](operator.it.md)

**SO-101 Local Evidence Recovery & Non-Actuating Laboratory Audit**

The starting point is the [01F pilot](../01f-pilot-readiness/). Can we recover the evidence needed to plan a matched comparison of ACT and synchronous SmolVLA from existing files alone? The answer depends on what each file can establish. An archived hash can identify a matching copy. It cannot verify the state of a motor, the timing of a camera or the independence of sessions.

**Current disposition.** The offline checks are reproducible. The [OpenRGD evidence register](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) still marks SO101-X103 as unmeasured. The public record describes a local episode of 448 samples without video. This note contains zero new trials. The 14 pilot inputs and four confirmation inputs in [01F](../01f-pilot-readiness/readiness.csv) remain open. No current host, calibration, physical preflight or policy choice is certified here.

## Two separate checks

- [archive.py](archive.py) verifies the relationships among supplied archive members, manifests, profile payloads and references. Historical evidence is evaluated separately from the machine that might hold current files.
- [audit.py](audit.py) inventories a bounded set of paths under a Linux home directory or a copy mounted for inspection. It can compare files to locally supplied historical digests. The public edition deliberately contains **no private reference values**.

Public files include the method, synthetic examples and tests. The lab's source material, file locations, digests and individual findings stay in the local evidence record. Do not copy the default output or a private edition of the reader into the public repository without review.

## Decisions supported by the evidence

| Question | What the reader can check | What remains for the lab |
| --- | --- | --- |
| Do we have the original calibration? | Structure of the two six-joint JSON files. Byte equality with an explicitly provided prior reference when available. | Identity of the physical units, provenance of the reference and current calibration correspondence. |
| Is the software the same? | Literal project versions, available Git revision pointers and selected source bytes. | Installed environment, working-tree changes outside the selected files, actual imported code and conditions of the run. |
| Is the recording present? | Counts claimed in metadata, state/action feature names and the existence of nonempty data, episode and video files. | Recoverable samples, correct episode offsets, matching content, timestamps, synchronization, visibility and held-out selection. |
| Can both policies be evaluated? | Existence of a training configuration and adjacent weight file for an ACT or SmolVLA candidate. | Weight identity and integrity, exact training recipe, data split, synchronous execution and evaluation compatibility. |
| Does an earlier observation still apply? | An exact copy can be recognized by digest. Historical mismatch markers can be counted. | The original capture's authenticity, subsequent remediation and current condition. A newer filename alone proves none of these. |
| Is the comparison ready? | [01F's inventory](../01f-pilot-readiness/inventory.py) remains the sole trial CSV reader for this series. | Assignment, resets, actual motion, outcomes, aborts, supervision, resources and all remaining protocol decisions. |

An archive containing only a description of a robot can have a perfectly consistent file manifest and an uninitialized instance calibration. An identical version label can also cover different source files. Compare contents in addition to strings and preserve both versions when they differ.

## Run the Linux inventory

From this directory, the following commands use Python 3.9+ with its standard library. The reader needs Linux file-descriptor support. It does not import LeRobot, activate an environment, use Git commands, open robot interfaces, follow artifact URLs, load model weights or contact the network. It writes its result to standard output only. Use an ordinary account with the robot offline. For strict preservation of access times, inspect a read-only snapshot.

```sh
python3 -I -B -S audit.py
python3 -I -B -S audit.py --home /absolute/path/to/home-snapshot --work robotics
```

The public reader looks under `robotics` and `.cache/huggingface/lerobot` relative to the selected home. Use `--work` to identify a different parent of the repositories, and `--cache` for a different LeRobot data root. Both overrides are relative. Select an existing root of the correct scope. This is a targeted reader, not a search across personal storage. It ignores shell overrides for the data root.

| Relative to | Selected material |
| --- | --- |
| LeRobot data root | `calibration/robots/so_follower/openrgd_follower.json`, `calibration/teleoperators/so_leader/openrgd_leader.json` and `openrgd/so101-smoke` |
| Workspace | `datasets/openrgd/so101-smoke`, `datasets/so101-smoke`, the `lerobot` and `rgd-lerobot` source trees and `reports/prearm` for follower JSON records |
| Each source tree | Local HEAD or one branch reference, a literal version in the project table and three selected source files per package |
| LeRobot repository | `outputs/train/<run>/checkpoints/<number-or-last>/pretrained_model` for a configuration and nonempty `model.safetensors` |
| Each selected dataset | `meta/info.json`, data and episode-index Parquet files and video candidates in conventional subdirectories |

The optional `--private` mode adds relative paths, Git revisions and digests for files read in full. Keep that output local. It does not hash large datasets or weight files. For an explicitly selected regular file, [01F](../01f-pilot-readiness/protocol.md#local-inventory) supplies the existing full-file digest command.

### Interpreting the receipt

- `not_seen` means missing at this location during inspection. `unreadable`, `malformed`, `symlink_skipped` and size or inspection limits are distinct conditions. An empty count cannot establish absence outside the selected scope.
- `shape_ok` checks the expected joint names, integer fields, distinct IDs 1–6, increasing stored limits and the expected follower ID order. It does not evaluate safe movement, physical identity or the correctness of the offsets.
- `match` and `different` refer to exact bytes against a reference supplied to the reader. Without a reference the reader reports only presence or shape. A different digest warrants investigation, including possible serialization changes.
- `reported_counts_match` compares two metadata fields with the historical one-episode, 448-sample report. The reader does not decode Parquet or video. Directory layouts, formats and caches outside those listed above may require separate inspection.
- `pilot_ready`, `hardware_access` and `hardware_authorized` remain false. The tool cannot grant authority or clear a previous discrepancy. No result authorizes a retry, a software change or movement.

The Linux reader uses no-follow path traversal and checks the file type on a pinned descriptor before reading any file contents. It skips symbolic links, including a linked `last` checkpoint, and reads only regular file contents through its own descriptor. It limits reads to 2 MiB per metadata or source file, 600 entries per directory, 100 directories per bounded file search and 1,200 inspections overall. Ordinary file access can affect access times. Use a trusted local filesystem. The reader is not a forensic imaging tool and does not establish a globally atomic snapshot.

## Historical consistency checks

The [archive functions](archive.py) take supplied bytes and dictionaries. No personal paths or archive discovery are required. The archive reader treats ZIP files as data, rejects ambiguous paths, links and duplicates, and never extracts or executes members. It limits compressed input to 16 MiB, total uncompressed bytes to 32 MiB and entries to 1,000 per ZIP. Nested archives are outside the check.

1. Check exact member sets and SHA-256 digests where a manifest exists. Without a trusted external signature this is an integrity check only.
2. For the supported robot description bundle, compute the producer's tree digest. Sort relative paths component by component. Append each UTF-8 path, a zero byte, its lower-case hexadecimal file SHA-256 and LF. Compare the digest and named source references.
3. For the supported profile revisions, serialize JSON with sorted keys, compact separators and ASCII escaping. Omit the self-digest when checking that digest. Compare the complete canonical payload separately against the downstream reference.
4. For a projection omit `projection_id`, `projection_payload_sha256` and `projection_commitment_scope` when recomputing its commitment. Require both the ID and the payload digest in the two downstream references to match. Do not substitute an earlier projection just because the robot label is the same.
5. The final observation references the projection. This relationship does not authenticate its contents or attest the state of the physical robot. Keep conflicts, missing evidence and checks that were never performed visible.

These conventions are specific to those producer formats. Verify the serialization and scope against the source revision before applying them to another export. [test_recovery.py](test_recovery.py) provides an end-to-end constructed example with deliberately corrupted variants.

## Reproduce the public checks

Run the following command from this folder on Linux in a checkout with the preceding studies.

```sh
python3 -B reproduce.py
```

Expect 19 tests, a check of the [01F source revision](https://github.com/OpenRGD/vlapolicies.org/tree/2dfd43af0d600987981c0b04da988781290e548a/researches/01f-pilot-readiness) and an explicit fixture-only result. The tests use temporary directories, fake metadata, inert weight placeholders and synthetic commitments. They cover altered bytes, swapped IDs, partial datasets, a dotted camera directory, unsafe archive names, symbolic links, a FIFO, redaction and unchanged input bytes. They do not inspect a real home. Add `--upstream /path/to/openrgd.org` to repeat 01F's five-file verification against the [pinned source](https://github.com/OpenRGD/openrgd.org/tree/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc).

## Sources and limits

- [OpenRGD SO-101 lab](https://openrgd.org/research/so101-embodiment-lab) and [matched comparison](https://openrgd.org/lerobot/so101-evaluation) distinguish operator observations from policy measurements.
- [LeRobotDataset v3, file structure](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) and [LeRobot training and evaluation](https://huggingface.co/docs/lerobot/il_robots) inform candidate locations. These are upstream conventions consulted on 18 December 2026. A specific installed revision cannot be inferred from documentation.
- [01F operator sheet](../01f-pilot-readiness/operator.it.md) and [01E independent review](../01e-adaptive-design/reviewer.md) retain their original scope. ChatGPT assisted with research, implementation and testing. This is an internal audit method.

[Previous study · Pilot design and readiness](../01f-pilot-readiness/)
