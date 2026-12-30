"""Reuse the 01F.6 isolated Linux/Parquet harness and all negative cases."""
from pathlib import Path
import runpy
import sys
import pack as pack7
import predict as p
import diagnostics
from experiments import construct


def previous_harness():
    prev = Path(__file__).resolve().parents[1]/'01f6-residual-coverage'
    sys.path.insert(0,str(prev))
    original = sys.modules.pop('pack')
    try:
        return runpy.run_path(str(prev/'test_portable.py'))['ParquetCheck']
    finally:
        sys.modules['pack'] = original
        sys.path.pop(0)


class Portable(previous_harness()):
    def setUp(self):
        super().setUp()
        self.app.unlink()
        self.app = self.home/'SO101-01F7.py'
        self.app.write_bytes(pack7.build().encode())

    def read(self, ok=False):
        result = super().read(ok)
        if not ok:
            for field in ('full447','forward','guard12'):
                self.assertNotIn(field,result)
        return result

    def test_roundtrip(self):
        out = self.read(True)
        self.assertEqual(out['study'],'VLA-POLICIES-01F.7')
        self.assertEqual(out['procedure'],'residual_forward_v1')
        self.assertTrue(out['sources_stable_on_reread'])
        self.assertFalse(out['new_episode_tested'])
        self.assertEqual(out['increments'],447)
        self.assertEqual(out['support_only'],{j:[0,0] for j in p.JOINTS[4:]})
        self.assertEqual(out['model_order'],list(p.ORDER))
        self.assertFalse(out['series_shifted'])
        self.assertEqual(out['new_trials'],0)
        data = construct('rounded_fraction')
        prior = diagnostics.analyze(*data,anchor=(3,.5))
        self.assertEqual(out['pool_size_2_3_4'],prior['pool_size_2_3_4'])
        for key in p.JOINTS[:4]:
            z = prior['joints'][key]['paired']
            for name,col in [('guard12','I12'),('forward','I')]:
                cell = out[name]['per_joint'][key]
                self.assertEqual(cell['n'],16*z['blocks'])
                self.assertEqual(cell['state_fraction'],z['state_fraction'])
                self.assertEqual([cell[k][0] for k in ('rel','rms_q','r1')],z[col][:3])
        self.assertLess(out['guard12']['macro'][2],out['guard12']['macro'][0])
