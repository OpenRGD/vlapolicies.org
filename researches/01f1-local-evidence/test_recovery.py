"""Temporary offline examples. No installed robot software or hardware needed."""
import io
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

import archive as a
import audit as reader


def snapshot(path):
    return {f.relative_to(path): (f.stat().st_size, f.stat().st_mtime_ns, a.sha(f.read_bytes()))
            for f in path.rglob("*") if not f.is_symlink() and f.is_file()}


def demo_arm():
    return {k: {"id": i, "homing_offset": 0, "drive_mode": 0, "range_min": 1, "range_max": 2}
            for i, k in enumerate(reader.JOINTS, 1)}


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = reader.Tree(self.root)
        self.ref = {"cache": "cache", "work": "lab"}
        self.arm = "cache/calibration/"+reader.NAMES["follower"]

    def put(self, rel, obj):
        path = self.root/rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(obj if isinstance(obj, bytes) else json.dumps(obj).encode())
        return path

    def scan(self, private=False):
        result = reader.recover(self.root, self.ref, private)
        for key in ("hardware_access", "hardware_authorized", "pilot_ready"):
            self.assertIs(result[key], False)
        self.assertEqual(result["policy_choice"], "WITHHELD")
        return result

    def test_absence_is_local(self):
        r = self.scan()
        self.assertEqual(r["calibration"]["leader"]["status"], "not_seen")
        self.assertEqual(r["datasets"][0]["status"], "not_seen")
        self.assertNotIn("local_digests", r)

    def test_role_hash_and_copy(self):
        raw = self.put(self.arm, demo_arm()).read_bytes()
        self.ref.update(follower=a.sha(raw), copy=["backup"])
        self.put("lab/backup/openrgd_follower.json", raw+b"\n")
        r = self.scan()
        self.assertEqual(r["calibration"]["follower"]["bytes_vs_reference"], "match")
        self.assertEqual(r["copies"][0]["follower"]["bytes_vs_reference"], "different")
        self.assertEqual(r["copies"][0]["follower"]["status"], "shape_ok")

    def test_calibration_variants(self):
        for fault in ("duplicate", "swapped", "range", "missing", "bool"):
            row = demo_arm()
            one, two = reader.JOINTS[:2]
            if fault == "duplicate":
                row[one]["id"] = 2
            elif fault == "swapped":
                row[one]["id"], row[two]["id"] = 2, 1
            elif fault == "range":
                row[one]["range_min"] = 2
            elif fault == "missing":
                del row[two]
            else:
                row[one]["id"] = True
            self.put(self.arm, row)
            self.assertEqual(self.scan()["calibration"]["follower"]["status"], "shape_anomaly")

    def test_invalid_json(self):
        for raw in (b'{"x":1,"x":1}', b'{"a":NaN}', b"{}", b"[]", b"INVALID"):
            self.put(self.arm, raw)
            self.assertIn(self.scan()["calibration"]["follower"]["status"],
                          ("malformed", "shape_anomaly"))

    def test_metadata_only(self):
        home = "cache/openrgd/so101-smoke/"
        self.put(home+"meta/info.json", dict(total_episodes=1, total_frames=448,
                 features={"action": {}, "observation.state": {}}))
        one = self.scan()["datasets"][0]
        self.assertTrue(one["reported_counts_match"])
        self.assertEqual(one["data_candidates"], 0)
        self.assertEqual(one["visual_features"], 0)
        self.assertFalse(one["content_verified"])

    def test_file_presence_is_not_content(self):
        home = "lab/datasets/so101-smoke/"
        self.put(home+"meta/info.json", dict(total_episodes=2, total_frames=420,
                 features={"camera": {"dtype": "video"}, "observation.state": {}, "action": {}}))
        self.put(home+"data/chunk-000/file-000.parquet", b"dummy")
        self.put(home+"videos/observation.images.front/chunk-000/file-000.mp4", b"dummy")
        self.put(home+"meta/episodes/chunk-000/file-000.parquet", b"dummy")
        out = self.scan()["datasets"][2]
        self.assertEqual([out[k] for k in ("data_candidates", "video_candidates",
                                          "episode_index_candidates", "visual_features")], [1]*4)
        self.assertFalse(out["synchronization_verified"] or out["reported_counts_match"])

    def test_untrusted_size_and_types(self):
        self.put("large", b" "*(reader.LIMIT+1))
        self.assertEqual(self.tree.get("large")[1], "file_limit")
        self.put("cache/openrgd/so101-smoke/meta/info.json", {"total_frames": True, "features": "bad"})
        self.assertIsNone(self.scan()["datasets"][0]["frames"])
        self.assertEqual(self.tree.get("cache")[1], "nonregular_skipped")

    def test_fifo_is_never_read(self):
        os.mkfifo(self.root/"pipe")
        self.assertEqual(self.tree.get("pipe")[1], "nonregular_skipped")

    def test_no_links_and_no_escape(self):
        self.put("real/file", b"value")
        (self.root/"link").symlink_to(self.root/"real")
        (self.root/"file").symlink_to(self.root/"real/file")
        for path in ("link/file", "file"):
            self.assertEqual(self.tree.get(path)[1], "symlink_skipped")
        for path in ("../outside", "/absolute", "a//b", "..", "p/./q"):
            self.assertEqual(self.tree.get(path)[1], "invalid_path")
        with self.assertRaises(reader.Skip):
            reader.Tree(self.root/"link")
        with self.assertRaises(reader.Skip):
            reader.Tree(Path("/proc"))

    def test_git_is_data_only(self):
        rev = "1"*40
        self.put("repo/.git/HEAD", b"ref: refs/heads/example\n")
        self.put("repo/.git/refs/heads/example", rev.encode())
        self.assertEqual(reader.checkout(self.tree, "repo", True)["revision"], rev)
        (self.root/"repo/.git/refs/heads/example").unlink()
        self.put("repo/.git/packed-refs", (rev+" refs/heads/example\n").encode())
        self.assertEqual(reader.checkout(self.tree, "repo", True)["revision"], rev)
        self.assertNotIn("revision", reader.checkout(self.tree, "repo", False))
        self.put("repo/.git/HEAD", b"ref: refs/heads/../../outside\n")
        self.assertEqual(reader.checkout(self.tree, "repo", False)["status"], "unresolved")

    def test_not_executable(self):
        src = reader.SOURCES[0]
        self.put("lab/lerobot/src/"+src, b"raise RuntimeError('never import')")
        self.ref["sources"] = {src: "0"*64}
        self.put("lab/lerobot/pyproject.toml", b'[project]\nversion = "1.2.3.dev0"\n')
        check = self.scan()["lerobot"]
        self.assertEqual(check["sources"]["different"], 1)
        self.assertEqual(check["declared"], "1.2.3.dev0")

    def test_models_not_loaded(self):
        base = "lab/lerobot/outputs/train/secret-run/checkpoints/"
        self.put(base+"0001/pretrained_model/config.json", {"type": "act"})
        self.put(base+"0001/pretrained_model/model.safetensors", b"not a model")
        self.put(base+"0002/pretrained_model/config.json", {"type": "smolvla"})
        (self.root/base/"last").symlink_to("0001")
        report = self.scan()
        self.assertEqual(report["checkpoint_files"], {"act_candidate": 1, "smolvla_config_only": 1})
        self.assertNotIn("secret-run", json.dumps(report))
        self.assertEqual(report["inspection_warnings"]["symlink_skipped"], 1)

    def test_prior_is_only_a_file(self):
        path = self.put("lab/reports/prearm/robot-follower.json",
                        dict(readiness={"arm_allowed": True},
                             findings=[dict(observation_status="OBSERVED_MISMATCH")]))
        self.ref["prior_observation"] = a.sha(path.read_bytes())
        rec = self.scan()["historical_records"]["counts"]
        self.assertEqual(rec, {"records": 1, "records_with_mismatch": 1, "reference_matches": 1})

    def test_limits(self):
        self.tree.remaining = 0
        self.assertEqual(self.tree.get("unused")[1], "inspection_limit")

    def test_cli_aggregate_and_unchanged_sources(self):
        raw = self.put(self.arm, demo_arm()).read_bytes()
        before = snapshot(self.root)
        args = [sys.executable, "-I", "-B", "-S", reader.__file__, "--home", str(self.root),
                "--cache", "cache", "--work", "lab"]
        out = subprocess.check_output(args, timeout=10).decode()
        self.assertNotIn(str(self.root), out)
        self.assertNotIn(a.sha(raw), out)
        self.assertNotIn("homing_offset", out)
        self.assertNotIn("openrgd_follower", out)
        self.assertIn(a.sha(raw), subprocess.check_output(args+["--private"], timeout=10).decode())
        self.assertEqual(before, snapshot(self.root))


