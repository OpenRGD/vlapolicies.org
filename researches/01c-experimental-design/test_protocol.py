"""Regression, negative, and numerical checks for the labelled design only."""
import csv
import itertools
import unittest
from collections import Counter
from fractions import Fraction as F
from random import Random

import bounds as b
import enumeration as exact
import paired as p
import validation as sim


class AssignmentTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(p.example())

    def test_scope_and_defaults(self):
        self.assertEqual(p.DESIGN["status"], "synthetic_only_for_review")
        self.assertTrue(all(v is None for v in p.DESIGN["before_any_physical_comparison"].values()))
        self.assertEqual((p.A, p.S), ("act-autonomous", "smolvla-sync"))
        self.assertEqual(p.SIM["margin_pp"]*10, b.MARGIN)
        self.assertEqual(tuple(p.SIM["lateral_share_percent"]), b.RANGE)
        self.assertEqual(4*100//(100-p.SIM["joint_confidence_percent"]), b.THRESHOLD)
        self.assertEqual(p.SIM["interval_width_pp"], 20)

    def test_repeated_poses_and_order(self):
        self.assertEqual(len({p.key(r) for r in self.rows}), 40)
        self.assertEqual(Counter(r["pose"] for r in self.rows),
                         {"C1": 10, "C2": 10, "L1": 10, "L2": 10})
        self.assertEqual(len(set(r["pair_id"] for r in self.rows)), 20)
        counts = Counter((r["run_id"], r["object_start_region"], r["condition_id"], r["order"])
                         for r in self.rows)
        self.assertEqual(set(counts.values()), {1})

    def test_roundtrip(self):
        self.assertEqual((p.HERE/"synthetic.csv").read_text(encoding="utf-8"), p.csv_text())
        self.assertEqual(p.analyze(self.rows), p.analyze(reversed(self.rows)))

    def test_denominators(self):
        r = p.analyze(self.rows)
        a, s = (r["attempts"][x] for x in (p.A, p.S))
        self.assertEqual((a["assigned"], s["assigned"], a["success"], s["success"]),
                         (20, 20, 12, 12))
        self.assertEqual((a["started"], s["started"], s["nonstart"]), (20, 16, 4))
        self.assertEqual((a["aborted"], r["failures"][p.A]["SAFETY_ABORT"],
                          r["failures"][p.A]["OPERATOR_ABORT"]), (2, 1, 1))
        self.assertTrue(all(f["TIMEOUT"] == 1 for f in r["failures"].values()))
        self.assertEqual(s["completed_after_start"], 12)

    def test_crossover(self):
        r = p.analyze(self.rows)
        self.assertEqual(r["joint"]["center"], {"00": 1, "01": 4, "10": 1, "11": 4})
        self.assertEqual(r["joint"]["lateral"], {"00": 2, "01": 1, "10": 4, "11": 3})
        self.assertEqual(r["descriptive_crossing"], F(1, 2))
        self.assertEqual(r["bands"], [(-588, 787), (-787, 588)])
        self.assertEqual(r["interaction"], (-1574, 1176))
        self.assertEqual(r["endpoints"], (0, 0))

    def test_absent_partner(self):
        rows = self.rows[1:]
        r = p.analyze(rows)
        self.assertEqual(r["attempts"][p.S]["assigned"], 20)
        self.assertEqual(r["attempts"][p.S]["missing"], 1)
        self.assertEqual(r["joint"]["center"]["1?"], 1)
        self.assertEqual(r["estimates"][0], (F(2, 10), F(3, 10)))
        self.assertIsNone(r["descriptive_crossing"])
        self.assertLessEqual(r["bands"][0][0], -588)
        self.assertEqual(r["bands"][0][1], 787)

    def test_outcome_and_motion_are_separate(self):
        self.rows[0]["movement"] = "unknown"
        r = p.analyze(self.rows)
        self.assertEqual(r["attempts"][p.S]["unknown_motion"], 1)
        self.assertEqual(r["attempts"][p.S]["success"], 12)
        self.rows[1]["success"] = "?"
        r = p.analyze(self.rows)
        self.assertEqual(r["attempts"][p.A]["unknown_after_start"], 1)
        self.assertEqual(r["estimates"][0], (F(3, 10), F(4, 10)))

    def test_reset_hold(self):
        for state in ("unknown", "no"):
            self.rows[0]["reset_verified"] = state
            r = p.analyze(self.rows)
            self.assertEqual(len(r["unmatched_resets"]), 1)
            self.assertEqual(r["joint"]["center"]["??"], 1)
            self.assertEqual(r["attempts"][p.S]["success"], 12)
            self.assertIsNone(r["endpoints"])

    def test_duplicate_or_unplanned(self):
        with self.assertRaises(ValueError):
            p.analyze(self.rows + self.rows[:1])
        for k, v in (("trial_id", "T99"), ("condition_id", "smolvla-async"),
                     ("order", "2"), ("pose", "L1"), ("origin", "physical"),
                     ("policy_checkpoint", "different"), ("object_start_region", "lateral"),
                     ("pair_id", "different"), ("randomization_seed", "0")):
            with self.subTest(field=k), self.assertRaises(ValueError):
                p.analyze([dict(self.rows[0], **{k: v})] + self.rows[1:])

    def test_contradictions(self):
        for change in (dict(movement="no"), dict(abort="1"), dict(success="0"),
                       dict(failure_code="SAFETY_ABORT"), dict(success="0", failure_code="MADE_UP"),
                       dict(success="0", failure_code="OPERATOR_ABORT", abort="0")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.analyze([dict(self.rows[0], **change)] + self.rows[1:])

    def test_absent_dataset(self):
        r = p.analyze([])
        self.assertEqual(r["bands"], [(-1000, 1000)]*2)
        self.assertEqual(r["attempts"][p.A]["unknown"], 20)
        self.assertEqual(r["endpoints"], (0, 0))


class StatisticalTests(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(b.decide(((50, 80), (50, 70))), (0, 0))
        self.assertEqual(b.decide(((-120, -50), (-100, -50))), (0, 0))
        self.assertEqual(b.decide(((250, 400), (-400, -250))), (1, -1))
        self.assertEqual(b.decide(((250, 400), (-400, -250)), (50, 50)), (0, 0))
        self.assertEqual(b.decide(((-250, -90), (-140, -60))), (-1, -1))
        self.assertEqual(b.decide(((80, 250), (100, 120))), (1, 1))

    def test_interior_error(self):
        # The lower line passes +50 before the truth does. Both endpoints alone look safe.
        bands = ((0, 100), (160, 200))
        self.assertTrue(b.wrong_anywhere(bands, (0, 100)))
        self.assertFalse(b.wrong_anywhere(bands, (0, 160)))
        self.assertTrue(b.wrong_anywhere(((-100, 0), (-200, -160)), (0, -100)))

    def test_invalid_inputs(self):
        for x in ([0]*5, [3, 2], [1, 1, 0, -1, 1]):
            with self.assertRaises(ValueError):
                b.lower(x)
        with self.assertRaises(ValueError):
            b.interval([0, 0, 1, 0, 0], [1, 0, 0, 0, 0])
        with self.assertRaises(ValueError):
            b.decide(((1, 2), (3, 4)), (80, 20))

    def test_fixed_sample_barrier(self):
        self.assertEqual([exact.unanimously_better(n) for n in (5, 8, 9)], [-355, -26, 52])
        self.assertEqual(b.interval([0, 0, 5, 0, 0]), (-678, 678))

    def test_inversion_against_integers(self):
        rng = Random(6471)
        hist = list(itertools.combinations_with_replacement(range(5), 5))
        samples = [[h.count(j) for j in range(5)] for h in hist]
        for n in sim.BUDGETS:
            for _ in range(20):
                h = Counter(int(5*rng.random()) for _ in range(n))
                samples.append([h[i] for i in range(5)])
        for counts in samples:
            a, z = b.interval(counts)
            self.assertEqual((a, z), b.interval(counts, exact=True))
            self.assertEqual((-z, -a), b.interval(counts[::-1]))
            estimate = sum(k*v for k, v in zip(counts, b.SCORES))/sum(counts)
            self.assertTrue(a <= estimate <= z)
            if a > -1000:
                self.assertTrue(b.exact_reject(counts, a))
            self.assertFalse(b.exact_reject(counts, a+1))

    def test_exact_distributions(self):
        for name, _, c, l in sim.SCENARIOS:
            laws = sim.laws(name, (c, l))
            for law in laws:
                self.assertTrue(all(0 <= a <= i <= 4 and 0 <= d <= j <= 4 for a, i, d, j in law))
            for index, truth in ((1, c), (3, l)):
                means = [F(sum((k[index]-2)*500*n for k, n in law.items()), sum(law.values()))
                         for law in laws]
                self.assertEqual(sum(means)/len(means), truth)
        lost = sim.laws("missing", (250, 250))[0]
        self.assertEqual(F(sum((k[0]-2)*500*n for k, n in lost.items()), sum(lost.values())), 100)

    def test_exact_controls(self):
        self.assertEqual(exact.extreme(10), F(511, 512))
        self.assertEqual(exact.tie_check(copies=1), (1, 0))
        coverage, wrong = exact.tie_check()
        self.assertAlmostEqual(float(coverage), 0.67080925, places=7)
        self.assertAlmostEqual(float(wrong), 0.09576286, places=7)

    def test_output(self):
        with (p.HERE/"operating.csv").open(newline="", encoding="utf-8") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual([(r["scenario"], int(r["sessions"])) for r in rows],
                         [(s[0], n) for s in sim.SCENARIOS for n in sim.BUDGETS])
        for r in rows:
            self.assertEqual(int(r["pairs"]), 4*int(r["sessions"]))
            self.assertEqual(int(r["attempts"]), 8*int(r["sessions"]))
            self.assertEqual(int(r["replicates"]), sim.REPS)
            self.assertEqual(sum(int(r[k]) for k in sim.COLUMNS[8:14]), sim.REPS)
            self.assertLessEqual(int(r["simultaneous_coverage"])+int(r["wrong_anywhere"]), sim.REPS)
            if r["scenario"] != "copies":
                self.assertGreaterEqual(int(r["simultaneous_coverage"]), 0.95*sim.REPS)
            if r["sessions"] == "5":
                self.assertEqual(int(r["no_supported_share"]), sim.REPS)
        self.assertEqual(sim.simulate(sim.SCENARIOS[2], 8), sim.simulate(sim.SCENARIOS[2], 8))


if __name__ == "__main__":
    unittest.main()
