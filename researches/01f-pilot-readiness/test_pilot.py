"""Executable checks on the rehearsal, design arithmetic and local inventory."""
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

import inventory as inv
import pilot as p


def projection():
    """Only for exercising the local reader in memory. All references are mock."""
    fields = dict(timestamp_utc="2026-01-01T00:00:00Z", dataset_revision="example-only",
                  lerobot_commit="a"*40, robot_config_hash="b"*64, calibration_hash="c"*64,
                  camera_config_hash="d"*64, duration_s="1", capture_to_dispatch_ms_p50="1",
                  capture_to_dispatch_ms_p95="2", frame_age_at_action_ms_p95="2",
                  queue_empty_events="0", artifact_uri="example-invalid", artifact_sha256="0"*64,
                  notes="SYNTHETIC, private text must stay local")
    return [dict(row, **fields) for row in p.original.example()]


def read_upstream_fixture(columns):
    rows = [{k: row[k] for k in columns} for row in projection()]
    return inv.inspect_csv(StringIO(p.csv_text(rows)))


class Design(unittest.TestCase):
    def test_pins_and_history(self):
        p.verified(p.HERE.parent, p.PLAN["local_blobs"])
        prior = json.loads((p.HERE.parent/"01e-adaptive-design/plan.json").read_text())
        self.assertEqual(p.BASE["comparison"], prior["comparison"])
        self.assertEqual(p.BASE["conditions"], prior["conditions"])
        self.assertFalse(prior["commissioned"])
        self.assertIsNone(prior["external_signoff"])
        self.assertEqual(p.PLAN["pilot"]["target"], p.BASE["comparison"])

    def test_candidate(self):
        self.assertEqual(len(p.RUNS), 5)
        self.assertEqual(len(p.SLOTS), 40)
        self.assertEqual(p.Counter(row["condition_id"] for row in p.SLOTS),
                         {c: p.BASE["matched_trials_per_condition_minimum"] for c in (p.A, p.S)})
        self.assertEqual(len({p.original.key(r) for r in p.SLOTS}), 40)
        self.assertTrue(all(x["origin"] == "SYNTHETIC" for x in p.SLOTS))

    def test_pairs(self):
        order = p.order_table()
        self.assertEqual(len(order), 20)
        self.assertEqual(sum(r["policy_changes"] for r in order), 28)
        self.assertEqual([x["first_condition"] for x in order],
                         [x["condition_id"] for x in p.SLOTS[::2]])
        for _, rows in p.RUNS:
            self.assertEqual(p.Counter(x["pose"] for x in rows), {"C1": 2, "C2": 2, "L1": 2, "L2": 2})
            for region in ("center", "lateral"):
                self.assertEqual(sorted(r["condition_id"] for r in rows[::2]
                                        if r["object_start_region"] == region), [p.A, p.S])

    def test_switch_counts(self):
        self.assertEqual(p.exposure(), [6, 5, 6, 5, 6])
        self.assertEqual(p.changes("AA"), 0)
        self.assertEqual(p.changes("ASAS"), 3)
        single, total = p.distribution()
        self.assertEqual(single, {4: 32, 5: 32, 6: 32})
        self.assertEqual(sum(total.values()), 96**5)
        self.assertEqual(list(sorted(total)), list(range(20, 31)))
        self.assertEqual([total[i]//32**5 for i in sorted(total)],
                         [1, 5, 15, 30, 45, 51, 45, 30, 15, 5, 1])

    def test_tail_risk(self):
        r = p.budget_table()
        den = sum(x["schedules"] for x in r)
        over = sum(x["schedules"]*x["over_allowance"] for x in r)
        self.assertEqual(Fraction(over, den), Fraction(32, 81))
        self.assertEqual(sum(x["schedules"]*x["total_minutes"] for x in r), 230*den)
        self.assertEqual(sum(x["schedules"] for x in r if x["total_minutes"] <= 233)*243, 237*den)
        self.assertEqual((r[0]["total_minutes"], r[-1]["total_minutes"]), (225, 235))

    def test_time_model(self):
        inputs = p.PLAN["illustrative_minutes"]
        self.assertEqual(p.time_model(inputs, sum(p.exposure())),
                         dict(base=180, bench=208, review=25, total=233, over=True))
        self.assertFalse(p.time_model(inputs, 25)["over"])
        self.assertEqual(p.time_model(dict(inputs, extra_per_change=0, review_per_session=0), 28)["total"], 180)
        for t in (True, -1, "12", 0.1):
            with self.assertRaises(ValueError):
                p.time_model(dict(inputs, setup_per_session=t), 28)

    def test_scope_and_readiness(self):
        inputs = p.review_rows()
        self.assertEqual(p.Counter(row["stage"] for row in inputs), {"pilot": 14, "confirmation": 4})
        self.assertEqual(set(x["status"] for x in inputs), {"OPEN"})
        info = p.PLAN["pilot"]
        self.assertEqual(info["measured_attempts_in_this_study"], 0)
        for key in ("confirmed_order_seed", "approval", "physical_start", "physical_time_limit_s",
                    "independent_unit", "measured_times", "measured_costs", "approved_budget"):
            self.assertIsNone(info[key])
        self.assertFalse(info["authorizes_actuation"] or info["adaptive_stopping"])

    def test_rehearsal_accounting(self):
        rec = p.rehearsals()
        for row in rec:
            self.assertEqual(row["recorded"]+row["executed_record_lost"]+row["unexecuted"], 40)
            self.assertEqual(row["policy_choice"], "WITHHELD")
        self.assertEqual([rec[0][key] for key in ("known_nonstarts", "recorded_aborts", "known_failures")],
                         [4, 2, 16])
        self.assertEqual([rec[1][key] for key in ("recorded", "unexecuted", "analyzable_pairs")],
                         [27, 13, 13])
        self.assertEqual([r["analyzable_pairs"] for r in rec], [20, 13, 19, 19, 19])
        self.assertEqual(rec[2]["executed_record_lost"], 1)
        self.assertEqual(rec[3]["recorded_unknown"], 1)
        self.assertEqual(rec[4]["reset_affected_pairs"], 1)

    def test_input_drift(self):
        with tempfile.TemporaryDirectory() as parent:
            (Path(parent)/"x").write_bytes(b"modified")
            with self.assertRaises(ValueError):
                p.verified(Path(parent), {"x": "0"*40})


class Inventory(unittest.TestCase):
    def setUp(self):
        self.rows = projection()

    def test_empty(self):
        self.assertEqual(inv.inspect_rows([])["rows"], 0)
        self.assertIn("row_count_differs_from_plan", inv.inspect_rows([])["flags"])

    def test_aggregate_only(self):
        out = inv.inspect_rows(self.rows)
        self.assertEqual(out["rows_per_condition"], {p.A: 20, p.S: 20})
        self.assertEqual(out["flags"], {"illustrative_identifier": 40})
        self.assertNotIn("private text", json.dumps(out))
        self.assertNotIn("example-invalid", json.dumps(out))
        self.assertEqual(out["aborts_recorded"], 2)
        self.assertEqual(out["policy_choice"], "WITHHELD")
        self.assertFalse(out["hardware_authorized"] or out["artifacts_verified"])
        self.assertFalse(out["assignment_and_reset_verified"])

    def test_balanced_does_not_authorize(self):
        for row in self.rows:
            row["run_id"] = "Example-"+row["run_id"]
            row["policy_checkpoint"] = "test-"+row["condition_id"]
        out = inv.inspect_rows(self.rows)
        self.assertEqual(out["flags"], {})
        self.assertFalse(out["hardware_authorized"])
        self.assertFalse(out["assignment_and_reset_verified"])
        self.assertEqual(out["policy_choice"], "WITHHELD")

    def test_reject_duplicate_and_mislabel(self):
        with self.assertRaises(ValueError):
            inv.inspect_rows(self.rows+self.rows[:1])
        for k, v in (("condition_id", "smolvla-async"), ("run_id", "  "),
                     ("trial_id", ""), ("task_id", "other"), ("protocol_version", "v2"),
                     ("object_start_region", "unbound")):
            with self.assertRaises(ValueError):
                inv.inspect_rows([dict(self.rows[0], **{k: v})])

    def test_bad_header(self):
        for raw in ("", "run_id,trial_id\n1,2\n", ",".join(["trial_id"]*25)):
            with self.assertRaises(ValueError):
                inv.inspect_csv(StringIO(raw))
        with self.assertRaises(ValueError):
            p.header_digest(["x,y", "z"])

    def test_missing_and_drift(self):
        self.rows[0].update(success="?", abort="", timestamp_utc="bad", artifact_sha256="12",
                            camera_config_hash="other", capture_to_dispatch_ms_p50="NaN",
                            duration_s="-2", policy_checkpoint="unknown")
        info = inv.inspect_rows(self.rows[:-1])
        self.assertEqual(info["outcomes_recorded"], 38)
        for code in ("unknown_outcome", "unknown_abort", "missing_or_invalid_utc",
                     "varied_camera_config_hash", "timing_incomplete_or_inconsistent",
                     "missing_or_malformed_artifact_digest", "duration_missing_or_invalid",
                     "missing_policy_checkpoint", "runs_not_balanced_under_one_run_per_session"):
            self.assertEqual(info["flags"][code], 1)

    def test_outcome_contradictions(self):
        for success, abort, code in (("1", "1", "OPERATOR_ABORT"), ("0", "0", "SAFETY_ABORT"),
                                     ("0", "0", ""), ("0", "0", "INVALID"), ("bad", "0", "")):
            row = dict(self.rows[0], success=success, abort=abort, failure_code=code)
            self.assertIn("review_outcome_code", inv.inspect_rows([row])["flags"])
        self.assertEqual(inv.bit("True"), 1)
        self.assertEqual(inv.bit("false"), 0)

    def test_timing(self):
        for x in ("-1", "inf", "NaN", "?", ""):
            self.assertIsNone(inv.nonnegative(x))
        self.rows[0].update(capture_to_dispatch_ms_p50="2.1")
        self.assertEqual(inv.inspect_rows(self.rows)["flags"]["timing_incomplete_or_inconsistent"], 1)

    def test_digest(self):
        data = (p.HERE/"order.csv").read_bytes()
        self.assertEqual(sha256(data).hexdigest(), inv.local_digest(p.HERE/"order.csv"))
        with self.assertRaises(ValueError):
            inv.local_digest(p.HERE)


if __name__ == "__main__":
    unittest.main()
