"""Protocol invariants, counterexamples and exact regression checks."""
import hashlib
import itertools
import json
import random
import unittest
from collections import Counter
from fractions import Fraction as F

import audit
import method as m
import study as s


class ReuseTests(unittest.TestCase):
    def test_upstream_revision(self):
        for name, sha in (("bounds.py", "30f84000d04e7d4d403a1cae7f9f6c5111c53d20"),
                          ("validation.py", "dc99afd093fd512511dcc5b7272d3fc7dbaf5df6"),
                          ("design.json", "737506e5db3ad564f928f49b9a78add0f8b0ec04")):
            data = (m.BASE/name).read_text(encoding="utf-8").encode()
            self.assertEqual(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(), sha)
        design = json.loads((m.BASE/"design.json").read_text(encoding="utf-8"))
        self.assertEqual(m.PLAN["comparison"], design["upstream"]["comparison"])
        self.assertIsNone(m.PLAN["physical_budget"])
        self.assertIsNone(m.PLAN["physical_start"])
        self.assertIsNone(m.PLAN["real_costs"])

    def test_estimand(self):
        self.assertEqual(m.old.MARGIN, m.PLAN["margin_pp"]*10)
        self.assertEqual(m.old.RANGE, tuple(m.PLAN["lateral_percent"]))
        self.assertEqual(1-4/m.old.THRESHOLD, m.PLAN["joint_coverage"])
        self.assertEqual(m.PLAN["max_full_width_pp"], 20)

    def test_laws_agree(self):
        for name, _, gc, gl in m.prior.SCENARIOS:
            if name in ("extreme", "copies"):
                continue
            self.assertEqual((gc, gl), s.CASES[name][:2])
            for g in (gc, gl):
                for h in (-200, 200):
                    self.assertEqual(s.law(2, g+h, 500, name == "missing"),
                                     m.prior.distribution(g+h, name == "missing"))

    def test_decisions_match_01c(self):
        rng = random.Random(199)
        truth = 300, -300
        for n in (5, 40, 120, 250, 320):
            hist = s.blank(2)
            draws = s.generator(2, "switch", rng)
            for _ in range(n):
                c, l = draws[rng.getrandbits(1)]
                s.add(hist, *c(), *l())
            original = m.prior.summarize(hist, truth, False, (1, -1))
            self.assertEqual(m.flags(hist, truth, 2, m.BASELINE),
                             tuple(original[i] for i in (0, 1, 4, 8, 10, 6)))

    def test_a_real_cost_is_never_assumed(self):
        self.assertEqual(m.PLAN["status"], "offline_synthetic_only")
        self.assertEqual(set(s.KS), {1, 2, 4, 8})
        self.assertEqual(min(s.GRID), 5)
        self.assertEqual(2*min(s.GRID), 10)  # k=1 at n=5 is a numerical stress case only


class StatisticalTests(unittest.TestCase):
    def test_score_moments(self):
        for k in s.KS:
            for g in (300, -300):
                law = sum((s.law(k, g+h, 500) for h in (-200, 200)), Counter())
                den = sum(law.values())
                self.assertEqual(F(sum((a-k)*v for (a, b), v in law.items()), den*k), F(g, 1000))
                second = F(sum((a-k)**2*v for (a, b), v in law.items()), den*k*k)
                self.assertEqual(second-F(g, 1000)**2, F(4, 100)+F(37, 100*k))

    def test_selective_loss(self):
        for k in s.KS:
            law = sum((s.law(k, 250+h, 500, True) for h in (-200, 200)), Counter())
            for j, target in enumerate((F(1, 10), F(1, 4))):
                value = F(sum((key[j]-k)*v for key, v in law.items()), k*sum(law.values()))
                self.assertEqual(value, target)
            self.assertTrue(all(i <= j for i, j in law))

    def test_cap_and_monotonicity(self):
        for n, k in ((5, 8), (250, 2), (50, 10), (1000, 1)):
            last = None
            for mu in range(-999, 1000):
                den, f = m.factor_parts(n, k, mu)
                self.assertGreaterEqual(20*min(f), den)
                if last:
                    d, v = last
                    self.assertTrue(all(x*d <= y*den for x, y in zip(f, v)))
                last = den, f

    def test_exact_inversion(self):
        rng = random.Random(4517)
        for k in (1, 2, 4, 8, 10):
            for n in (5, 40, 100, 160, 250, 320, 600, 1000):
                for _ in range(5):
                    hist = [0]*(2*k+1)
                    for _ in range(n):
                        hist[rng.randrange(len(hist))] += 1
                    lo, hi = m.interval(hist, hist, k)
                    self.assertEqual((lo, hi), m.interval(hist, hist, k, exact=True))
                    self.assertEqual((-hi, -lo), m.interval(hist[::-1], hist[::-1], k))
                    if lo > -1000:
                        self.assertTrue(m.integer_reject(hist, n, k, lo))
                    self.assertFalse(m.integer_reject(hist, n, k, lo+1))

    def test_missing_monotonicity(self):
        for k in s.KS:
            h, l, u = ([0]*(2*k+1) for _ in range(3))
            h[k], l[k-1], u[k+1] = 50, 50, 50
            a, z = m.interval(h, h, k)
            lower, upper = m.interval(l, u, k)
            self.assertLess(lower, a)
            self.assertGreater(upper, z)

    def test_invalid_inputs(self):
        invalid = [([0]*3, [0]*3), ([1], [1]), ([1, 0, 0], [1, 1, 0]),
                   ([0, 1, 0], [1, 0, 0]), ([-1, 3, 0], [0, 1, 1])]
        for a, b in invalid:
            with self.assertRaises(ValueError):
                m.interval(a, b, 1)
        with self.assertRaises(ValueError):
            s.law(2, 700, 500)
        with self.assertRaises(ValueError):
            s.day_control(11, 5, 2)

    def test_width_floor(self):
        for n in (100, 1000, 10000, 1000000):
            self.assertGreaterEqual(audit.balanced(n, m.BASELINE)[1], 53)
        self.assertEqual(audit.balanced(1000000, m.SCALED), (-4, 4))
        self.assertGreater(audit.balanced(100, m.SCALED)[1], audit.balanced(100, m.BASELINE)[1])

    def test_discrete_coverage(self):
        for rule in (m.BASELINE, m.SCALED):
            self.assertEqual(audit.binomial_check(10, rule), F(511, 512))
            for n in (40, 100, 250):
                self.assertGreaterEqual(audit.binomial_check(n, rule), F(95, 100))

    def test_no_easy_win(self):
        # Even with perfect empirical scores n=5 cannot certify a direction.
        for k in s.KS:
            h = [0]*(2*k)+[5]
            self.assertLessEqual(m.interval(h, h, k)[0], 0)
        self.assertTrue(m.old.wrong_anywhere(((0, 100), (160, 200)), (0, 100)))
        self.assertEqual(m.old.decide(((50, 100), (50, 100))), (0, 0))


