"""Integration checks of the assembled file on inert, temporary local Parquets."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import tempfile
import unittest
from unittest.mock import patch

from examples import simulated_columns
from pack import build
from trajectory import JOINTS, N, characterize


def digest(root):
    return {f: (hashlib.sha256(f.read_bytes()).digest(), f.stat().st_mtime_ns)
            for f in root.rglob("*") if not f.is_symlink() and f.is_file()}


class Local(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.py"
            path.write_text(build(), encoding="utf-8")
            cls.m = runpy.run_path(str(path))
        cls.pa, cls.pq = cls.m["libraries"]()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        root = self.home / self.m["ROOT"]
        self.info = root / "meta/info.json"
        self.data = root / "data/chunk-000/file-000.parquet"
        self.meta = root / "meta/episodes/chunk-000/file-000.parquet"
        for path in (self.info, self.data, self.meta):
            path.parent.mkdir(parents=True, exist_ok=True)
        self.config = {"total_episodes": 1, "total_frames": N, "fps": 30,
                       "features": {key: {"names": [j + ".pos" for j in JOINTS],
                                          "shape": [6], "dtype": "float32"}
                                    for key in ("action", "observation.state")}}
        self.info.write_text(json.dumps(self.config))
        self.index = {"dataset_from_index": [0], "dataset_to_index": [N],
                      "episode_index": [0], "length": [N],
                      "data/chunk_index": [0], "data/file_index": [0],
                      "meta/episodes/chunk_index": [0], "meta/episodes/file_index": [0],
                      "tasks": [["private-task-do-not-return"]]}
        self.write(self.index, self.meta)
        s, a = simulated_columns()
        self.rows = {"observation.state": self.pa.array(s, self.pa.list_(self.pa.float32(), 6)),
                     "action": self.pa.array(a, self.pa.list_(self.pa.float32(), 6)),
                     "episode_index": [0]*N, "frame_index": list(range(N)),
                     "index": list(range(N)), "task_index": [0]*N,
                     "timestamp": self.pa.array([i/30 for i in range(N)], self.pa.float32())}
        self.write(self.rows, self.data)

    def write(self, records, path):
        self.pq.write_table(self.pa.table(records), path, row_group_size=87)

    def run_reader(self, ok=False):
        before = digest(self.home)
        r = self.m["inspect_episode"](self.home)
        self.assertEqual(before, digest(self.home))
        encoded = json.dumps(r, allow_nan=False)
        for k in ("private-task", str(self.home), "sha256", ".parquet", "openrgd", "raw_rows"):
            self.assertNotIn(k, encoded)
        self.assertNotRegex(encoded, "[a-f0-9]{64}")
        self.assertEqual(r["status"], "described" if ok else "withheld", r)
        for k in ("pilot_ready", "hardware_access", "hardware_authorized",
                  "physical_rate_verified", "applied_action_verified", "coordinate_system_verified",
                  "synchronization_verified", "dataset_origin_verified", "calibration_checked"):
            self.assertIs(r[k], False)
        for k in ("physical_tracking", "physical_latency", "physical_units"):
            self.assertIsNone(r[k])
        self.assertEqual(r["policy_choice"], "WITHHELD")
        if not ok:
            self.assertNotIn("joints", r)
        return r

    def test_valid(self):
        r = self.run_reader(True)
        self.assertEqual(r["checks"]["review"], [])
        self.assertTrue(r["checks"]["timestamps"]["exact_f32_grid"])
        self.assertFalse(r["checks"]["timestamps"]["exact_f64_grid"])
        original = characterize(self.rows["observation.state"].to_pylist(),
                                self.rows["action"].to_pylist())
        for k, v in original.items():
            self.assertEqual(r[k], v)

    def test_private_page(self):
        html = self.m["inspect_episode"](self.home, html=True)
        self.assertNotIn(str(self.home), html)
        self.assertNotIn("private-task", html)
        payload = json.loads(html.split('id="data">')[1].split('</script>')[0])
        self.assertEqual(len(payload["ref"]), 64)
        self.assertEqual(payload["report"], self.run_reader(True))
        self.assertEqual(payload["state"], self.rows["observation.state"].to_pylist())

    def test_changed_during_analysis(self):
        def changed(s, a):
            self.info.write_text(json.dumps(self.config, indent=1))
            return characterize(s, a)
        with patch.dict(self.m["inspect_episode"].__globals__, {"characterize": changed}):
            # This fixture deliberately mutates an input, so it cannot use
            # run_reader()'s unchanged-fixture assertion.
            r = self.m["inspect_episode"](self.home)
        self.assertEqual((r["status"], r["reason"]), ("withheld", "input_changed"))
        self.assertNotIn("joints", r)

    def test_wrong_rate(self):
        self.config["fps"] = 25
        self.info.write_text(json.dumps(self.config))
        self.assertEqual(self.run_reader()["reason"], "different_nominal_rate")

    def test_visual(self):
        self.config["features"]["camera"] = {"dtype": "video"}
        self.info.write_text(json.dumps(self.config))
        self.assertIn("no_visual_features_declared", self.run_reader()["review"])

    def test_swapped_labels(self):
        self.config["features"]["action"]["names"].reverse()
        self.info.write_text(json.dumps(self.config))
        self.assertIn("expected_labels", self.run_reader()["review"])

    def test_frame_and_index(self):
        for k in ("frame_index", "index", "task_index", "episode_index"):
            x = dict(self.rows)
            x[k] = list(x[k])
            x[k][20] += 1
            self.write(x, self.data)
            self.run_reader()

    def test_bounds_and_file(self):
        for k in self.index:
            if k != "tasks":
                x = dict(self.index)
                x[k] = [x[k][0]+1]
                self.write(x, self.meta)
                self.run_reader()

    def test_timestamp(self):
        for t in (float("nan"), -1, 29/30, 30.75/30):
            self.rows["timestamp"] = [i/30 for i in range(N)]
            self.rows["timestamp"][30] = t
            self.write(self.rows, self.data)
            self.run_reader()

    def test_values(self):
        for value in (None, [1.]*5, [float("nan")]*6):
            self.rows["action"] = [[0.]*6]*(N-1) + [value]
            self.write(self.rows, self.data)
            self.run_reader()

    def test_unavailable_decoder(self):
        with patch.dict("sys.modules", {"pyarrow": None}):
            self.assertIn("pyarrow_unavailable", self.run_reader()["reason"])

    def test_ambiguous(self):
        self.meta.with_name("file-001.parquet").write_bytes(self.meta.read_bytes())
        self.run_reader()

    def test_truncated(self):
        self.data.write_bytes(self.data.read_bytes()[:-10])
        self.run_reader()

    def test_alias(self):
        self.data.unlink()
        self.data.symlink_to(self.meta)
        self.run_reader()

    def test_fifo(self):
        self.data.unlink()
        os.mkfifo(self.data)
        self.run_reader()

    def test_missing_and_oversize(self):
        self.info.unlink()
        self.assertEqual(self.run_reader()["reason"], "info_not_seen")
        self.info.write_bytes(b"0" * (self.m["LIMIT"]+1))
        self.assertEqual(self.run_reader()["reason"], "info_file_limit")

    def test_duplicate_keys(self):
        self.info.write_text('{"fps":30,"fps":30}')
        self.assertEqual(self.run_reader()["reason"], "info_malformed")
