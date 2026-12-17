"""Read-only inventory of an explicitly selected local file. No robot interface."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import sys

import pilot as p


def local_digest(path):
    if not path.is_file():
        raise ValueError("Select one regular file")
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bit(value):
    choices = {"0": 0, "false": 0, "1": 1, "true": 1, "": None, "?": None}
    return choices.get(value.lower(), -1)


def nonnegative(value):
    try:
        x = float(value)
        return x if isfinite(x) and x >= 0 else None
    except ValueError:
        return None


def inspect_rows(rows):
    """Count recorded rows. No attempt to infer execution of absent assignments."""
    flags, totals, kinds = Counter(), Counter(), Counter()
    seen, groups, versions = set(), defaultdict(Counter), defaultdict(set)
    common = ("dataset_revision", "lerobot_commit", "robot_config_hash", "calibration_hash",
              "camera_config_hash", "randomization_seed")
    n = 0
    for n, row in enumerate(rows, 1):
        p.require(None not in row and None not in row.values(), "Ragged CSV row")
        key = p.original.key(row)
        p.require(all(k and k == k.strip() for k in key), "Missing or ambiguous join key")
        p.require(key not in seen, "Duplicate run/condition/trial")
        seen.add(key)
        policy = row["condition_id"]
        region = row["object_start_region"]
        p.require(policy in (p.A, p.S) and row["task_id"] == p.BASE["task_id"] and
                  row["protocol_version"] == p.BASE["schema_version"], "Outside the X103 scope")
        p.require(region in p.original.REGIONS, "Unrecognized regional label for this pilot")
        totals[policy] += 1
        groups[row["run_id"]][policy, region] += 1
        for field in common+("policy_checkpoint",):
            value = row[field].strip()
            if value.lower() in ("", "?", "unknown", "null", "unavailable"):
                flags["missing_"+field] += 1
            else:
                versions[field, policy if field == "policy_checkpoint" else "both"].add(value)
        if (row["run_id"].upper().startswith("SYN-") or
                row["policy_checkpoint"].upper().startswith("MOCK-")):
            flags["illustrative_identifier"] += 1
        success, abort, code = bit(row["success"]), bit(row["abort"]), row["failure_code"]
        if success is None:
            flags["unknown_outcome"] += 1
        elif success in (0, 1):
            kinds["outcomes_recorded"] += 1
        if abort is None:
            flags["unknown_abort"] += 1
        if abort == 1:
            kinds["aborts_recorded"] += 1
        if (success == -1 or abort == -1 or (code and code not in p.BASE["failure_codes"])
                or (success == 0 and not code) or (success == 1 and (abort == 1 or code))
                or (abort == 1 and not code.endswith("_ABORT"))
                or (abort == 0 and code.endswith("_ABORT"))):
            flags["review_outcome_code"] += 1
        if not row["artifact_uri"].strip():
            flags["missing_artifact_reference"] += 1
        if not re.fullmatch(r"[a-fA-F0-9]{64}", row["artifact_sha256"]):
            flags["missing_or_malformed_artifact_digest"] += 1
        try:
            utc = row["timestamp_utc"]
            instant = datetime.fromisoformat(utc[:-1]+"+00:00" if utc.endswith("Z") else utc)
            if instant.utcoffset() != timedelta(0):
                raise ValueError()
        except ValueError:
            flags["missing_or_invalid_utc"] += 1
        if nonnegative(row["duration_s"]) is None:
            flags["duration_missing_or_invalid"] += 1
        a, b, age = [nonnegative(row[name]) for name in
                     ("capture_to_dispatch_ms_p50", "capture_to_dispatch_ms_p95",
                      "frame_age_at_action_ms_p95")]
        if (a is None or b is None or age is None or a > b or
                not re.fullmatch("[0-9]+", row["queue_empty_events"])):
            flags["timing_incomplete_or_inconsistent"] += 1
    for (field, _), vals in versions.items():
        if len(vals) > 1:
            flags["varied_"+field] += 1
    expected = Counter((row["condition_id"], row["object_start_region"])
                       for row in p.RUNS[0][1])
    unbalanced = sum(c != expected for c in groups.values())
    if unbalanced:
        flags["runs_not_balanced_under_one_run_per_session"] = unbalanced
    if n != len(p.SLOTS):
        flags["row_count_differs_from_plan"] = 1
    if len(groups) != len(p.RUNS):
        flags["run_count_differs_from_plan"] = 1
    return dict(scope="INVENTORY_ONLY", planned_slots=len(p.SLOTS), rows=n, runs=len(groups),
                rows_per_condition={policy: totals[policy] for policy in (p.A, p.S)},
                outcomes_recorded=kinds["outcomes_recorded"], aborts_recorded=kinds["aborts_recorded"],
                flags=dict(sorted(flags.items())), assignment_and_reset_verified=False,
                artifacts_verified=False, policy_choice="WITHHELD", hardware_authorized=False)


def inspect_csv(stream):
    source = csv.DictReader(stream, strict=True)
    names = source.fieldnames or []
    p.require(len(names) == 25 and p.header_digest(names) == p.PLAN["header_sha256_lf"],
              "Use the upstream 25-column X103 trial template")
    return inspect_rows(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--trials", type=Path, help="inspect a local copy of one X103 CSV")
    action.add_argument("--sha256", type=Path, help="compute the digest of one local file")
    args = parser.parse_args()
    try:
        if args.sha256:
            out = {"sha256": local_digest(args.sha256), "identity_verified": False}
        else:
            p.require(args.trials.is_file(), "Select a regular CSV file")
            with args.trials.open(encoding="utf-8-sig", newline="") as src:
                out = inspect_csv(src)
    except (OSError, UnicodeError, csv.Error):
        sys.exit("Cannot read the selected file as requested. Check format and access locally.")
    except ValueError as exc:
        sys.exit(str(exc))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
