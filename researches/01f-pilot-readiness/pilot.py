"""Offline feasibility calculations for the existing SO101-X103 illustration."""
from collections import Counter
import csv
import hashlib
from io import StringIO
from itertools import groupby, permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
C = HERE.parent/"01c-experimental-design"
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verified(root, pins):
    for path, digest in pins.items():
        data = (root/path).read_bytes().replace(b"\r\n", b"\n")
        blob = b"blob "+str(len(data)).encode()+b"\0"+data
        require(hashlib.sha1(blob).hexdigest() == digest, "Changed input: "+path)


verified(HERE.parent, PLAN["local_blobs"])
sys.path.insert(0, str(C))
import paired as original  # noqa: E402
sys.path.pop(0)
BASE, SIM = original.BASE, original.SIM
A, S = BASE["conditions"]
SLOTS = list(original.schedule())
RUNS = [(name, list(slots)) for name, slots in groupby(SLOTS, key=lambda x: x["run_id"])]


def verify_upstream(root):
    """Check the original files in a separate checkout without executing them."""
    verified(root, PLAN["source_blobs"])
    proto = root/"data/research/so101"
    spec = json.loads((proto/"protocol.v1.json").read_text(encoding="utf-8"))
    evidence = json.loads((proto/"evidence.json").read_text(encoding="utf-8"))
    require(BASE["protocol_id"] == spec["protocol_id"] and
            BASE["task_id"] == spec["task_definition"]["task_id"] and
            spec["task_definition"]["time_limit_s"] is None, "Protocol mismatch")
    require(BASE["failure_codes"] == spec["failure_codes"], "Failure code mismatch")
    require(spec["evaluation_design"]["matched_trials_per_condition_minimum"] ==
            BASE["matched_trials_per_condition_minimum"], "Different minimum")
    require({A, S} <= {x["id"] for x in spec["conditions"]}, "Missing condition")
    require([x["status"] for x in evidence["research_backlog"]
             if x["id"] == BASE["comparison"] and x["verified_result"] is None] ==
            ["protocol_ready_not_measured"], "Review the upstream evidence again")
    columns = spec["trial_columns"]
    require(len(columns) == 25 and header_digest(columns) == PLAN["header_sha256_lf"],
            "Unexpected trial header")
    return columns


def header_digest(fields):
    require(all("," not in k and "\n" not in k and "\r" not in k for k in fields),
            "Malformed column names")
    return hashlib.sha256((",".join(fields)+"\n").encode()).hexdigest()


def csv_text(records):
    out = StringIO()
    writer = csv.DictWriter(out, list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


def changes(order):
    """First policy activation belongs to setup. No switch between sessions."""
    return sum(a != b for a, b in zip(order, order[1:]))


def order_table():
    records = []
    for name, rows in RUNS:
        for i in range(0, len(rows), 2):
            first, second = rows[i:i+2]
            require(first["pair_id"] == second["pair_id"] and
                    {first["condition_id"], second["condition_id"]} == {A, S},
                    "Not an adjacent pair")
            extra = int(i > 0 and rows[i-1]["condition_id"] != first["condition_id"])
            records.append(dict(origin="SYNTHETIC_PLAN_ONLY", session=name,
                                pair_in_session=1+i//2, pose=first["pose"],
                                region=first["object_start_region"], first_slot=first["trial_id"],
                                first_condition=first["condition_id"], second_slot=second["trial_id"],
                                second_condition=second["condition_id"], policy_changes=1+extra))
    return records


def exposure():
    return [changes([r["condition_id"] for r in rows]) for _, rows in RUNS]


def distribution():
    """Enumerate the two region flips and 4! permutations of the 01C design."""
    poses = list(SIM["poses"].values())
    single = Counter()
    for flips in product((False, True), repeat=len(poses)):
        by_pose = {}
        for (x, y), flip in zip(poses, flips):
            by_pose[x] = (A, S) if flip else (S, A)
            by_pose[y] = by_pose[x][::-1]
        for perm in permutations(by_pose):
            single[changes([c for pose in perm for c in by_pose[pose]])] += 1
    total = Counter({0: 1})
    for _ in RUNS:
        updated = Counter()
        for a, i in total.items():
            for b, j in single.items():
                updated[a+b] += i*j
        total = updated
    return single, total


def time_model(params, switches):
    keys = set(PLAN["illustrative_minutes"])
    require(set(params) == keys and all(type(x) is int and x >= 0 for x in params.values())
            and type(switches) is int and switches >= 0, "Invalid planning times")
    base = len(RUNS)*params["setup_per_session"] + len(SLOTS)*params["attempt_including_reset"]
    bench = base + switches*params["extra_per_change"]
    review = len(RUNS)*params["review_per_session"]
    return dict(base=base, bench=bench, review=review, total=bench+review,
                over=bench+review > params["total_allowance"])


def budget_table():
    _, freq = distribution()
    all_orders = sum(freq.values())
    rows = []
    for x, count in sorted(freq.items()):
        estimate = time_model(PLAN["illustrative_minutes"], x)
        rows.append(dict(changes=x, schedules=count, possible_schedules=all_orders,
                         bench_minutes=estimate["bench"], review_minutes=estimate["review"],
                         total_minutes=estimate["total"], over_allowance=int(estimate["over"])))
    return rows


def rehearsals():
    """Derived from 01C. Never assign a zero to an unobserved trial."""
    with (C/"synthetic.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    require(rows == list(original.example()), "Unexpected 01C illustration")
    stop = next(i+1 for i, x in enumerate(rows) if x["abort"] == "1")
    cases = [("fixture_full", rows, 0), ("halt_at_first_abort", rows[:stop], len(rows)-stop),
             ("lost_record", rows[:7]+rows[8:], 0),
             ("unknown_outcome", [dict(rows[0], success="?")]+rows[1:], 0),
             ("unverified_reset", [dict(rows[0], reset_verified="unknown")]+rows[1:], 0)]
    result = []
    for case, observed, not_run in cases:
        totals = original.analyze(observed)
        counters = list(totals["attempts"].values())
        missing = sum(c["missing"] for c in counters)
        unknown = sum(c["unknown"] for c in counters) - missing
        valid_pairs = sum(v for cells in totals["joint"].values()
                          for joint, v in cells.items() if "?" not in joint)
        n = len(observed)
        result.append(dict(case=case, origin="SYNTHETIC", planned=len(rows),
                           recorded=n, executed_record_lost=missing-not_run, unexecuted=not_run,
                           recorded_unknown=unknown, known_failures=sum(c["failure"] for c in counters),
                           known_nonstarts=sum(c["nonstart"] for c in counters),
                           recorded_aborts=sum(c["aborted"] for c in counters),
                           reset_affected_pairs=len(totals["unmatched_resets"]),
                           analyzable_pairs=valid_pairs, policy_choice="WITHHELD"))
    return result


def review_rows():
    with (HERE/"readiness.csv").open(encoding="utf-8", newline="") as src:
        items = list(csv.DictReader(src))
    required = original.DESIGN["before_any_physical_comparison"]
    require(Counter(x["input"] for x in items) == Counter(required.keys()),
            "Readiness checklist must cover every 01C input once")
    require(all(x["status"] == "OPEN" and x["stage"] in ("pilot", "confirmation")
                and x["role"] and x["evidence"] and required[x["input"]] is None
                for x in items), "This snapshot contains unresolved physical inputs")
    return items


def report_data():
    return dict(order=order_table(), counts=exposure(), time=PLAN["illustrative_minutes"],
                distribution=budget_table(), rehearsal=rehearsals(), readiness=review_rows())
