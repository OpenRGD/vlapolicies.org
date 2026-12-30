# Research index

[← VLA Policies](../)

| ID | Question | Evidence | Date |
| --- | --- | --- | --- |
| [VLA-POLICIES-01F.8](01f8-hybrid-horizons/) | How far does a residual correction help? | Four response models, six synthetic controls and separate forecast and observation schedules | 2026-12-30 |
| [VLA-POLICIES-01F.7](01f7-residual-predictability/) | Can the previous residual help predict the next increment? | Four response models, seven synthetic cases and a control without state updates | 2026-12-30 |
| [VLA-POLICIES-01F.6](01f6-residual-coverage/) | How much can residuals tell us about a shared response? | Four synthetic residual cases, two input orderings and offline coverage checks | 2026-12-29 |
| [VLA-POLICIES-01F.5](01f5-shared-dynamics/) | Can different joint responses produce identical recorded data? | Nine synthetic cases, eight model comparisons and interpolation bounds | 2026-12-25 |
| [VLA-POLICIES-01F.4](01f4-response-dynamics/) | Can four different responses share the same correlation peak? | Eight synthetic cases, forward prediction errors and offline reader checks | 2026-12-24 |
| [VLA-POLICIES-01F.3](01f3-acquisition-provenance/) | Can an action–state correlation peak locate a delay? | Two pinned LeRobot source selections, synthetic counterexamples and a Parquet round trip | 2026-12-24 |
| [VLA-POLICIES-01F.2](01f2-offline-trajectories/) | What can one recorded episode tell us about motion? | Six synthetic controls, nominal differences and an offline Parquet reader | 2026-12-23 |
| [VLA-POLICIES-01F.1](01f1-local-evidence/) | Which evidence can we recover without contacting the robot? | Offline archive verification, bounded Linux inventory and synthetic tests | 2026-12-18 |
| [VLA-POLICIES-01F](01f-pilot-readiness/) | What must the SO-101 lab verify before a paired pilot? | Evidence review, offline rehearsal, time budget and open prerequisites | 2026-12-18 |
| [VLA-POLICIES-01E](01e-adaptive-design/) | When can an early stop preserve the final policy choice? | Numerical replication, adaptive design comparison and open independent review | 2026-12-17 |
| [VLA-POLICIES-01D](01d-experimental-efficiency/) | How do paired disagreements and session costs change the required budget? | Synthetic design comparison, sample-size analysis and critical review | 2026-12-17 |
| [VLA-POLICIES-01C](01c-experimental-design/) | How much evidence would justify a choice between ACT and SmolVLA? | Paired design, statistical protocol and synthetic validation | 2026-12-17 |
| [VLA-POLICIES-01B](01b-state-of-the-art/) | Can starting position change the policy choice when every attempt counts? | Targeted review of 24 works and three reanalyses | 2026-12-17 |
| [VLA-POLICIES-01A](01a-so101-task-mix/) | How much must the task mix change to reverse a policy comparison on the SO-101? | Exploratory reanalysis of three preprints | 2026-12-17 |

## Adding a study

Use one folder per study with a short, stable name. Add a row above and link to the folder so that GitHub opens its README.

- State the question, date, evidence type and main finding. Mark proposed tests separately from measured results.
- Cite source versions and exact tables. Include shareable inputs with units, denominators and any reconstruction steps.
- Explain the assumptions, uncertainty and limits of the comparison. For quantitative work, include a command to reproduce the result and the expected output.
- Keep corrections traceable in Git. For a fixed citation, use a link to the specific commit.
