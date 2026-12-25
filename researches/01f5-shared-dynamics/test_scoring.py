"""Independent controls, time support, identifiability and regression checks."""
import hashlib
import math
from pathlib import Path
import unittest

from controls import construct, generate, reports, table
from pack import build
import scoring as s
import response as old

SMALL = s.Grid((8, 12, 16, 19, 20, 24, 28, 32, 33, 40), (0.25, 0.5, 0.75))
HERE = Path(__file__).resolve().parent


class Core(unittest.TestCase):
    def test_artifact(self):
        src = build()
        self.assertEqual(hashlib.sha256(src.encode()).hexdigest(),
                         "0fb5e96de6fa0c991b8ae2ca9f84396feac10e2e57cb548350a0fc8580e2d714")
        self.assertNotIn("import response", src)
        self.assertNotIn("import lerobot", src)
        self.assertIn("REFERENCE = None", src)
        for ref in ((0, 0.5), (1.11, 0.5), (1.5, 1), (2, float('nan'))):
            with self.assertRaises(ValueError):
                build(ref)

    def test_family_sizes_and_integral_subset(self):
        g = s.Grid()
        self.assertEqual([len(g.subsets[k]) for k in ("I", "F", "DG")], [504, 3738, 462])
        self.assertEqual([g.grid[i] for i in g.subsets["DG"]], old.parameters("DG"))

    def test_first_fractional_tap(self):
        u = [2.0]*25 + [3.0]*(s.N-25)
        p = s.latent(s.drive(u, 1.25), 0.5)
        self.assertEqual(p[:26], [0.0]*26)
        self.assertEqual(p[26:28], [0.375, 0.6875])

    def test_impulse_mass_and_centroid(self):
        u = [0.0, 1.0] + [0.0]*(s.N-2)
        for d, a in [(1.0, 0.5), (2.375, 0.25), (11.875, 0.75), (12.0, 0.5)]:
            p = s.latent(s.drive(u, d), a)
            self.assertAlmostEqual(sum(p), 1.0, places=12)
            self.assertAlmostEqual(sum((i-1)*v for i, v in enumerate(p)), d+(1-a)/a, places=12)

    def test_two_independent_simulators(self):
        _, matrix = construct("shared_fraction")
        u = [r[0] for r in matrix]
        for d in (1, 1.125, 3.625, 11.875, 12):
            for a in (0.025, 1/3, 0.875):
                p = s.latent(s.drive(u, d), a)
                r = generate(u, d, a)
                self.assertLess(max(abs(v-w) for v, w in zip(p, r)), 1.e-13)
                if d == int(d):
                    self.assertEqual(p, old.rollout(u, int(d), a))
                    self.assertEqual(s.observe(p), old.rollout(u, int(d), a, True))

    def test_quantization_does_not_close_loop(self):
        p = s.latent(s.drive([0.0]+[s.PITCH]*(s.N-1), 1), 0.25)
        rounded = s.observe(p)
        self.assertEqual(rounded[:5], [0.0]*4+[s.PITCH])
        self.assertAlmostEqual(p[4], (1-0.75**3)*s.PITCH, places=15)
        self.assertEqual(s.observe([0.5*s.PITCH, 1.5*s.PITCH]), [0., 2*s.PITCH])

    def test_normalization_and_ties(self):
        self.assertEqual(s.combine([[0, 2], [2, 0]]), [1, 1])
        self.assertEqual(s.macro([4., 900.], [1., 100.]), s.number(math.sqrt(6.5)))
        self.assertIsNone(s.macro([0., 9.], [0., 100.]))
        self.assertEqual(SMALL.fit([1.0]*len(SMALL.grid), "FQ"), 0)
        self.assertEqual(s.winners([None]*8), [])
        self.assertEqual(s.winners([0.1]*8), list(s.MODELS))

    def test_axis_order_and_support(self):
        y, u = construct("shared_fraction")
        for r in y:
            r[1] = 0.
        with self.assertRaises(s.InsufficientSupport):
            s.analyze(y, u, SMALL)
        for bad in (math.inf, math.nan, True):
            y[7][0] = bad
            with self.assertRaises(ValueError):
                s.analyze(y, u, SMALL)

    def test_no_future_or_peer_target_leak(self):
        y, u = construct("individual_fraction")
        axes = [s.Axis(v, w, SMALL) for v, w in list(zip(zip(*y), zip(*u)))[:4]]
        b = 191
        for gap in (0, 12):
            end = b-gap
            before = s.paired(axes, SMALL, [(b, (0, 1, 2, 3))], gap)
            altered = list(axes[2].ds)
            altered[end:] = [77.0]*(s.STEPS-end)
            other = [0.]
            for value in altered:
                other.append(other[-1]+value)
            other[:end+1] = [row[2] for row in y[:end+1]]
            changed = s.Axis(other, axes[2].u, SMALL)
            for q in (True, False):
                self.assertEqual(axes[2].cost[q][end], changed.cost[q][end])
            after = s.paired([*axes[:2], changed, axes[3]], SMALL, [(b, (0, 1, 2, 3))], gap)
            self.assertEqual(before["shared_picks"], after["shared_picks"])
            self.assertEqual(before["per_joint"][0], after["per_joint"][0])
            self.assertNotEqual(before["per_joint"][2], after["per_joint"][2])
        u0 = list(axes[0].u)
        for i in range(b, s.N):
            u0[i] += 999
        self.assertEqual(s.drive(axes[0].u, 1.125)[:b], s.drive(u0, 1.125)[:b])

    def test_holdout_has_no_target_in_selection(self):
        y, u = construct("individual_fraction")
        axes = [s.Axis(v, w, SMALL) for v, w in list(zip(zip(*y), zip(*u)))[:4]]
        fit = s.full_fit(axes, SMALL)
        for j in range(4):
            scores = [sum(energy_raw[i] for energy_raw in
                          [ax.cost[False][s.STEPS] for m, ax in enumerate(axes) if m != j])
                      for i in range(len(SMALL.grid))]
            k = min(range(len(scores)), key=scores.__getitem__)
            ax = axes[j]
            expected = s.norm_error(s.energy(ax.errors(k)), ax.total)
            self.assertEqual(expected, fit["F"]["held_joint_rel"][j])

    def test_no_motion_during_holdout(self):
        data = [[float(i%2) if i < 13 else 0.0]*4+[0.0]*2 for i in range(s.N)]
        report = s.analyze(data, data, SMALL)
        for suffix in ("forward", "guard12"):
            self.assertEqual(report[suffix]["macro"], [None]*8)
            self.assertEqual(report[suffix]["best"], [])
            self.assertFalse(any(report[suffix]["all4_macro"]))

    def test_late_support_and_no_artificial_winner(self):
        y, u = construct("shared_integer")
        for data in (y, u):
            for row in data[:s.N-15]:
                row[:4] = [0.]*4
        z = s.analyze(y, u, SMALL)
        self.assertEqual(z["paired_support"]["by_pool_size_2_3_4"], [0, 0, 0])
        self.assertEqual(z["forward"]["best"], [])
        self.assertEqual(z["guard12"]["macro"], [None]*8)

    def test_unranked_reference_and_residuals(self):
        data = construct("rounded_fraction")
        r = s.analyze(*data, SMALL, anchor=(2.375, 0.5))
        ref = r.pop("retrospective_reference")
        self.assertFalse(ref["eligible_for_ranking"])
        self.assertEqual(r, s.analyze(*data, SMALL))
        self.assertLess(ref["rounded"]["full_macro"], 1.e-6)
        for row, counts in zip(r["forward"]["shared_F_residuals"], r["paired_support"]["per_joint"]):
            self.assertEqual(sum(v[0] for v in row["bands"]), counts[0]*16)

    def test_first_study_reproduced(self):
        y, u = construct("off_grid")
        a, b = [v[2] for v in y], [v[2] for v in u]
        ref = s.Axis(a, b, s.Grid()).reference()
        for gap, key in ((0, "forward"), (12, "guard12")):
            full, report = old.rolling(a, b, gap)
            dg = full["DG"]
            self.assertEqual(ref["fit"], [dg["lag"], dg["alpha"], dg["rel"]])
            self.assertEqual(ref[key], [report["blocks"], report["rel"]["DG"]])


