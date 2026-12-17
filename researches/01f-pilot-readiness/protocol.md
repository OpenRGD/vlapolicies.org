# Feasibility protocol for SO101-X103

[01F findings](README.md) · [Italian field sheet](operator.it.md) · 18 December 2026 · Proposal for review

## Decision and scope

Can the laboratory run the same object-transfer comparison across four fixed starts, preserve the paired evidence and account for time and interruptions? The primary pilot outputs are record completeness, matching quality and resource use. This document proposes how to decide whether to prepare a larger study. No deployment, training run, autonomous action, physical authorization or public benchmark follows from it.

The [01C protocol](../01c-experimental-design/protocol.md) remains the basis for assignment and outcome definitions. [01D](../01d-experimental-efficiency/review.md) supplies the initial time model. [01E](../01e-adaptive-design/review.md) explains why repeated success checks need additional assumptions. Its [independent review](../01e-adaptive-design/reviewer.md) remains open. Use a fixed descriptive pilot only. Any subsequent comparison requires a new decision on the independent unit, design, budget and statistical rule. ChatGPT assisted with research, calculations, software and writing.

## Evidence available on 18 December 2026

The public record and protocol were checked against [OpenRGD/openrgd.org at 6d8ad97](https://github.com/OpenRGD/openrgd.org/tree/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc). The source documents report an update on 16 October 2026. A missing public record does not establish that a local file does not exist. Look for existing evidence before commissioning new collection.

| Source and level | What it establishes | What remains to be demonstrated |
| --- | --- | --- |
| [Laboratory evidence, observations and platform](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) | Operator reports of commissioning, a recording and replay on 30 August, and a teleoperation retest on 16 September. The recording was one episode with 448 samples in a reported 15-second window and no video. | Current identity and calibration, original data and checksums, synchronized images, task-specific control traces and current supervision. The recording window cannot define the task deadline or establish effective frame rate. |
| [SO101-X100 through X103](https://openrgd.org/research/so101-embodiment-lab) | X100 needs archived evidence. X101 concerns the data card and X102 timing. X103 is the matched policy study. | Recover the relevant artifacts for this comparison. The four entries have distinct research questions. Completion of a separate project is not assumed. |
| [OPENRGD-SO101-EVAL-V1](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json) | Defines the task, preflight topics, conditions, 25 trial columns, 12 failure codes, timestamps and publication requirements. | The task is proposed, its time limit is null and both checkpoints remain to be identified. |
| [VLA-X109 and VLA-J205](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/docs/editorial/VLA_AUTHORITY_BACKLOG.md) | The comparison requires the same hardware, data, task and evaluation. | Collect project-specific evidence. Do not mix in teleoperation scores, the asynchronous arm of X104 or cross-paper results. |
| [Canonical SO-101 causal example](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/examples/so101-causal-flow.json) | Separates a proposal, a decision and the resulting observation. | An example does not document motion, a completed transfer or the safety of a physical setup. |

The upstream [validator](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/scripts/validate-so101-evidence.mjs) passed on the pinned public inputs. It checks separation of operator reports from unmeasured experiments. It cannot certify hardware. The [01F plan](plan.json) pins those inputs, the template implementation and source files from [the previous study revision](https://github.com/OpenRGD/vlapolicies.org/tree/2ddd1917ee8f1308c84545313e66d3adac8f511f/researches).

## Design proposed for review

1. **Fix the comparison.** Use the same SO-101 follower, calibration, physical setup, object, target, instruction and synchronized views for the ACT baseline and synchronous SmolVLA. Identify the exact task-specific checkpoints, training recipes, exposure to demonstrations, runtime revisions, feature mappings, units, action chunks and rates. Document unavoidable differences. Preserve an evaluation split independent of training, tuning and pilot adaptations.
2. **Define the matched starts.** C1 and C2 are central, L1 and L2 lateral. The labels carry no coordinates. Before a physical attempt specify a reference frame, coordinates, tolerances, start and target images, object geometry and mass, visibility, reset acceptance procedure and measurement window. Report confounders such as depth or occlusion that differ between positions.
3. **Order the attempts.** Each session contains four adjacent pairs. [01C's schedule](../01c-experimental-design/paired.py) independently chooses which policy goes first at the first named pose of each region, reverses that order at the other pose and shuffles the four pairs. Each policy starts one pair per region per session. The [illustration](order.csv) uses the original seed 170126 and mock IDs. It has no outcome fields. Freeze the actual seed, algorithm, dated assignment map, run and trial identities and digest before outcomes. Never choose the cheapest order after looking at alternatives.
4. **Preserve the independent unit.** Record session boundaries, day, operator, charging or service intervals, software state, shared setup, interventions and persistent drift. Prefer one planned session per distinct laboratory day if feasible to expose day-to-day variation. This is a planning choice. Five calendar dates alone cannot prove independence. Sessions on the same day share a possible source of dependence. Retain the grouping and redesign confirmation if necessary.
5. **Observe both members.** The upstream task is complete release inside the designated target before the approved deadline without intervention or safety abort. Use a verified reset before each attempt. A known non-start, unsuccessful transfer, timeout, intervention or abort is a failure. Movement is a separate observation based on an agreed sensor criterion. Dispatch alone cannot establish motion. Record unknowns, recovery and disagreements. Blind adjudication to the policy where feasible.

The upstream minimum of 20 per condition yields five sessions with four attempts per policy in each. There are ten pairs per region, five pairs per pose and at most five independent session units under that interpretation. These are targets for the proposed schedule. Stopping early for safety or feasibility can leave it incomplete. There is no adaptive extension or stopping on favorable results.

### What gets measured

| Quantity | Denominator or unit | Required interpretation |
| --- | --- | --- |
| Slot accounting | All 40 planned slots and 20 per policy | Partition each into recorded execution, executed with record lost, confirmed unexecuted or execution unverified. Break out unknown outcomes among recorded executions. Never silently turn a missing row into a zero. |
| Valid pairs | 20 planned pairs, ten per region, five per pose | Both assignments tied to their plan with verified resets, order and adjudicable outcomes. A reset mismatch invalidates that comparison while leaving individual observations visible. |
| Failure pattern | Per condition, pose and session | Preserve every failure code and count aborts and non-starts separately. For valid pairs report both succeed, ACT only, SmolVLA only and both fail. Discordance is the two one-sided cells divided by valid pairs, accompanied by the number of unclassified pairs. |
| Recording quality | Required references per executed trial | Check artifact availability and matching digest, calibration and view identity, evidence of movement and clock alignment. Show absent and unverifiable values explicitly. |
| Time | Per session, attempt, reset and changeover | Measure setup, active attempt, reset, incremental change, off-bench review and incident time with start and end events. Use one clock domain per elapsed interval. State overlaps. Report totals, ranges and counts of usable traces. |
| Runtime timing | Per trace and machine | Use the [eight original timestamps](https://openrgd.org/lerobot/so101-inference-latency). Keep monotonic nanoseconds and a UTC anchor separate. Compare across machines only with documented alignment. Report p50, p95 and outliers where measured. A median of trial p95 values is not a pooled p95. |
| Choice of policy | Withheld for the whole feasibility study | Use the data to amend the protocol. Retain every deviation. Never pool this pilot with a later confirmation or retrofit an early-success rule. |

A small pilot can miss common recording problems. As an illustration, suppose the event is at least one lost record in an independent session and each session has the same risk p. If zero of five sessions have the event, solve `(1−p)^5 = 0.05`. The exact one-sided 95% upper limit is **45.07%**. Treating 40 correlated slots as independent would answer a different question about a different unit. No such observations were made here. See [the binomial calculation, one-sided intervals](https://si.biostat.washington.edu/sites/default/files/modules/2.1.BinomialDistribution.pdf#page=13).

### Interruptions and missing evidence

The lab's approved safeguards and the responsible supervisor govern any physical activity. The upstream preflight covers identification, workspace, supply, stop procedure, calibration, cameras, clocks, software and abort criteria. A failed or uncertain safety check precludes continuation. Record an interruption, preserve the evidence and defer any resumption to the local review process. Never replace a failure to restore balance.

The [five offline checks](rehearsal.csv) start from [01C's synthetic fixture](../01c-experimental-design/synthetic.csv). [pilot.py](pilot.py) calls its original schedule and analysis and separates missing records from unexecuted slots using the known construction of each case. The intact fixture includes two coded aborts. It tests accounting and says nothing about authorization to resume after either event.

| Constructed case | Recorded | Lost after execution | Unexecuted | Known failures | Pairs usable from the fixture |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full 01C illustration | 40 | 0 | 0 | 16 | 20 |
| Terminate at the first operator abort | 27 | 0 | 13 | 11 | 13 |
| Remove record 8 with execution known | 39 | 1 | 0 | 15 | 19 |
| Mark the first outcome unknown | 40 | 0 | 0 | 16 | 19 |
| Mark the first reset unverified | 40 | 0 | 0 | 16 | 19 |

Assignment 27 is the first member of a pair. It remains a recorded failure. The following 13 assignments are unexecuted in the truncation exercise. The lost-record scenario instead needs independent evidence of execution. A CSV gap alone cannot distinguish the two. The pair counts here use the fixture's guaranteed assignment and reset labels. A hardware dataset requires actual evidence of both.

## Time and resource model

Let s be setup per session, t one attempt including reset, c the additional non-overlapping cost of switching policy, r off-bench review per session, and K the number of changes within sessions. Charge initial activation to setup. Under a single person's sequential work the minutes are

```text
bench  = 5s + 40t + Kc
review = 5r
total  = bench + review.
```

With the [illustrative inputs](plan.json), the bench minutes by session are 42, 41, 42, 41 and 42. Each minute added to t costs 40 minutes overall, each minute added to c costs 28 minutes for this order, and each minute added to s or r costs five. If transitions are already included in t, set c to zero. If an operator and a reviewer work in parallel, budget their time separately. An hourly rate times total minutes divided by 60 is an illustrative one-person labor amount. It omits training, device costs, storage, repeated setup after a fault and unplanned review. A three-minute slot is not a proposed success deadline.

### Exact variation across orders

The [calculation](pilot.py) enumerates all 4! permutations of the poses and both choices of first policy in each region. That gives 96 equally weighted schedules per session under the ideal randomization design. Each pair requires one switch. At the three pair boundaries a further switch occurs if adjacent pairs start with the same policy. With two pairs starting with each policy, there are 32 arrangements each with four, five and six switches. The mean is five.

Convolving the counts across five independent randomizations covers 96⁵ = 8,153,726,976 possible orders. This independence concerns the random draws of order only. It implies nothing about independence of robot performance. The [distribution](budget.csv) uses exact integer counts. The assumed minutes give `total = 205 + K`. A strict overrun at 230 minutes occurs for K greater than 25, with probability 96/243 = 32/81. A limit of 233 minutes accommodates 237/243 orders, including the actual illustration. A limit of 235 covers every order under the assumed times. These ranges exclude uncertainty about the durations themselves.

The [order table](order.csv) has one line per pair. Its change count includes the change within the pair and any change since the preceding pair in the same session. The budget table reports change count, number of schedules, denominator, minutes and a strict overrun indicator. The rehearsal table counts records and matched coverage. Recorded non-starts and aborts are subsets of failures in these examples and must not be added again.

## Local inventory

The existing [template route](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/app/research/so101-embodiment-lab/trial-template.csv/route.ts) emits the 25 protocol column names in order with a final LF. [Download the original header](https://openrgd.org/research/so101-embodiment-lab/trial-template.csv) or inspect the pinned specification. No new trial database or parallel logging contract is proposed.

The 01C illustration shares eleven fields with the official template. Its extra labels are origin, pair, pose, order, reset and movement. For any future pilot, reconcile the official key `run_id, condition_id, trial_id` against the predeclared assignment map, reset records and motion traces. Preserve actual acquisition order. Check available run metadata before adding a mapping. The template's region field alone cannot establish the exact pose. A row is not a session and a run ID is not proof of independence.

From this directory, the following optional commands read explicitly selected regular files locally. The first takes a copy of a single X103 export. The second computes a digest for comparison with a trusted reference.

```sh
python3 -B inventory.py --trials /local/path/to/x103.csv
python3 -B inventory.py --sha256 /local/path/to/one-artifact
```

- The inventory accepts an ordered UTF-8 header with optional BOM. It checks parsed column names against the pinned normalized header digest. The optional upstream check uses the original protocol to test that digest. The reader rejects ragged records, blank or duplicate composite keys, a different protocol version or task, other conditions and labels outside the proposed central and lateral regions.
- For this pilot, use `center` and `lateral` in the region field and `1/0` or `true/false` for success and abort. A blank or `?` flags an unknown. These are local interpretation conventions. The upstream template defines the fields. Document any necessary mapping on a copy before review.
- The output contains aggregate counts and flags. Per-row flags can overlap. Version variation counts affected fields, separately by condition for checkpoint identity. The optional balance diagnostic assumes one run per proposed session. It cannot recover missing slots or the actual pairing from the CSV.
- Inspect aborts even when there are no flags. Exit status zero means the inventory could be computed. It does not establish that a task was executed, a reset passed, the time series were aligned, a checkpoint was appropriate or a digest matched. The program never opens the referenced artifacts automatically and never transmits or saves trial data.
- The reader has no robot, network or database client. The digest utility hashes the bytes supplied. Keep raw records, sensitive logs and configuration files in their approved storage. Publish only reviewed, shareable evidence under the upstream publication criteria.

## Progression after the pilot

The [readiness table](readiness.csv) assigns each original 01C input to one review stage and suggests a responsible role. The roles do not indicate appointments. Fourteen pilot entries and four later entries remain open. The pilot also needs an explicit available time allowance and an acquisition plan for day effects. The four confirmation decisions concern the final independence argument, workload, useful difference and precision with resources.

| Disposition | Proposed criterion and next action |
| --- | --- |
| Hold before collection | Any unresolved pilot input, unavailable oversight or missing local clearance. Recover existing evidence first. |
| Interrupt and review | Stop condition, intervention needing review, identity or calibration discrepancy, or loss of the ability to verify safe operation. Preserve all records and refer the situation to the lab. |
| Revise and rehearse | Unreconciled slot, missing or unverifiable pair, unverified reset, broken timing evidence, version drift, contamination, unresolved incident or observed resource overrun. Identify the cause, version the remedy and rehearse again. Keep the original account intact. |
| Prepare a confirmatory design review | All 40 slots reconciled, 20 matched and adjudicable pairs with verified resets and provenance, interpretable required traces, incidents resolved and measured use within the agreed allowance. Report dependence and resource limits. Advance only to review of a separately designed study. |

These are proposed completeness criteria for a small engineering rehearsal. They do not require perfect task performance. A pair with a known failure can be informative. Decisions on readiness are human judgments. No proportion of successes, checklist count or output of a script can authorize physical activity.

## Supporting references

- [OpenRGD evaluation and reporting requirements](https://openrgd.org/lerobot/so101-evaluation) and [dataset provenance](https://openrgd.org/lerobot/so101-dataset) describe the public evidence boundary.
- [LeRobotDataset v3](https://huggingface.co/docs/lerobot/lerobot-dataset-v3), [ACT](https://huggingface.co/docs/lerobot/act) and [SmolVLA](https://huggingface.co/docs/lerobot/smolvla) inform the checks on episode metadata, task-specific checkpoints and input feature mapping. The installed software revision remains unknown.
- [Eldridge et al., CONSORT extension for pilot and feasibility trials, items 6c and 22a](https://www.bmj.com/content/355/bmj.i5239) motivate stating progression criteria and proposed amendments. This borrows a reporting principle from another field. The article does not validate this robotics protocol or set its sample size.

Public references were consulted on 18 December 2026. Git links above identify the versions examined.
