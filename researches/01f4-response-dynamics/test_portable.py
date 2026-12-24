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
from response import JOINTS, N, FAMILIES, PITCH


def synth():
    # A separate construction, only previous synthetic input and the latent state.
    u = [0.0 if i < 95 or i > 385 else ((37*i + i*i) % 97 - 48)/8 for i in range(N)]
    def lag(i, d):
        return u[max(i-d, 0)]
    a, b = 0.0, 0.0
    s = []
    for i in range(N):
        a = (3*a + lag(i,1))/4
        b = (b + lag(i,2))/2
        s.append([lag(i,3), a, b, PITCH*round(a/PITCH), 0.0, 0.0])
    return s, [[x]*4+[0.,0.] for x in u]


class ParquetCheck(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.home = Path(td.name)
        self.app = self.home/'SO101-01F4.py'
        self.app.write_text(build(), encoding="utf-8")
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
        s,u = synth()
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
        return out

    def test_roundtrip(self):
        out = self.read(True)
        self.assertTrue(out['sources_stable_on_reread'])
        self.assertEqual(out['increments'],447)
        for key,f in zip(JOINTS,FAMILIES):
            axis = out['joints'][key]
            self.assertEqual(axis['forward']['best'],[f])
            self.assertEqual(axis['guard12']['best'],[f])
            self.assertLess(axis['full'][f]['rel'],1.e-5)
        for key in JOINTS[4:]:
            self.assertEqual(out['joints'][key]['status'],'support_only')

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
