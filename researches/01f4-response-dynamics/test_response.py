"""Small deterministic tests. All inputs are constructed here or in the prior studies."""
import hashlib
import json
import math
import unittest

import controls
from pack import build
import response as r

CHECKSUM = "2420b54a5bb8db99efbdc91c27087c79423b6f49f9e9825f2691de61ef53e76a"


class Fixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = controls.results()

    def test_matched_controls(self):
        for key,m in zip(("command_queue","gradual","mixed","rounded"),r.FAMILIES):
            x = self.rows[key]
            self.assertEqual(x["corr_peak_positive"],[3])
            self.assertEqual(min(r.FAMILIES,key=lambda k:x["full"][k]["rel"]),m)
            self.assertEqual(x["forward"]["best"],[m])
            self.assertEqual(x["guard12"]["best"],[m])
            self.assertLess(x["forward"]["rel"][m],1e-5)

    def test_different_queues_same_results(self):
        self.assertEqual(self.rows["command_queue"],self.rows["reading_queue"])

    def test_unknown_mechanism(self):
        x = self.rows["switch"]
        self.assertEqual(min(x["full"],key=lambda m:x["full"][m]["rel"]),"G")
        self.assertEqual(x["forward"]["best"],["DG"])
        self.assertGreater(self.rows["off_grid"]["forward"]["rel"]["DG"],0.05)

    def test_tail_and_ties(self):
        x = self.rows["last_burst"]
        self.assertEqual(x["guard12"]["blocks"],0)
        self.assertEqual(x["guard12"]["best"],[])
        self.assertEqual(x["forward"]["moving_blocks"],1)
        self.assertEqual(x["forward"]["best"],["D","DG"])
        self.assertEqual(x["forward"]["omit_score_block"][-1],1)

    def test_json(self):
        s = json.dumps(self.rows,allow_nan=False)
        self.assertNotIn("NaN",s)
        for x in self.rows.values():
            self.assertEqual(len(x["full"]["DG"]["rel_by_lag"]),11)
            self.assertEqual(len(x["full"]["D"]["rel_by_lag"]),12)
            self.assertEqual(sum(x["forward"]["omit_score_block"]),x["forward"]["blocks"])

    def test_table(self):
        self.assertEqual(controls.table(self.rows), (controls.Path(__file__).parent/
                         "synthetic.csv").read_text(encoding="utf-8"))


class Equations(unittest.TestCase):
    def test_pack(self):
        src = build()
        self.assertEqual(hashlib.sha256(src.encode()).hexdigest(),CHECKSUM)
        self.assertNotIn("import lerobot",src)
        self.assertNotIn("import serial",src)

    def test_distinct_classes(self):
        self.assertEqual([len(r.parameters(m)) for m in r.FAMILIES],[12,42,462,42])
        self.assertEqual(len(set(r.parameters("G")) & set(r.parameters("DG"))),0)
        self.assertIn(1/3,r.ALPHAS)
        self.assertNotIn(1,r.ALPHAS)

    def test_first_visible_response(self):
        u = [3.,3.,5.,5.,5.,5.]
        self.assertEqual(r.rollout(u,1,1.),[0,0,0,2,2,2])
        self.assertEqual(r.rollout(u,1,0.5),[0,0,0,1,1.5,1.75])
        self.assertEqual(r.rollout(u,2,0.5),[0,0,0,0,1,1.5])
        self.assertEqual(r.rollout(u,3,1.),[0,0,0,0,0,2])

    def test_causal(self):
        u = [float(i%7) for i in range(100)]
        for d,a,q in ((2,1,False),(1,1/3,False),(4,.4,False),(1,.5,True)):
            changed = [*u[:52],*([8]*48)]
            self.assertEqual(r.rollout(u,d,a,q)[:52+d],r.rollout(changed,d,a,q)[:52+d])

    def test_quantizer_no_feedback(self):
        u = [0.0]+[r.PITCH]*7
        self.assertEqual(r.rollout(u,1,0.25,True)[:5],[0.,0.,0.,0.,r.PITCH])
        self.assertLess(r.rollout(u,1,0.25)[4],r.PITCH)

    def test_no_validation_leak(self):
        u = [float(i%13) for i in range(101)]
        s = r.rollout(u,3,1.)
        # Change only the test targets. A re-fit to the test would prefer d = 7.
        different = s[:32] + r.rollout(u,7,1.)[32:]
        full, test = r.evaluate(different,u,"D",[(31,31,100)])
        self.assertEqual(full["lag"],7)
        expected = r.energy([x-y for x,y in zip(r.increments(s)[31:],
                                                 r.increments(different)[31:])])
        self.assertAlmostEqual(test[0],expected)
        self.assertGreater(test[0],0)

    def test_splits(self):
        ds,du = [1]*447,[1]*447
        for g in (0,12):
            b = r.held_blocks(ds,du,g)
            self.assertEqual(b[-1][-1],447)
            self.assertTrue(all(lo-t==g and hi-lo==16 for t,lo,hi in b))
            self.assertEqual(len({j for _,lo,hi in b for j in range(lo,hi)}),len(b)*16)
        self.assertEqual(r.held_blocks([0]*447,du),[])

    def test_excluded_axes(self):
        s = [[0.]*4+[i,i] for i in range(448)]
        out = r.compare_episode(s,s)
        self.assertTrue(all(x['status']=='support_only' for x in out['joints'].values()))
        self.assertEqual(out['joints']['gripper']['changes'],[447,447])
        self.assertFalse(out["series_shifted"])

    def test_unsupported(self):
        for z in (math.nan,math.inf,1e15,False):
            with self.assertRaises(ValueError):
                r.compare_episode([[z]*6]*448,[[0]*6]*448)
        with self.assertRaises(ValueError):
            r.compare_episode([[0]*6]*447,[[0]*6]*448)
        for d,a in ((0,.5),(1,0),(13,1),(3,1.1)):
            with self.assertRaises(ValueError):
                r.rollout([0,1,2],d,a)

    def test_events(self):
        ds,du = [0.]*40,[0.]*40
        ds[15],du[12] = -1.,1.
        self.assertEqual(r.starts(ds,du),{"quiet":[0,0,1,0,0],
              "isolated":[0,0,1,0,0],"opposite":1})
        du[14]=1.
        self.assertEqual(sum(r.starts(ds,du)["isolated"]),0)
        ds[15]=0.
        self.assertEqual(r.starts(ds,du)["quiet"][-1],1)

    def test_position_shift(self):
        u = [float(i%11) for i in range(80)]
        s = r.rollout(u,3,1)
        self.assertEqual(r.evaluate(s,u,"D",[]),
                         r.evaluate([v+11 for v in s],[v-6 for v in u],"D",[]))

    def test_geometric_identity(self):
        # For an exact delayed first-order response, the centered component
        # perpendicular to the command has positive proportionality.
        u = [float((i**2+11*i)%17) for i in range(100)]
        x = r.increments(u)[:90]
        y = r.increments(r.rollout(u,2,0.5))
        lo,hi = y[1:91],y[2:92]
        a,b = r.correlation(x,lo),r.correlation(x,hi)
        self.assertGreater(b,a)
        self.assertAlmostEqual(r.correlation(lo,hi),
            a*b+math.sqrt((1-a*a)*(1-b*b)),places=5)
