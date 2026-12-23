"""Synthetic analytical and negative controls. Never read a real home."""
import json
import math
import unittest

import examples
from notebook import render
from trajectory import N, JOINTS, characterize, compare_shapes, describe, p95


class Descriptors(unittest.TestCase):
    def setUp(self):
        self.s, self.a = examples.simulated_columns()

    def test_constant(self):
        s = describe([7.] * N, 30)
        self.assertEqual((s["span"], s["flat"], s["flat_run_frames"]), (0, 447, 448))
        for key in ("min_step", "peak_step_end", "up_med", "down_med"):
            self.assertIsNone(s[key])

    def test_constant_pair_is_undefined(self):
        s = compare_shapes([1.] * N, list(range(N)))
        self.assertEqual(s["delta_r"], [None]*5)
        self.assertIsNone(s["shape_mae"])

    def test_linear(self):
        s = describe(list(range(N)), 30)
        self.assertEqual((s["v95"], s["vmax"], s["a_rms"]), (30, 30, 0))
        self.assertEqual((s["up"], s["flat"], s["down"]), (447, 0, 0))

    def test_constant_slope_correlation_undefined(self):
        s = compare_shapes(list(range(N)), list(range(N)))
        self.assertEqual(s["shape_mae"], 0)
        self.assertEqual(s["delta_r"], [None] * 5)

    def test_quadratic(self):
        s = describe([i*i for i in range(N)], 30)
        self.assertEqual((s["a95"], s["amax"], s["a_rms"]), (1800, 1800, 1800))
        self.assertEqual(s["peak_step_end"], N - 1)

    def test_reversal_through_hold(self):
        x = describe([0, 1, 1, 1, 0, 0, 2, 2], 30)
        self.assertEqual((x["turns"], x["flat_run_frames"], x["travel"], x["net"]),
                         (2, 3, 4, 2))
        self.assertEqual((x["up_med"], x["down_med"]), (1.5, 1))

    def test_nearest_rank(self):
        self.assertEqual(p95(list(range(1, 448))), 425)
        self.assertEqual(p95([1]*5 + [0]*95), 0)

    def test_shift_both_signs(self):
        q = [float((i * 13 + i**2) % 17) for i in range(N)]
        later = [q[0]] + q[:-1]
        scores = compare_shapes(later, q)["delta_r"]
        self.assertEqual(scores[3], 1)
        self.assertLess(scores[2], 1)
        self.assertEqual(compare_shapes(q, later)["delta_r"][1], 1)

    def test_margin_no_wrap(self):
        x = [0.] * N
        x[0] = 3
        x[-1] = -1
        self.assertEqual(compare_shapes(x, x)["delta_r"], [None] * 5)

    def test_affine_invariance(self):
        q = [float(i**2) for i in range(N)]
        s = compare_shapes([2*i + 10 for i in q], q)
        self.assertEqual(s["shape_mae"], 0)
        self.assertEqual(s["delta_r"][2], 1)
        self.assertEqual(compare_shapes([-i for i in q], q)["delta_r"][2], -1)

    def test_analytical_example(self):
        x = characterize(self.s, self.a)["joints"]["shoulder_pan"]
        for key in ("state", "action"):
            self.assertEqual((x[key]["travel"], x[key]["span"]), (3, 1))
        self.assertEqual((x["state"]["flat"], x["action"]["flat"]), (339, 15))
        self.assertGreater(x["state"]["vmax"], 3.9*x["action"]["vmax"])

    def test_support(self):
        r = characterize(self.s, self.a)
        self.assertEqual((r["frames"], r["increments"], r["second_differences"],
                          r["pairs_per_offset"]), (448, 447, 446, 443))
        self.assertEqual(list(r["joints"]), list(JOINTS))
        for key in ("state", "action"):
            self.assertEqual(sum(r["changed_axes_histogram"][key]), 447)
        for pair in r["joints"].values():
            m = pair["pair"]["sign_table"]
            self.assertEqual(sum(map(sum, m)), 447)
            self.assertEqual(sum(m[1]), pair["action"]["flat"])
            self.assertEqual(sum(v[1] for v in m), pair["state"]["flat"])
            for key in ("state", "action"):
                self.assertEqual(sum(pair[key][k] for k in ("up", "flat", "down")), 447)

    def test_bad_values(self):
        for v in [math.nan, math.inf, None, "1", True, 1e200, 1e-200, 2**53]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.s[-1][-1] = v
                characterize(self.s, self.a)

    def test_bad_shape(self):
        with self.assertRaises(ValueError):
            characterize(self.s[:-1], self.a)
        self.a[-1].append(2)
        with self.assertRaises(ValueError):
            characterize(self.s, self.a)

    def test_synthetic_page(self):
        r, s, a = examples.demo()
        page = render(r, s, a)
        self.assertNotIn("__PAYLOAD__", page)
        self.assertNotIn("https://", page)
        self.assertIn("default-src 'none'", page)
        data = json.loads(page.split('id="data">')[1].split('</script>')[0])
        self.assertEqual((data["report"], data["state"], data["action"]), (r, s, a))
        self.assertIsNone(data["ref"])
        with self.assertRaises(ValueError):
            render(r, s, a, "fake")
