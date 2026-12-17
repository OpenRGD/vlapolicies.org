# Independent review brief for VLA-POLICIES-01E

**Status** · Unassigned. No independent opinion has been received. This file is a request for assessment. A technical review does not authorize hardware work.

## Question for the reviewer

For a fixed ACT and synchronous SmolVLA comparison on four matched SO-101 starts, which conclusions, if any, are defensible before observing all planned sessions? State the target, assumptions and conditions under which your answer changes.

Please record your identity or public identifier, methodological experience, involvement in the design, any conflicts and the exact Git revisions examined. A reviewer who helped derive, implement or select a rule should disclose that role. Distinguish an independent derivation, a software rerun and any AI assistance.

## First pass

Start with the [01C protocol](https://github.com/OpenRGD/vlapolicies.org/blob/406454fc4baf3bbfd8188f16a32eca202a139792/researches/01c-experimental-design/protocol.md), the [01D specification](https://github.com/OpenRGD/vlapolicies.org/blob/406454fc4baf3bbfd8188f16a32eca202a139792/researches/01d-experimental-efficiency/review.md) and the [01E design inputs](plan.json). Record your initial assessment before consulting the new results if possible. Note any results you already knew.

1. Define the independent unit and regional target for a finite schedule. Give one realistic source of shared variation or carryover. Would grouping by day or resetting between policies address it?
2. Check the denominator for non-starts, known aborts, unknown outcomes and an unobserved suffix. Explain what happens if an assigned pair cannot be verified.
3. Derive or challenge the fixed-horizon four-tail bound under independent sessions with different means. Check monotonicity at the coefficient cap, strict inequalities, rounding and reflection.
4. Specify how to certify that a final decision is inevitable or impossible. Distinguish a guaranteed endpoint preference from a full interval or a claim about every interior workload.
5. Give a sufficient condition for repeated looks at a product process. Construct a counterexample under weaker assumptions. Which target would each procedure cover?
6. Decide whether the practical margin, precision threshold, workload range, discordance and timing assumptions are adequate to plan a real study. List the minimum evidence you would need to reconsider.

## Second pass

Inspect [the argument](review.md), [statistical code](stopping.py), [replication code](replication.py), [simulation](experiment.py) and [tests](test_adaptive.py). Use a clean checkout and record the commit with `git rev-parse HEAD`. From the repository root, an offline replay uses the following commands.

```sh
python3 -B researches/01c-experimental-design/reproduce.py --workers 4
python3 -B researches/01d-experimental-efficiency/reproduce.py --workers 4
python3 -B researches/01e-adaptive-design/reproduce.py --workers 4
```

- Independently calculate a fixed interval, an interim bound and a decision close to the five-point margin. Try to find a possible continuation contradicting an early release or an early closure.
- Compare [published and fresh counts](replication.csv), including at least one adjacent budget. Assess the allowance for Monte Carlo uncertainty and dependence across cells.
- Reconcile [outcomes](outcomes.csv) with [stopping times](stops.csv). Check that neither truth nor unused future outcomes enter a stopping decision. Check paired discrepancies, not just marginal rates.
- Separate a failure of the statistical assumptions from a coding defect. For any disagreement, supply the inputs, expected output, observed output and the claim it affects.

## Response form

Record the outcome as a separate dated review linked to the examined revision. Leave a field open if there is insufficient evidence. The following entries are intentionally blank.

| Review record | Reviewer response |
| --- | --- |
| Reviewer, date, background, conflicts and prior exposure | |
| Revisions, environment, commands and independent calculations | |
| Target, independent unit and limitations of the pairing | |
| Fixed rule · accept, revise, reject or insufficient evidence | |
| Completion rule · accept, revise, reject or insufficient evidence | |
| Stable-mean rule · accept, revise, reject or insufficient evidence | |
| Counterexamples, severity, affected claims and reproduction steps | |
| Physical assumptions still needing evidence | |
| Required corrections and criteria for re-review | |
| Signed conclusion and public evidence link | |

The project should address each material finding against a specific revision and keep unresolved disagreements visible. Until an independent opinion exists, the study remains an internal numerical review.
