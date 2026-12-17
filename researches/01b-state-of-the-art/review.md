# State of the art and research gap

[01B · Findings and calculations](README.md) · [Annotated register](sources.csv) · Search cutoff 17 December 2026

## What the evidence changes

**A study of position alone would repeat existing work.** Kress-Gazit and colleagues showed how uneven initial conditions distort comparisons. The SmolVLA team tested familiar and novel locations. Cowling repeated ten layouts. UT Dallas used a physical reference scene for each reset. Liao and colleagues went further and sampled a space that includes 121 object positions. These are precedents for our design, even where the robot differs. See H01–H04, M01 and M04 below.

**Reversal is a stronger claim than sensitivity.** Ide and colleagues explicitly study the change in a pairwise margin under a change in conditions. The sign of a margin may stay the same. Their analysis also shows that repeating variants of a base task can affect inference. RoboColosseum gives a physical example of rankings changing across adaptation tracks. Transferring a ranking to another robot, task mix or execution loop requires separate evidence. See D01, H08, D05 and X01.

**Choosing a policy has a cost when the estimate is wrong.** Khosravi and colleagues applied DRIVE to recorded ArmnetBench data. Their rule picked a top-scoring policy across twelve tasks, yet only one task met their bound at a ten-point tolerance and error level 0.1. This is a result under their assumptions and scoring, including a task with no successful trial. It does not set a margin for our robot. The same paper tests a switch on a physical SO-101. Its main bound assumes independent trials with stable success rates, and the authors also discuss session drift. Reusing the bound on repeated, matched poses would require a justification. See M08, §5.1 and §5.4.1.

## What is still missing

We did not find a result in the reviewed material that settles the following decision for the existing OpenRGD transfer task. **For a fixed ACT and synchronous SmolVLA pair, which shares of lateral starts support choosing either configuration by a useful margin when all assigned attempts count?** This is a local evidence gap. It makes no claim to a new statistical method or a first in robotics.

| Candidate contribution | Closest precedents | Decision |
| --- | --- | --- |
| Another overall SO-101 ranking | H04–H08 | Use existing comparisons. Avoid combining incompatible scoring rules. |
| A spatial performance map | H01–H04, M01, M04 | Use the map to check matching and visibility. A map alone cannot answer the choice question. |
| A new best-policy or stopping algorithm | M05, M07, M08 | Defer. The immediate need is a fixed analysis of matched attempts. |
| A workload-dependent decision with a documented denominator | H02, H04, M02–M03, M06, M08, D01–D02 | Prioritize a reproducibility test. Include a result of insufficient evidence and retain the same endpoints if no crossover occurs. |

### Data needed to answer it

The public [protocol](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/protocol.v1.json) already specifies the task, regional label, matching, outcome fields, run and trial IDs, recording hashes, timing and aborts. The [evidence register](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json) identifies SO101-X103. The [OpenRGD VLA plan](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/docs/editorial/VLA_AUTHORITY_BACKLOG.md) covers the same question in VLA-X109. Keep timing-mode comparison X104 separate.

The listed trial columns do not explicitly identify a pair or the first movement. Before any physical study, check whether a documented run convention and the existing traces already recover them. A small **offline mapping** keyed by run, condition and trial could associate each record with the planned pose, verified reset, session, order and partner. Require an observable definition of movement, a timing window and an explicit unknown state. A command timestamp cannot establish that the robot moved.

**Why preserve joint outcomes?** At N01 the published margins imply nine ACT and eight SmolVLA completions per twenty assigned attempts. Even if one could pair those margins, zero to eight joint successes would be compatible. The number of pairs with different outcomes could range from 1 to 17. The rate gap is identical in each case. We cannot infer a paired interval from the margins alone. These are hypothetical tables, not recovered pairs. See D02 for the broader issue.

### Priority for 01C