class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = s.read("screen.csv")
        cls.checks = s.read("check.csv")
        cls.options = audit.candidates(cls.first, cls.checks)

    def test_grid(self):
        self.assertEqual(list(s.choose(self.first).values()), [320, 440, 250, 160, 110])
        self.assertTrue(all(r["passed"] for r in self.options))
        with self.assertRaises(ValueError):
            s.choose(self.first[1:])
        with self.assertRaises(ValueError):
            audit.candidates(self.first, self.checks*2)

    def test_cost_thresholds(self):
        self.assertEqual(set(audit.breakpoints(self.options)), {F(56, 9), F(96, 5)})
        self.assertIn(F(24, 19), audit.breakpoints(self.options, "allow_random"))
        winners = [audit.cheapest(self.options, h)[0][1] for h in (0, 4, 12, 24, 48)]
        self.assertEqual(winners, [2, 2, 4, 8, 8])
        self.assertEqual(audit.cheapest(self.options, 24, "same_schedule"), [(m.SCALED, 2)])
        self.assertEqual(audit.cheapest(self.options, 0, "allow_random"), [(m.SCALED, 1)])
        with self.assertRaises(ValueError):
            audit.cheapest(self.options, -1)

    def test_paired_crosscheck(self):
        for r in s.read("paired.csv"):
            corr = [int(r[key]) for key in s.PAIRED[3:]]
            self.assertEqual(sum(corr), int(r["reps"]))
            for index, key in enumerate((m.BASELINE, m.SCALED), 1):
                cell = next(x for x in self.checks if x["rule"] == key and x["k"] == "2"
                            and x["sessions"] == r["sessions"])
                self.assertEqual(corr[0]+corr[index], int(cell["combined"]))

    def test_data_invariants(self):
        families = []
        for name, n in (("screen", 305), ("check", 14), ("stress", 52), ("sensitivity", 392)):
            rows = s.read(name+".csv")
            self.assertEqual(len(rows), n)
            families.append({r["seed"] for r in rows})
            for r in rows:
                self.assertEqual(4*int(r["k"])*int(r["sessions"]), int(r["attempts"]))
                self.assertLessEqual(int(r["covered"])+int(r["wrong_anywhere"]), int(r["reps"]))
                if r["combined"]:
                    self.assertLessEqual(int(r["combined"]), min(int(r[k]) for k in ("precise", "endpoints")))
        for a, b in itertools.combinations(families, 2):
            self.assertFalse(a & b)

    def test_shared_days(self):
        a, b = s.read("stress.csv")[-2:]
        self.assertEqual((a["independent_units"], b["independent_units"]), ("50", "50"))
        self.assertEqual(a["seed"], b["seed"])
        self.assertLess(int(a["covered"])/int(a["reps"]), .95)
        self.assertGreater(int(b["covered"])/int(b["reps"]), .95)

    def test_follow_up(self):
        t = s.thresholds(s.read("sensitivity.csv"))
        self.assertEqual(list(t.values()), [310, 250, 420, 330, 520, 420, None, 950])


if __name__ == "__main__":
    unittest.main()
