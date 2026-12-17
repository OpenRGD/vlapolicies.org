"""Cross-implementation checks, finite-path audits and table invariants."""
import csv
from hashlib import sha1
from itertools import combinations_with_replacement, product
from math import comb, sqrt
from random import Random
import sys
import unittest

import stopping as s
import experiment as e
import replication as r

# Original code is an oracle for tests only.
C, D = (s.HERE.parent/name for name in s.PLAN["previous_folders"])
sys.path.insert(0, str(D))
import method as previous  # noqa: E402
sys.path.pop(0)


def table(name):
    with (s.HERE/name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def crossings_at_zero(cap):
    """Count sign strings hitting either product boundary at a scheduled look.

    Each round has an independent fair sign. Compress surviving paths by the
    number of positive signs. All counts and threshold tests are integers.
    """
    live, prior = {0: 1}, 0
    for t in s.looks(cap):
        step = t-prior
        nxt = [0]*(t+1)
        for k in range(step+1):
            ways = comb(step, k)
            for old, mass in live.items():
                nxt[old+k] += mass*ways
        live = {}
        for j, mass in enumerate(nxt):
            counts = t-j, 0, 0, 0, j
            if not any(s.exceeds(h, cap, 0, True) for h in (counts, counts[::-1])):
                live[j] = mass
        prior = t
    return 2**cap-sum(live.values()), 2**cap


def sign_path(rule, cap):
    for t in s.looks(cap):
        z = min(t, cap//2)
        ans = s.assess(((t-z, 0, 0, 0, z),)*4, cap, rule, True)
        if ans:
            return ans


class Methods(unittest.TestCase):
    def test_pinned_inputs(self):
        for path, digest in (
            (C/"bounds.py", "30f84000d04e7d4d403a1cae7f9f6c5111c53d20"),
            (D/"method.py", "be01978d774d119a363add7a55d511d78e6cc24c"),
            (D/"sensitivity.csv", "b22fef72d0cebb8c2dfbc8b75023233da7bf0c8d"),
        ):
            data = path.read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(), digest)
        self.assertEqual(s.PLAN["comparison"], previous.PLAN["comparison"])
        self.assertEqual((s.WEIGHTS, s.WIDTH, s.MARGIN, s.THRESHOLD), ([20, 80], 200, 50, 80))
        self.assertEqual((s.PLAN["pairs_per_region"], s.PLAN["attempts_per_session"]), (2, 8))
        self.assertFalse(s.PLAN["commissioned"])
        self.assertIsNone(s.PLAN["external_signoff"])

    def test_schedule(self):
        self.assertEqual(s.looks(250), (100, 125, 150, 175, 200, 225, 237, 245, 250))
        self.assertEqual(s.looks(420), (168, 210, 252, 294, 336, 378, 399, 411, 420))
        self.assertEqual([s.coefficient(n) for n in (250, 420)], [394720, 304533])
        for n in r.SESSIONS:
            self.assertEqual(s.coefficient(n), previous.rate(n, 2))

    def test_factors_monotone(self):
        for n in (10, 250, 420, 1000):
            for m in range(-999, 1000):
                vals, den, _ = s.factors(n, m)
                self.assertGreaterEqual(20*min(vals), den)
                self.assertEqual(sorted(vals), list(vals))
                if m > -999:
                    old, b, _ = s.factors(n, m-1)
                    self.assertTrue(all(x*b <= y*den for x, y in zip(vals, old)))

    def test_exact_oracles(self):
        rng = Random(880021)
        for n in (5, 200, 250, 420, 600, 1000):
            for i in range(25):
                h = [0]*5
                for _ in range(n):
                    h[i if i < 5 else rng.randrange(5)] += 1
                a = previous.interval(h, h, 2, exact=True)
                b = previous.old.interval(h, exact=True)
                for direct in (True, False):
                    self.assertEqual(s.bands((h,)*4, n, direct=direct), (a, a))
                    self.assertEqual((r.mixture_limit(h, direct),
                                      -r.mixture_limit(h[::-1], direct)), b)

    def test_prefix_product(self):
        for cap in (250, 420):
            for t in s.looks(cap):
                for h in ([t, 0, 0, 0, 0], [1, t-10, 3, 5, 1], [0, 0, 0, 0, t]):
                    self.assertEqual(s.limit(h, cap), s.limit(h, cap, True))

    def test_thresholds(self):
        self.assertEqual(s.decision(((50, 51),)*2), (0, 0))
        self.assertEqual(s.decision(((-55, -50),)*2), (0, 0))
        self.assertTrue(s.qualifies(((51, 251),)*2))
        self.assertFalse(s.qualifies(((51, 252),)*2))
        self.assertTrue(s.qualifies(((200, 400), (-400, -200))))
        self.assertFalse(s.qualifies(((40, 100),)*2))

    def test_interior_and_reference(self):
        box = ((400, 420), (-300, -280))
        self.assertEqual(s.decision(box), (1, -1))
        self.assertTrue(e.wrong(box, (300, -300)))
        rng = Random(880022)
        for _ in range(2000):
            box = tuple(tuple(sorted(rng.sample(range(-1000, 1001), 2))) for _ in range(2))
            truth = rng.choices(range(-1000, 1001), k=2)
            self.assertEqual(s.decision(box), previous.old.decide(box))
            self.assertEqual(e.wrong(box, truth), previous.old.wrong_anywhere(box, truth))

    def test_missing(self):
        lo, hi = (0, 0, 220, 30, 0), (0, 0, 135, 85, 30)
        self.assertEqual(s.bands((lo, hi)*2, 250), (previous.interval(lo, hi, 2, exact=True),)*2)
        for code in range(5):
            self.assertEqual(e.draw_pair(lambda n: 300 if n == 2000 else code, 250, 500, True),
                             (1, 2) if code < 2 else (2, 2))

    def test_fail_closed(self):
        low, high = (100, 0, 0, 0, 0), (0, 0, 0, 0, 100)
        for hist in ((low,)*3, (low,)*3+((1,)*5,), (high, low)*2, ((0,)*5,)*4,
                     ((101, -1, 0, 0, 0),)*4, ((100.0, 0, 0, 0, 0),)*4, ((251, 0, 0, 0, 0),)*4):
            with self.assertRaises(ValueError):
                s.assess(hist, 250, "stable")
        with self.assertRaises(ValueError):
            s.assess((low,)*4, 250, "other")
        with self.assertRaises(ValueError):
            s.assess(((98, 0, 0, 0, 0),)*4, 250, "fixed")
        with self.assertRaises(ValueError):
            s.looks(251)

    def test_exhaustive_last_five(self):
        # 126 histograms per region. Check all 15,876 pairs for each prefix.
        suffixes = [tuple(x.count(i) for i in range(5))
                    for x in combinations_with_replacement(range(5), 5)]
        self.assertEqual(len(suffixes), 126)
        for c, l, reason in [
            ((0, 0, 0, 0, 245), (245, 0, 0, 0, 0), "early_yes"),
            ((121, 0, 3, 0, 121), (0, 0, 245, 0, 0), "early_open"),
            ((0, 0, 245, 0, 0), (0, 0, 245, 0, 0), "early_open"),
        ]:
            ans = s.assess((c, c, l, l), 250, "completion", True)
            self.assertEqual(ans.reason, reason)
            limits = []
            for h in (c, l):
                intervals = []
                for tail in suffixes:
                    total = tuple(a+b for a, b in zip(h, tail))
                    intervals.append(previous.interval(total, total, 2, exact=True))
                limits.append(intervals)
            for box in product(*limits):
                self.assertEqual(s.decision(box) if s.qualifies(box) else (), ans.signs)
                if ans.signs:
                    self.assertTrue(all(a <= x <= y <= b for (a, b), (x, y) in zip(ans.bands, box)))

    def test_deterministic_reversal(self):
        self.assertEqual(sign_path("fixed", 250), s.Answer(250, "cap_open", ((-232, 232),)*2, ()))
        self.assertEqual(sign_path("completion", 250), s.Answer(225, "early_open", (), ()))
        self.assertEqual(sign_path("stable", 250), s.Answer(100, "early_yes", ((886, 1000),)*2, (1, 1)))
        self.assertEqual(e.classification("reversal", "stable"), "invalid_drift")
        self.assertTrue(all(e.classification("same_day", r) == "invalid_dependence" for r in e.RULES))

    def test_exact_any_look(self):
        for cap in s.PLAN["caps"]:
            hits, den = crossings_at_zero(cap)
            self.assertTrue(0 < hits*40 < den)

    def test_pair_mass(self):
        for name, (c, l, q, a) in s.PLAN["cases_per_mille"].items():
            for g in (c+a, c-a, l+a, l-a):
                self.assertTrue(abs(g) <= q <= 1000, name)
                bins = [e.draw_pair(lambda n: x, g, q, False)[0] for x in range(2000)]
                self.assertEqual([bins.count(i) for i in range(3)], [q-g, 2000-2*q, q+g])

    def test_run_repeats(self):
        for name in s.PLAN["cases_per_mille"]:
            args = name, 250, 710001, 4
            self.assertEqual(e.one(args), e.one(args))


class Tables(unittest.TestCase):
    def test_replicated_grid(self):
        data = table("replication.csv")
        self.assertEqual(len(data), 392)
        summary = r.summary(data)
        self.assertEqual(summary["published"], [[310, 250], [420, 330], [520, 420], [None, 950]])
        self.assertEqual(summary["fresh"], [[310, 250], [420, 330], [520, 430], [None, 900]])
        self.assertEqual(summary["max_change_pp"], 2.05)
        for row in data:
            self.assertEqual(int(row["reps"]), r.REPS)
            self.assertLessEqual(int(row["fresh_wrong_anywhere"]), r.REPS-int(row["fresh_covered"]))
            self.assertAlmostEqual(float(row["change_pp"]),
                                   100*(int(row["fresh"])-int(row["published"]))/r.REPS, 4)

    def test_counts(self):
        rows, hist = table("outcomes.csv"), table("stops.csv")
        self.assertEqual((len(rows), len(hist)), (60, 540))
        by = lambda r: (r["case"], int(r["cap"]), r["rule"])
        indexed = {by(row): row for row in rows}
        self.assertEqual(set(indexed), set(product(s.PLAN["cases_per_mille"], s.PLAN["caps"], e.RULES)))
        for (case, cap, rule), row in indexed.items():
            n = int(row["reps"])
            self.assertEqual(n, s.PLAN["replicates_per_case_and_cap"])
            self.assertEqual(row["scope"], e.classification(case, rule))
            stops = [(int(t["look"]), int(t["yes"]), int(t["open"])) for t in hist
                     if by(t) == (case, cap, rule)]
            self.assertEqual(tuple(t for t, _, _ in stops), s.looks(cap))
            self.assertEqual(sum(a+b for _, a, b in stops), n)
            self.assertEqual(sum(a for _, a, _ in stops), int(row["released"]))
            for k, prefix in enumerate(("yes", "open"), 1):
                self.assertEqual(sum(x[k] for x in stops[:-1]), int(row["early_"+prefix]))
                self.assertEqual(stops[-1][k], int(row["cap_"+prefix]))
            self.assertEqual(int(row["combined"])+int(row["wrong_anywhere"]), int(row["released"]))
            self.assertLessEqual(int(row["wrong_anywhere"]), int(row["miss_on_release"]))
            total = sum(t*(a+b) for t, a, b in stops)
            sq = sum(t*t*(a+b) for t, a, b in stops)
            self.assertEqual((total, sq), (int(row["total_sessions"]), int(row["sum_squared_sessions"])))
            se = sqrt((sq-total*total/n)/(n-1)/n)
            for key, x in (("mean_sessions", total/n), ("mcse_sessions", se),
                           ("mean_attempts", total*8/n), ("saved_percent", 100*(1-total/(n*cap)))):
                self.assertAlmostEqual(float(row[key]), x, delta=.000051)
            base = indexed[case, cap, "fixed"]
            self.assertEqual(base["seed"], row["seed"])
            self.assertEqual(int(row["combined"])-int(base["combined"]),
                             int(row["only_this_combined"])-int(row["only_fixed_combined"]))
            if rule == "completion":
                self.assertEqual(base["released"], row["released"])
                self.assertEqual(int(row["only_fixed_combined"]), 0)
            if rule == "fixed":
                self.assertEqual(total, cap*n)
            if rule == "stable":
                self.assertEqual(int(row["early_open"]), 0)

    def test_stress(self):
        rows = {(r["case"], r["rule"]): r for r in table("outcomes.csv") if r["cap"] == "420"}
        self.assertEqual(rows["reversal", "stable"]["wrong_anywhere"], "5000")
        self.assertEqual(rows["reversal", "fixed"]["released"], "0")
        self.assertEqual(rows["switch", "completion"]["combined"], "4985")
        self.assertEqual(rows["switch", "stable"]["combined"], "4989")


if __name__ == "__main__":
    unittest.main()
