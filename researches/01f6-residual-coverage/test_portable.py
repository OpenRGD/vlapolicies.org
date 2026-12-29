"""Fresh Linux subprocesses with isolated HOME, synthetic files and no external checkout."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from pack import build
from diagnostics import JOINTS, N
from examples import construct


class ParquetCheck(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.home = Path(td.name)
        self.app = self.home/'SO101-01F6.py'
        self.app.write_text(build((3, 0.5)), encoding="utf-8")
        globals_ = runpy.run_path(str(self.app))
        self.pa, self.pq = globals_['libraries']()
        base = self.home/globals_['ROOT']
        self.d = base/'data/chunk-000/file-000.parquet'
        self.e = base/'meta/episodes/chunk-000/file-000.parquet'
        self.meta = base/'meta/info.json'
        for f in (self.d,self.e):
            f.parent.mkdir(parents=True)
        self.info = {"total_episodes":1, "total_frames":N, "fps":30,
                     "features":{k:{"shape":[6],"dtype":"float32",
                                    "names":[j+".pos" for j in JOINTS]}
                                 for k in ("action","observation.state")}}
        self.meta.write_text(json.dumps(self.info))
        self.write({"dataset_from_index":[0],"dataset_to_index":[N],"episode_index":[0],
                    "length":[N],"data/chunk_index":[0],"data/file_index":[0],
                    "meta/episodes/chunk_index":[0],"meta/episodes/file_index":[0],
                    "tasks":[["DO_NOT_EXPORT"]]},self.e)
        s,u = construct("rounded_fraction")
        pa = self.pa
        self.rows = {"observation.state":pa.array(s,pa.list_(pa.float32(),6)),
                     "action":pa.array(u,pa.list_(pa.float32(),6)),
                     "index":list(range(N)),"frame_index":list(range(N)),
                     "task_index":[0]*N,"episode_index":[0]*N,
                     "timestamp":pa.array([i/30 for i in range(N)],pa.float32())}
        self.write(self.rows,self.d)

    def write(self, records, f):
        self.pq.write_table(self.pa.table(records),f,row_group_size=87)

    def read(self, ok=False):
        def files():
            return {p:(sha256(p.read_bytes()).digest(),p.stat().st_mtime_ns)
                    for p in self.home.rglob('*') if not p.is_symlink() and p.is_file()}
        before = files()
        r = subprocess.run([sys.executable,'-I','-B','-S',str(self.app)], cwd=self.home,
                           env={**os.environ,'HOME':str(self.home)},capture_output=True,
                           text=True,timeout=60)
        self.assertEqual(before,files())
        self.assertEqual(r.returncode,0 if ok else 2,(r.stderr,r.stdout[:400]))
        self.assertEqual(len(r.stdout.splitlines()),1)
        for text in ('DO_NOT_EXPORT',str(self.home),'openrgd','sha256','.parquet','raw_rows'):
            self.assertNotIn(text,r.stdout)
        self.assertNotRegex(r.stdout,"[a-f0-9]{64}")
        out = json.loads(r.stdout)
        self.assertEqual(out["status"],"compared" if ok else "withheld")
        for key in ('hardware_access','hardware_authorized','pilot_ready','synchronization_verified',
                    'physical_rate_verified','dataset_origin_verified','applied_action_verified'):
            self.assertIs(out[key],False)
        self.assertIsNone(out['physical_latency'])
        self.assertEqual(out['policy_choice'],'WITHHELD')
        if not ok:
            self.assertNotIn('joints',out)
            self.assertNotIn('fixed_cross',out)
        return out

    def test_roundtrip(self):
        out = self.read(True)
        self.assertTrue(out['sources_stable_on_reread'])
        self.assertEqual(out['increments'],447)
        self.assertEqual(out['study'], 'VLA-POLICIES-01F.6')
        self.assertEqual(out['procedure'], 'residual_support_v1')
        self.assertEqual(out['reference_d_alpha'], [3,.5])
        self.assertTrue(out['reference_retrospective'])
        self.assertEqual(len(out['fixed_cross']), 6)
        for name in JOINTS[:4]:
            jr = out['joints'][name]
            self.assertEqual(len(jr['fixed']['acf']),6)
            self.assertEqual(sum(r[0] for r in jr['fixed']['phase']),447)
            self.assertEqual(jr['paired']['blocks'],26)
            self.assertLess(jr['paired']['F'][0],jr['paired']['fixed'][0])
        self.assertEqual(out['support_only'], {j: [0,0] for j in JOINTS[4:]})
        self.assertFalse(out['series_shifted'])
        self.assertFalse(out['physical_onset_verified'])

    def test_inadequate_support(self):
        self.rows['action'] = [[0.]*6 for i in range(N)]
        self.write(self.rows, self.d)
        self.assertEqual(self.read()['reason'], 'insufficient_axis_support')

    def test_nonfinite_or_wrong_shape(self):
        for v in ([float('nan')]*6, [0.]*5):
            self.rows['action'] = [v for i in range(N)]
            self.write(self.rows, self.d)
            self.read()

    def test_missing(self):
        self.meta.unlink()
        self.assertEqual(self.read()['reason'], 'info_not_seen')

    def test_after_first_read_change(self):
        impl = runpy.run_path(str(self.app))
        def changed(*args, **kwargs):
            self.meta.write_bytes(self.meta.read_bytes()+b" ")
            return {"joints": "MUST_NOT_LEAK"}
        entry = impl["inspect_episode"]
        entry.__globals__["analyze"] = changed
        result = entry(self.home)
        self.assertEqual(result["status"],"withheld")
        self.assertEqual(result["reason"],"input_changed")
        self.assertNotIn("joints",result)

    def test_argv_rejected(self):
        p = subprocess.run([sys.executable, "-I", "-B", "-S", str(self.app), "--device"],
                           env={**os.environ,"HOME":str(self.home)},capture_output=True,timeout=10)
        self.assertNotEqual(p.returncode,0)
        self.assertFalse(p.stdout)

    def test_duplicate(self):
        self.write(self.rows,self.d.with_name("file-001.parquet"))
        self.read()

    def test_out_of_order(self):
        self.rows['frame_index'][7]=0
        self.write(self.rows,self.d)
        self.read()

    def test_time_grid(self):
        self.rows['timestamp']=[i/30 for i in range(N)]
        self.write(self.rows,self.d)
        self.assertEqual(self.read()['reason'],'different_timestamp_grid')

    def test_renamed_joint(self):
        self.info['features']['action']['names'].reverse()
        self.meta.write_text(json.dumps(self.info))
        self.read()

    def test_symlink(self):
        f=self.home/'target'
        self.d.rename(f)
        self.d.symlink_to(f)
        self.read()
