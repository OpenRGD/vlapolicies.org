# Can the SO-101 lab run a matched ACT and SmolVLA pilot?

[Research index](../) · **VLA-POLICIES-01F** · 18 December 2026 · [Quaderno in italiano](#quaderno-in-italiano)

**Real-World Feasibility, Pilot Design & Experimental Readiness**

**Ready for an offline rehearsal. Physical readiness remains unverified.** OpenRGD has an evaluation protocol, a trial template and operator reports of teleoperation, recording and replay. The public evidence for [SO101-X103](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) contains no verified ACT versus SmolVLA trials. This study adds zero physical observations.

The next useful question is whether the same start can be recreated, recorded and reviewed for both policies within a realistic time allowance. We propose **five sessions, 20 matched pairs and 40 individual assignments** for feasibility. Each policy gets 20 assignments, the operational minimum in the [OpenRGD protocol](https://openrgd.org/lerobot/so101-evaluation). The pilot cannot select a winning policy. Keep it separate from a later confirmatory sample.

[Protocol and evidence review](protocol.md) · [Scheda operativa in italiano](operator.it.md) · [Readiness checklist](readiness.csv) · [Illustrative order](order.csv) · [Time distribution](budget.csv) · [Rehearsal cases](rehearsal.csv)

## What would the schedule cost?

Reusing the [01C assignment algorithm](../01c-experimental-design/paired.py) reveals a cost that a simple count of attempts can hide. The example changes policy 28 times within the sessions. The first activation of each session belongs to setup. The only changeover cost to add is time that does not overlap setup, reset or the attempt itself.

| Item | Illustrative input | Minutes |
| --- | ---: | ---: |
| Setup | 5 × 12 min | 60 |
| Attempts including resets | 40 × 3 min | 120 |
| Extra policy changeovers | 28 × 1 min | 28 |
| **Bench occupancy** | | **208** |
| Review away from the bench | 5 × 5 min | 25 |
| **One person's total** | | **233** |

The 12- and 3-minute values come from the [01D cost illustration](../01d-experimental-efficiency/review.md). The extra minute per change and five minutes of review are new examples. No durations, hourly rates, task deadline or funding have been measured or approved. Training, equipment preparation outside sessions and incident recovery are separate.

Under the randomization design, the number of changes can vary from 20 to 30. At these example times that means **225 to 235 minutes**. An allowance equal to the expected 230 minutes would be exceeded by 32/81 of possible orders, about 39.5%. Once the order is fixed, the remaining uncertainty concerns actual durations. The [calculation](protocol.md#time-and-resource-model) distinguishes the two.

## What must be recovered first?

The [18 unresolved inputs from 01C](../01c-experimental-design/design.json) are still open. We propose reviewing 14 before any physical pilot and reserving four additional decisions for confirmation. These counts describe the checklist, not a measured readiness score.

1. Reconcile existing robot, calibration, camera and software records with the laboratory. The reported 448-sample episode had no video. It cannot establish synchronized policy inputs.
2. Locate a traceable dataset split, ACT and synchronous SmolVLA checkpoints, their feature mappings and timing records. Verify that held-out starts are genuinely separate from training and tuning.
3. Agree on geometry, reset evidence, timing, outcome adjudication, interruption and recovery rules. Obtain a supervised, session-specific review from the responsible laboratory before any physical activity.
4. Rehearse the assignment and record reconciliation offline. A simulated interruption at assignment 27 leaves 27 records, 13 complete pairs and 13 unexecuted slots. Keeping all three counts prevents an interrupted study from looking complete.

The [independent review of 01E](../01e-adaptive-design/reviewer.md) remains open. This proposal uses no adaptive stopping for success. Protocol and safety interruptions take precedence over the planned count. No part of this package authorizes actuation.

## Reproduce

From this directory in a checkout containing 01C through 01F, use Python 3.9+ with only the standard library.

```sh
python3 -B reproduce.py
```

Expect 18 tests, 20 planned pairs, 11 change-count bins, five rehearsal cases, 18 open inputs and a notebook data match. To verify the original protocol, public evidence, template source, editorial link and validator against a local checkout of [OpenRGD/openrgd.org at 6d8ad97](https://github.com/OpenRGD/openrgd.org/tree/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc), add the path to its root.

```sh
python3 -B reproduce.py --upstream /path/to/openrgd.org
```

The optional [read-only inventory](inventory.py) checks a local copy of the upstream CSV or computes the SHA-256 digest of one selected file. Read [its limits](protocol.md#local-inventory) before interpreting the output. The public repository contains no real trial exports, identifiers from a new session or robot commands.

## Quaderno in italiano

Scarica [report.it.html](report.it.html) con **Download raw file** e aprilo nel browser. Puoi cambiare i tempi e la tariffa, consultare le cinque sessioni e confrontare i casi di registrazione incompleta. Il quaderno funziona offline. La [scheda operativa](operator.it.md) indica cosa cercare nei materiali esistenti prima di pianificare il banco.

[Previous study · Methodology review and adaptive design](../01e-adaptive-design/)