class Constructed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = reports()

    def test_table(self):
        self.assertEqual(table(self.all), (HERE/"synthetic.csv").read_text(encoding="utf-8"))

    def test_known_parameters(self):
        for name, f, d in (("shared_integer", "I", 3.0), ("shared_fraction", "F", 2.375),
                           ("rounded_integer", "IQ", 3.0), ("rounded_fraction", "FQ", 2.375)):
            r = self.all[name]
            self.assertEqual(r["fit447"][f]["shared"][:2], [d, 0.5])
            for key in ("forward", "guard12"):
                self.assertIn(f+"_shared", r[key]["best"])
                self.assertLess(r[key]["macro"][s.MODELS.index(f+"_shared")], 1.e-6)

    def test_distinct_responses(self):
        r = self.all["individual_fraction"]
        self.assertEqual(r["forward"]["best"], ["F_individual"])
        self.assertGreater(r["forward"]["macro"][3], 0.5)
        self.assertEqual([z[:2] for z in r["fit447"]["F"]["individual"]],
                         [[1.25, 0.25], [2.875, 0.5], [3.625, 0.75], [4.125, 0.625]])

    def test_quantization_alias(self):
        self.assertEqual(construct("one_tick_A"), construct("one_tick_B"))
        self.assertEqual(self.all["one_tick_A"], self.all["one_tick_B"])
        self.assertEqual(self.all["one_tick_A"]["fit447"]["FQ"]["near"][0][0], 254)

    def test_misspecification(self):
        self.assertEqual(self.all["off_grid"]["forward"]["best"], ["F_shared"])
        self.assertEqual(self.all["shared_noisy"]["forward"]["best"], ["F_shared"])

    def test_interval_floor(self):
        for r in self.all.values():
            profile = r["profile447"]
            for lo, f, q in zip(profile["interval_lower_F"], profile["shared_F_grid"],
                               profile["shared_FQ_grid"]):
                self.assertGreaterEqual(f+2.e-6, lo)
                self.assertGreaterEqual(q+profile["rounding_cap"]+2.e-6, lo)

    def test_nested_fit_and_guard_coverage(self):
        for r in self.all.values():
            full = r["fit447"]
            for i, f in (("I", "F"), ("IQ", "FQ")):
                self.assertLessEqual(full[f]["shared"][2], full[i]["shared"][2])
                self.assertLessEqual(full[f]["individual_macro"], full[f]["shared"][2])
            n = sum(r["paired_support"]["by_pool_size_2_3_4"])
            for key in ("forward", "guard12"):
                self.assertEqual(sum(r[key]["omit_one_time_block"]), n)