Prepare an offline analysis plan for independent review. Use labelled synthetic fixtures for ties, opposite signs, start failures, missing outcomes, repeated poses, session drift and mismatched resets. Check the coverage of the proposed simultaneous bounds for a fixed number of sessions and poses. Determine the budget from the desired precision and the attainable number of independent units. Keep the practical margin, plausible job mix, region boundaries and time limit explicitly undecided until supported. If the design cannot resolve the question, record that before commissioning trials.

## Search and selection

This is a targeted evidence map. A single research pass used web search, full-text arXiv search, references in 01A and citation chasing, including work cited by DRIVE. We reviewed publicly accessible English-language versions available by the cutoff. The years in the register reflect the versions or proceedings consulted. An arXiv entry identifies the version read and says nothing about subsequent peer review.

We retained primary reports that did at least one of the following.

- Compared policies in physical SO-101 manipulation or reconstructed the relevant conditions of those comparisons.
- Examined sampling, pairing, inference, stopping or the cost of choosing a policy.
- Tested how varying an evaluation condition, simulator, runtime or stage of execution changes interpretation.

We preferred tables and protocol sections over third-party summaries, collapsed versions of the same work, and excluded generic leaderboards, untraceable claims and model-only announcements. Core records have a specific locator. D03 uses the ICML proceedings abstract for the benchmark structure only. The sample is purposive and includes work before 2026. We did not record a complete search-engine hit flow, conduct a duplicate independent review or estimate prevalence. The references represent 24 documents, not 24 independent datasets. H03 reuses H02 trials and M08 replays H05 alongside separate experiments.

<details>
<summary>Representative queries entered during the search</summary>

| Channel | Query |
| --- | --- |
| Web | `"SO-101" SmolVLA ACT generalization object positions heatmap paired evaluation starting positions real robot 2026` |
| Web | `"SO-101" "ACT" "SmolVLA" placement paired "episodes" performance start rates December robotics 2026 arm manipulation policy comparison table position bins` |
| Web | `policy evaluation "weighting" benchmark "task distribution" robotics success rate robot manipulation ranking goal distributions policy selection deployment hierarchy ranking uncertainty` |
| Web | `active real-world factor-based evaluation generalist robot policies Liao initial positions comparison deployment distribution` |
| Web | `multi-task robot policies "active experiment selection" weighting distribution performance robot evaluation multi task benchmark policy ranking` |
| arXiv full text | `"SmolVLA" "ACT" SO-101 evaluation across object placements starting positions real robot paired` |
| arXiv full text | `sensitivity weighting tasks policy rank reversals manipulation benchmarks distribution shift initial positions VLA` |
| arXiv full text | `paired policy comparison practical equivalence intervals robotic manipulation VLA positioning generalization` |

</details>

