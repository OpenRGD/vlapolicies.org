"""Small synthetic projection of SO101-X103 and a reconstructed assignment map.

The only accepted design is the labelled illustration in design.json.
This module is not a loader for real robot records.
"""
import csv
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random

from bounds import GRID, decide, interval

HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE / "design.json").read_text(encoding="utf-8"))
BASE, SIM = DESIGN["upstream"], DESIGN["illustration"]
A, S = BASE["conditions"]
REGIONS = ("center", "lateral")
OUTCOME = ("reset_verified", "movement", "success", "abort", "failure_code")


def schedule():
    """Synthetic session = run. A random pose order, then adjacent matched attempts."""
    rng = Random(SIM["seed"])
    for j in range(1, SIM["independent_sessions"] + 1):
        run = f"SYN-{j:02d}"
        poses = []
        for region in REGIONS:
            first = (A, S) if rng.random() < 0.5 else (S, A)
            for pose, order in zip(SIM["poses"][region], (first, first[::-1])):
                poses.append((region, pose, order))
        # Fixed Fisher-Yates implementation uses only Random.random().
        for k in range(len(poses)-1, 0, -1):
            t = int(rng.random()*(k+1))
            poses[k], poses[t] = poses[t], poses[k]
        for k, (region, pose, order) in enumerate(poses):
            for position, condition in enumerate(order, 1):
                yield dict(origin="SYNTHETIC", protocol_version=BASE["schema_version"],
                           run_id=run, condition_id=condition, trial_id=f"T{2*k+position:02d}",
                           task_id=BASE["task_id"], object_start_region=region,
                           policy_checkpoint="MOCK-"+condition, randomization_seed=str(SIM["seed"]),
                           pair_id=run+"-"+pose, pose=pose, order=str(position))


def key(row):
    return tuple(row[k] for k in BASE["join_key"])


def example():
    """A deliberate crossover with the same overall completion for A and S."""
    cells = {
        "center":  "01 11 01 11 10 01 11 00 01 11".split(),
        "lateral": "10 11 10 00 11 10 01 10 00 11".split(),
    }
    fails = {
        A: iter(["GRASP_MISS", "OFF_TARGET", "TIMEOUT", "OBJECT_DROP", "OPERATOR_ABORT",
                 "GRASP_MISS", "SAFETY_ABORT", "OFF_TARGET"]),
        S: iter(["OTHER", "GRASP_MISS", "OTHER", "TIMEOUT", "OTHER", "OBJECT_DROP",
                 "OTHER", "OFF_TARGET"]),
    }
    for row in schedule():
        i = 2*(int(row["run_id"][-2:])-1) + int(row["pose"][1])-1
        condition = row["condition_id"]
        success = cells[row["object_start_region"]][i][int(condition == S)]
        code = "" if success == "1" else next(fails[condition])
        yield dict(row, reset_verified="yes", movement="no" if code == "OTHER" else "yes",
                   success=success, abort=str(int(code.endswith("_ABORT"))), failure_code=code)


def csv_text():
    rows = list(example())
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def validate(row, slot):
    if set(row) != set(slot).union(OUTCOME) or any(row[k] != v for k, v in slot.items()):
        raise ValueError("Record differs from the planned synthetic assignment")
    reset, moved, success, abort, code = (row[k] for k in OUTCOME)
    if reset not in ("yes", "no", "unknown") or moved not in ("yes", "no", "unknown"):
        raise ValueError("Missing or malformed reset/movement label")
    if (success not in ("0", "1", "?") or abort not in ("0", "1") or
            code not in [""]+BASE["failure_codes"]):
        raise ValueError("Bad outcome")
    if (success == "0") != bool(code) or (abort == "1") != code.endswith("_ABORT"):
        raise ValueError("Inconsistent success, abort or failure code")
    if moved == "no" and success != "0":
        raise ValueError("A confirmed non-start cannot complete this transfer")


def analyze(rows):
    plan = {key(r): r for r in schedule()}
    actual = {}
    for r in rows:
        k = key(r)
        if k not in plan or k in actual:
            raise ValueError("Unexpected or duplicate run/condition/trial")
        validate(r, plan[k])
        actual[k] = r

    attempts = {a: Counter() for a in (A, S)}
    failures = {a: Counter() for a in (A, S)}
    pairs = defaultdict(dict)
    mismatches = set()
    for k, slot in plan.items():
        a = slot["condition_id"]
        tally = attempts[a]
        tally["assigned"] += 1
        pair = slot["run_id"], slot["object_start_region"], slot["pair_id"]
        r = actual.get(k)
        if r is None:
            tally["missing"] += 1
            tally["unknown_motion"] += 1
            outcome = "?"
        else:
            outcome = r["success"]
            if r["reset_verified"] != "yes":
                mismatches.add(pair)
            tally["aborted"] += int(r["abort"])
            if r["failure_code"]:
                failures[a][r["failure_code"]] += 1
            if r["movement"] == "yes":
                tally["started"] += 1
                tally["completed_after_start"] += int(outcome == "1")
                tally["unknown_after_start"] += int(outcome == "?")
            else:
                tally["nonstart" if r["movement"] == "no" else "unknown_motion"] += 1
        tally[{"?": "unknown", "1": "success", "0": "failure"}[outcome]] += 1
        pairs[pair][a] = outcome

    joint = {r: Counter() for r in REGIONS}
    clusters = defaultdict(list)
    for pair, results in pairs.items():
        run, region, _ = pair
        a, s = ("?", "?") if pair in mismatches else (results[A], results[S])
        joint[region][a+s] += 1
        low = int(s == "1") - int(a != "0")
        high = int(s != "0") - int(a == "1")
        clusters[run, region].append((low, high))

    estimates, bands = [], []
    for region in REGIONS:
        scores = [v for (run, r), v in clusters.items() if r == region]
        if len(scores) != SIM["independent_sessions"] or any(len(v) != 2 for v in scores):
            raise ValueError("Incomplete planned grid")
        hist = [[0]*5, [0]*5]
        for v in scores:
            for j in (0, 1):
                hist[j][v[0][j]+v[1][j]+2] += 1
        estimates.append(tuple(Fraction(sum((i-2)*x for i, x in enumerate(h)), 2*len(scores))
                               for h in hist))
        bands.append(interval(*hist, exact=True))
    g, h = estimates
    crossing = None
    if not mismatches and g[0] == g[1] and h[0] == h[1] and g[0]*h[0] < 0:
        crossing = g[0]/(g[0]-h[0])
    c, l = bands
    return dict(attempts=attempts, failures=failures, joint=joint,
                unmatched_resets=sorted(mismatches), estimates=estimates, bands=bands,
                interaction=(l[0]-c[1], l[1]-c[0]), descriptive_crossing=crossing,
                endpoints=None if mismatches else decide(bands))


if __name__ == "__main__":
    with (HERE/"synthetic.csv").open(encoding="utf-8", newline="") as src:
        result = analyze(csv.DictReader(src))
    for label in ("attempts", "failures", "joint", "estimates", "descriptive_crossing", "endpoints"):
        print(label, result[label])
    for name in ("bands", "interaction"):
        print(name, f"(in units of 1/{GRID})", result[name])
