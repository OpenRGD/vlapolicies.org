"""Standard library checks for the causal counterexamples and source reader."""
from fractions import Fraction
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bindings import check, manifest, select
from experiment import (ANCHOR, GRID, N, Channel, clock_example, curve, examples_csv,
                        f32, signal, simulate, winners)


class Experiments(unittest.TestCase):
    def peak(self, kind, mode):
        return winners(curve(*simulate(kind, mode)))

    def test_grid(self):
        self.assertEqual((len(ANCHOR), ANCHOR[0], ANCHOR[-1]), (423, 12, 434))
        self.assertEqual((min(ANCHOR) + min(GRID), max(ANCHOR) + max(GRID)), (0, 446))
        self.assertEqual(len(GRID), 25)

    def test_next(self):
        for kind in ("smooth", "step"):
            self.assertEqual(self.peak(kind, "next_read"), [1])

    def test_queues(self):
        for kind in ("smooth", "step"):
            self.assertEqual(simulate(kind, "queue_before_update"), simulate(kind, "queue_after_update"))
            self.assertEqual(self.peak(kind, "queue_before_update"), [3])

    def test_distinct_hidden_states(self):
        a,b = Channel("queue_before_update"), Channel("queue_after_update")
        self.assertEqual(a.read(), b.read())
        a.send(1)
        b.send(1)
        self.assertNotEqual(a.value, b.value)
        self.assertEqual(a.read(), b.read())

    def test_gradual(self):
        self.assertEqual(self.peak("smooth","gradual"), [3])
        self.assertEqual(self.peak("step","gradual"), [1])
        for kind in ("smooth","step"):
            s,a = simulate(kind, "gradual")
            self.assertEqual(next(i for i,v in enumerate(s) if v),
                             1+next(i for i,v in enumerate(a) if v))

    def test_different_signals_same_maximum(self):
        self.assertNotEqual(simulate("smooth","gradual")[0], simulate("smooth","queue_before_update")[0])
        self.assertEqual(self.peak("smooth","gradual"), self.peak("smooth","queue_before_update"))

    def test_no_signal(self):
        self.assertEqual(winners(curve([0]*N, signal("step"))), [])

    def test_ties(self):
        self.assertEqual(winners([.1]*25),list(GRID))
        with self.assertRaises(ValueError):
            winners([.1])

    def test_same_row(self):
        a = signal("step")
        self.assertEqual(winners(curve(a,a)),[0])

    def test_reverse_direction(self):
        s,a = simulate("step","queue_before_update")
        self.assertEqual(winners(curve(a,s)),[-3])

    def test_reject_short(self):
        with self.assertRaises(ValueError):
            curve([0]*(N-1),[0]*N)

    def test_distinct_clocks_identical_stamps(self):
        a, b = clock_example(170), clock_example(200)
        self.assertEqual((len(a),len(b)),(448,448))
        self.assertNotEqual(a[-1][0],b[-1][0])
        self.assertEqual([x[1] for x in a], [x[1] for x in b])
        self.assertEqual(a[-1][1],f32(14.9))
        self.assertEqual(len(clock_example(0)),450)

    def test_duration_gate(self):
        self.assertEqual(clock_example(200)[-1][0],Fraction(149894,10000))
        with self.assertRaises(ValueError):
            clock_example(-1)

    def test_sources(self):
        pins = manifest()
        a,b = [pins[k]["sha256"] for k in ("tag_061","aug_main")]
        self.assertEqual((len(a),len(b)),(21,22))
        self.assertEqual(sum(a[path]==b.get(path) for path in a),14)
        self.assertEqual(a["src/lerobot/datasets/dataset_writer.py"],b["src/lerobot/datasets/dataset_writer.py"])
        self.assertNotEqual(a["src/lerobot/scripts/lerobot_record.py"],b["src/lerobot/scripts/lerobot_record.py"])

    def test_file_changes(self):
        with tempfile.TemporaryDirectory() as d:
            fn=Path(d)/"sample"
            with patch("bindings.manifest", return_value={"ref":{"sha256":{"sample":hashlib.sha256(b"A").hexdigest()}}}):
                with self.assertRaises(ValueError):
                    select(d,"ref")
                fn.write_bytes(b"A")
                self.assertEqual(select(d,"ref"),{"sample":"A"})
                fn.write_bytes(b"B")
                with self.assertRaises(ValueError):
                    select(d,"ref")

    def test_csv(self):
        self.assertEqual((Path(__file__).parent/"synthetic.csv").read_bytes(), examples_csv().encode())