Additional leads outside the 24 records include [Sketch](https://arxiv.org/abs/2612.21161) on isolating grasping, [RouterVLA](https://arxiv.org/abs/2606.27355) on routing between experts and [the SO-101 lighting dataset](https://huggingface.co/datasets/fysical/so101-lighting-autoexposure). We did not verify enough of the associated full papers for inclusion. No numeric extraction depends on them.

## Reading the data

[observations.csv](observations.csv) stores two policy values per row. The columns `source` and `table` map to the register below. Blank fields mean that no denominator or movement count was used for that row. A zero is an observed value, never a placeholder.

| Source and axis | Value and denominator | Reconstruction |
| --- | --- | --- |
| H01 · novelty | Percentages as reported | No trial counts inferred. |
| H02 · layout | Number completed per nominal layout | `n_each` is the common design count reconstructed for SmolVLA. Its reported denominators go in `smolvla_started`. ACT started in every attempt. |
| H02 · budget | Number completed per demonstration budget | Same attempts grouped differently. Never add these to the layout rows. |
| H04 · task | Reported mean as a proportion, rounded to two decimals | For each policy find all integer numerators out of 15 compatible with that mean. Proceed only if there is exactly one. |

For a common mix, average each policy’s **per-layout** completion rate with the same weights. Conditioning on movement also changes the composition of the retained layouts. Pooling starts gives SmolVLA 52.83%. Giving each layout equal weight after conditioning gives 53.83%. Neither percentage estimates completion per assigned attempt.

The [script](reproduce.py) performs arithmetic and consistency checks. It cannot verify labels, actual physical resets or trial independence. The analysis used aggregate data, without original video inspection. ChatGPT assisted with source retrieval, extraction, calculations, coding and writing. Independent validation remains open.

## Evidence map

The groups below describe the role each paper plays in the review. Some works span multiple groups. The [source register](sources.csv) also gives author groups, versions and exact locations in each source.

### SO-101 and related physical comparisons

| Source | Relevant evidence | Limit for our question |
| --- | --- | --- |
| [H01 · SmolVLA](https://arxiv.org/abs/2506.01844v1) | Scores for ACT and SmolVLA in two placement regimes for a brick transfer. | Novelty relative to the training set does not identify a lateral region. Table 4 gives percentages without matched outcome cells. |
| [H02 · From 12 to 200 Demonstrations](https://arxiv.org/abs/2610.37170v1) | Ten common layouts for the main comparison. Start failures and completed tasks can be separated. | Budget pooling, stage-specific dates, possible layout slips and start-conditioned denominators constrain placement claims. |
| [H03 · Does Validation Loss Predict Real-Robot Success?](https://arxiv.org/abs/2611.00283v1) | Recovers positions from the camera and relates outcomes to distance from training examples. Reuses H02 episodes. | Camera visibility and training coverage vary together. This is a linked analysis of the same campaign. |
| [H04 · VLA-REPLICA](https://arxiv.org/abs/2605.20774v2) | Reference images for 90 scenes, three rounds per policy and a second physical setup. ACT and SmolVLA share the benchmark. | The reported spread is across rounds. A task mean does not give the paired scene outcomes or a regional contrast. |
| [H05 · ArmnetBench v0.1](https://arxiv.org/abs/2607.24481v1) | Seven methods across twelve single-arm and bimanual tasks. Strict and more permissive scoring coexist. | Initial conditions are sampled independently and stop times vary. Equal sample counts cannot establish pairing. |
| [H06 · SO-101 failure and recovery analysis](https://arxiv.org/abs/2606.08881v2) | Task-specific adaptation and twenty hardware attempts in each model–task cell. Includes ACT and SmolVLA. | Independent trials and aggregate task totals leave within-pose outcomes unobserved in these tables. |
| [H07 · SO-101 Bench](https://arxiv.org/abs/2610.36420v1) | Projects simulated layouts into an overhead view for a 45-layout physical comparison with five systems. | Rank agreement on these layouts coexists with different absolute rates and wall-clock costs. |
| [H08 · RoboColosseum](https://arxiv.org/abs/2611.02497v1) | Blinded local comparisons in the open track and a separate adaptation track across robot platforms. | A cross-track change can include task, robot and training differences. It cannot isolate initial pose. |

### Experimental design and policy choice

| Source | Relevant evidence | Limit for our question |
| --- | --- | --- |
| [M01 · Robot Learning as an Empirical Science](https://arxiv.org/abs/2409.09491v2) | Shows how unequal sampling of initial conditions can change a comparison. Recommends matched starts and blinded interleaving. | This establishes design precedent. The appropriate scene distribution still depends on the application. |
| [M02 · PhAIL](https://arxiv.org/abs/2605.29710v1) | Compares time-to-success distributions on a Franka FR3. Camera and bin layout affect completion by different amounts. | Camera and destination placement vary. The comparison targets throughput and timing as well as completion. |
| [M03 · Stochastic challenges](https://arxiv.org/abs/2611.12804v1) | Defines a sampling distribution over scenes and separates between-scene variation from repeated-run variation. | The cross-lab method permits independent draws. A local matched design requires its own uncertainty calculation. |
| [M04 · Active real-world factor-based evaluation](https://arxiv.org/abs/2607.14439v1) | Active sampling for a UR5e policy over a design space including 121 object positions, view and height. | Predictions at untested points rely on the surrogate. The experiment evaluates a different system and graded outcomes. |
| [M05 · Beyond Binary Success · N-SCORE](https://arxiv.org/abs/2603.13616v1) | Sequential comparisons for bounded progress metrics using simulated and physical evaluation data. | A stopping rule and metric require explicit assumptions. The procedure cannot restore missing pair identities. |
| [M06 · Inference budget and success margins](https://www.mdpi.com/2218-6581/15/11/227) | Pairs LIBERO episodes within a state and tests a prespecified margin. Reports an overlap with screening and additional disjoint checks. | The five-point margin belongs to this study. Matching simulation seeds differs from resetting a physical object. |
| [M07 · Active experiment selection](https://proceedings.mlr.press/v305/anwar25a.html) | Shares information across tasks to choose which policy and task to evaluate under a cost budget. | Estimating a task average efficiently does not establish a paired difference within a particular pose stratum. |
| [M08 · DRIVE · deployment regret](https://arxiv.org/abs/2612.13815v1) | Bounds loss relative to the best candidate during sequential testing. Includes an H05 replay and a distinct live SO-101 switch task. | The main guarantee assumes independent trials with stable rates. It cannot be assigned directly to dependent, paired regional data. |

### Benchmark design and validity

| Source | Relevant evidence | Limit for our question |
| --- | --- | --- |
| [D01 · Controlled diagnostics for VLA evaluation](https://arxiv.org/abs/2611.38676v2) | Estimates changes in pairwise margins across initial states, instruction variants and execution horizons in simulation. | A margin can change without crossing zero. Resampling variants and resampling base tasks can give different conclusions. |
| [D02 · What Are We Actually Benchmarking in Robot Manipulation?](https://arxiv.org/abs/2606.04233v1) | Audits five manipulation benchmarks and studies what paired tests can establish from aggregate scores. | Published marginal rates can be compatible with different joint outcome tables. |
| [D03 · VLA-Arena](https://proceedings.mlr.press/v306/zhang26cp.html) | Organizes 170 tasks into difficulty levels and varies visual and language perturbations separately. | This is a design reference. The proceedings abstract supplies no comparable SO-101 pair counts. |
| [D04 · RoboCommons](https://arxiv.org/abs/2612.12064v1) | Constructs executable task families, checks starting states and compares policies across linked variations. | A family of related scenarios shares structure. Treating every variant as an independent task can overstate coverage. |
| [D05 · SIMPLER](https://arxiv.org/abs/2405.05941v1) | Compares simulation and hardware using score correlation and the size of ranking violations. | The metric checks correspondence for a specific setup and does not calibrate absolute SO-101 success. |

### Execution and failure diagnosis

| Source | Relevant evidence | Limit for our question |
| --- | --- | --- |
| [X01 · VLALagBench](https://arxiv.org/abs/2611.03103v2) | Manipulates inference delay and compares synchronous and asynchronous execution under different task dynamics. | Changing timing with the policy would confound a position comparison. Moving targets need separate tests. |
| [X02 · ROEP](https://www.mdpi.com/1424-8220/26/15/4757) | Checks runtime alignment and repeated clean runs before interpreting perturbations in LIBERO. | These checks support interpretation within a simulator. Hardware still needs an independent preflight. |
| [X03 · Capability regions for handoff state selection](https://arxiv.org/abs/2612.03777v1) | Scores possible gripper handoff poses using grasp outcomes after verified arrival in simulated scenes. | Conditioning on arrival targets a stage of execution. A successful handoff and a successful full attempt answer different questions. |