class Archives(unittest.TestCase):
    def test_reject_unsafe_and_malformed(self):
        z = io.BytesIO()
        with ZipFile(z, "w") as w:
            w.writestr("../outside", b"never extract")
        with self.assertRaises(ValueError):
            a.members(z.getvalue())
        with self.assertRaises(ValueError):
            a.decode(b'{"a":1,"a":2}')

    def test_manifest(self):
        data = {"entry": b"data"}
        self.assertEqual(a.check_manifest(data, {"entry": a.sha(b"data")}), 1)
        with self.assertRaises(ValueError):
            a.check_manifest(data, {"entry": a.sha(b"other")})
        with self.assertRaises(ValueError):
            a.check_manifest(data, {})

    def test_independent_bundle_order(self):
        f = {"a/x": b"2", "a.x": b"3"}
        expected = a.sha(("a/x\0"+a.sha(b"2")+"\na.x\0"+a.sha(b"3")+"\n").encode())
        self.assertEqual(a.bundle_digest(f), expected)

    def test_complete_links_and_corruption(self):
        src = {"description": b"fixture"}
        h = a.bundle_digest(src)
        r = {"source": {"bundle_sha256": h}}
        c = {"case": "fixture"}
        s = {"source_commitments": {"commissioned_actuation_profile_sha256": a.payload(c),
                                    "reconciled_readiness_sha256": a.payload(r)}}
        s["profile_sha256"] = a.payload(s)
        v = {"source_commitments": {"grounded_runtime_safety_profile_sha256": a.payload(s)}}
        v["profile_sha256"] = a.payload(v)
        refs = {"reconciled_readiness_canonical_payload_sha256": a.payload(r)}
        for name, obj in (("safety", s), ("validation", v)):
            refs["grounded_runtime_"+name+"_self_profile_sha256"] = obj["profile_sha256"]
            refs["grounded_runtime_"+name+"_canonical_payload_sha256"] = a.payload(obj)
        p = {"source_commitments": refs, "canonical_source": {"bundle_sha256": h,
             "source_file_sha256": {"description": a.sha(b"fixture")}}}
        digest = a.payload(p)
        binding = dict(projection_id="sha256:"+digest, projection_payload_sha256=digest)
        p.update(binding)
        link = {"projection_binding": binding}
        args = [src, {"description": "description"}, r, c, s, v, p, link, link]
        out = a.check_chain(*args)
        self.assertTrue(out["consistent_references"])
        self.assertFalse(out["observation_authenticated"] or out["hardware_authorized"])
        for i in (0, 2, 3, 4, 5, 6):
            other = args.copy()
            other[i] = dict(args[i], extra=b"edit" if i == 0 else "edit")
            with self.assertRaises(ValueError):
                a.check_chain(*other)
        with self.assertRaises(ValueError):
            a.check_chain(*args[:-1], {"projection_binding": dict(binding, projection_id="wrong")})


if __name__ == "__main__":
    unittest.main()
