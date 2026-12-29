"""Deterministic checks against constructed series and the preceding study."""
import csv
import io
import json
import math
from pathlib import Path
import runpy
import tempfile
import unittest
from statistics import mean

import diagnostics as d
import examples
import scoring
from pack import build
from response import starts


def pearson(x,y):
    # Independent reference, for non-constant arrays in tests.
    mx, my = mean(x), mean(y)
    a, b = [v-mx for v in x], [v-my for v in y]
    return sum(p*q for p,q in zip(a,b)) / math.sqrt(sum(p*p for p in a)*sum(q*q for q in b))


def short():
    return d.Grid((8,16,19,21,24,32), (.25,.375,.5,.75))


class Structure(unittest.TestCase):
    def test_examples(self):
        raw = examples.table()
        self.assertEqual(raw, Path(__file__).with_name('synthetic.csv').read_text())
        rows = list(csv.DictReader(io.StringIO(raw)))
        self.assertEqual(len(rows),6)
        self.assertEqual(rows[0]['r1_all'],'')
        self.assertLess(float(rows[1]['r1_all']),-.45)
        self.assertEqual(rows[2]['r1_within'],'1.0')
        self.assertEqual(rows[2]['r1_local_center'],'')
        self.assertEqual(rows[1]['r1_local_center'],rows[3]['r1_local_center'])
        self.assertGreater(float(rows[5]['closest_rms_q']), 9*float(rows[4]['closest_rms_q']))

    def test_perfect_and_constant(self):
        _,u,s = next(examples.traces())
        e, r = d.fixed_summary(u,d.increments(s),3,.5)
        self.assertEqual(e,[0.]*447)
        self.assertEqual(r['acf'],[None]*6)
        self.assertEqual(r['sse_blocks'],[None,None])
        self.assertEqual(r['r1_omit'],[0,None,None])
        self.assertIsNone(d.within([[.1]*4,[-.3]*5], True))
        self.assertEqual(d.window_summary([],0),[None]*4)
        self.assertEqual(d.coverage_row([0.]*447),[0,0,0,None,None,None,None])

    def test_pearson_lags_and_denominators(self):
        _,u,s = list(examples.traces())[1]
        ds,du = d.increments(s),d.increments(u)
        e,r = d.fixed_summary(u,ds,3,.5)
        for k,rk in zip(d.ACF_LAGS, r['acf']):
            self.assertAlmostEqual(rk,pearson(e[:-k],e[k:]),6)
        for k,rk in zip(d.INPUT_LAGS, r['corr_du']):
            self.assertAlmostEqual(rk,pearson(e[6:],du[6-k:447-k]),6)
        self.assertAlmostEqual(r['rel'], math.sqrt(sum(x*x for x in e)/sum(y*y for y in ds)),6)
        self.assertAlmostEqual(r['abs95_q'],sorted(map(abs,e))[424]/d.PITCH,6)
        self.assertEqual(r['over_q'],sum(abs(v)>d.PITCH for v in e))
        self.assertEqual(28,r['r1_omit'][0])

    def test_no_stitch(self):
        self.assertEqual(d.sequential([1,2,9,3,4],mask=[1,1,0,1,1]),([1,3],[2,4]))
        a,b = [0,1,8,7], [5,-6,9,2,1]
        self.assertAlmostEqual(d.within([a,b]),pearson(a[:-1]+b[:-1],a[1:]+b[1:]),6)
        f = lambda x: [v-mean(x) for v in x]
        self.assertAlmostEqual(d.within([a,b],True),
                               pearson(f(a[:-1])+f(b[:-1]),f(a[1:])+f(b[1:])),6)
        self.assertNotEqual(d.within([a,b]),d.within([a+b]))

    def test_phase_support_and_tail(self):
        du = [0.]*447
        for i,v in ((12,1),(40,-2),(446,1)):
            du[i]=v
        e = [0.]*447
        e[15], e[43] = d.PITCH, -2*d.PITCH
        z = d.phases(du,e,3)
        self.assertEqual(z['changed_tail'],1)
        self.assertEqual([x[0] for x in z['phase']],[15,2,24,406])
        self.assertEqual(z['recent_r1'][0],24)
        self.assertEqual(z['phase'][1][3],1.)
        self.assertEqual([x[0] for x in z['signed']],[0,1,0,1])
        self.assertEqual([x[1] for x in z['signed']],[None,1.,None,-2.])
        ev = starts(e,du)
        self.assertEqual(d.starts_and_support(du,e)['quiet_isolated'],
                         [sum(ev[k]) for k in ('quiet','isolated')])

    def test_strict_thresholds_and_turns(self):
        du = [0.]*447
        du[:6]=[d.CUT,0,-d.CUT,0,-9*d.PITCH,d.CUT+1e-8]
        c = d.starts_and_support(du,du)
        self.assertEqual(c['u'][:3],[2,2,2])
        self.assertEqual(c['large_pm'],[[2,2],[1,1],[0,1]])
        self.assertEqual(c['near_cut'],[0,3,0])
        self.assertEqual(c['u'][-2:],[1.,1])
        self.assertEqual(d.concurrency([du,du,[0]*447,[0]*447],d.CUT),
                         [[445,0,2,0,0],[0]*4])

    def test_cross_support(self):
        inputs = [[0.]*447 for _ in range(3)]
        inputs[0][9],inputs[1][21],inputs[2][8] = 1,1,1
        e = list(range(447))
        r = d.cross_axis(inputs,[e,e,[-v for v in e]],3)
        self.assertEqual(r,[[0,1,1.,1,None],[0,2,-1.,12,-1.],[1,2,-1.,0,None]])

    def test_neighbor_and_concentration(self):
        x,y = list(examples.orderings())
        self.assertEqual(sorted(d.increments(x[1])),sorted(d.increments(y[1])))
        for _, u in (x,y):
            for sign in (-1,1):
                rms,a,comp,b,n = d.neighbor_probe(u,3,.5,sign)
                self.assertLessEqual(comp,rms)
                self.assertGreaterEqual(n,1)
                self.assertLessEqual(n,28)
                self.assertLessEqual(a,1)
                self.assertGreaterEqual(b,1/28)
        self.assertEqual(d.spread([0]*15+[2]*16+[0]*416),[1.,1])
        self.assertEqual(len(d.PARTS),28)
        self.assertEqual([i for a,b in d.PARTS for i in range(a,b)],list(range(447)))

    def test_prefix_reproduction(self):
        s,u = examples.construct('off_grid')
        g = short()
        a = (3,.5)
        z = d.analyze(s,u,a,g)
        axes = [scoring.Axis(y,x,g) for y,x in list(zip(zip(*s),zip(*u)))[:4]]
        pairs = scoring.schedule(axes)
        ref = scoring.retrospective(axes,pairs,g,a)
        for gap, suffix in ((0,''),(12,'12')):
            base = scoring.paired(axes,g,pairs,gap)
            for j,name in enumerate(d.JOINTS[:4]):
                jr = z['joints'][name]
                w = jr['paired']
                self.assertEqual(w['fixed'][0],ref['latent']['paired'][j])
                self.assertEqual(jr['fixed']['rel'],ref['latent']['full'][j])
                self.assertEqual(jr['fixed']['rounded'][0],ref['rounded']['full'][j])
                for key,k in [('I',1),('F',3)]:
                    self.assertEqual(w[key+suffix][0],base['per_joint'][j][k])
                if not gap:
                    self.assertEqual(w['F'][2],base['shared_F_residuals'][j]['r1'])
        self.assertEqual(sum(z['concurrency']['u'][0]),447)
        self.assertEqual(len(z['fixed_cross']),6)
        json.dumps(z,allow_nan=False)

    def test_future_targets_do_not_change_first_prediction(self):
        s,u = examples.construct('shared_fraction')
        g = short()
        def window(s,gap):
            axes = [d.Axis(y,x,g) for y,x in list(zip(zip(*s),zip(*u)))[:4]]
            b,js = d.schedule(axes)[0]
            return b,d.shared_windows(axes,g,[(b,js)],'F',gap)[0][0]
        for gap in (0,12):
            b,prev = window(s,gap)
            altered = [row[:] for row in s]
            for i in range(b-gap+1,448):
                altered[i][0] += 4*(i-(b-gap))
            _,new = window(altered,gap)
            for x,y in zip(prev,new):
                self.assertAlmostEqual(y+4.,x,11)

    def test_late_support(self):
        s,u = examples.construct('shared_fraction')
        for v in (s,u):
            for row in v[:-14]:
                row[:4]=[0.]*4
        r = d.analyze(s,u,(3,.5),short())
        self.assertEqual(r['pool_size_2_3_4'],[0]*3)
        p = r['joints']['shoulder_pan']['paired']
        self.assertEqual(p['I'],[None]*4)
        self.assertEqual(p['I_r1_omit'],[0,None,None])
        self.assertEqual(p['blocks'],0)

    def test_portable_math(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'sample.py'
            p.write_text(build((3,.5)))
            f = runpy.run_path(str(p))
            s,u = examples.construct('rounded_integer')
            self.assertEqual(f['analyze'](s,u,f['REFERENCE'],short()),d.analyze(s,u,(3,.5),short()))
        for anchor in ((3.125,.5),(1,.5),(3,.1111),(12,.5)):
            self.assertRaises(ValueError,build,anchor)
