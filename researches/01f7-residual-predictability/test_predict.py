"""Forward causality and full-grid synthetic controls run without operator files."""
import json
import math
from pathlib import Path
import runpy
import tempfile
import unittest
import predict as p
import experiments as exp
from pack import build
from diagnostics import shared_windows, schedule


def short():
    return p.Grid((8,16,24,32),(.25,.5,.75))


def windows(s,u,gap=12,b=239):
    axes,chs,_ = p.prepare(s,u,short(),(0.,-.30,.30))
    js = dict(schedule(axes))[b]
    return p.score_window(chs,js,b-gap,b,b+16)


def estimate(r,i,k):
    return r['ds'][i]+(r['frozen'][i] if k==4 else r['err'][k][i])


class Predict(unittest.TestCase):
    def test_exact_forecast_and_sign(self):
        e = [8.,4.,2.,1.,.5,.25]
        r = p.estimate_rho(e[:4])
        self.assertEqual(r,.5)
        self.assertEqual(p.ar_errors(e,.5,2,4,6),([0.,0.],[0.,0.]))
        self.assertEqual(p.ar_errors([1.,2.,5.,8.],.5,2,2,4),([4.,5.5],[4.,7.5]))
        self.assertEqual(p.estimate_rho([0.,0.,0.]),0.)
        for sign in (-1,1):
            self.assertEqual(p.estimate_rho([1.,sign*3.]),sign*p.RHO_LIMIT)

    def test_da_gate(self):
        self.assertEqual(p.support([1]*12+[3]*11+[2]*12+[4]*12),(False,True))
        self.assertEqual(p.support([1]*12+[3]*12+[2]*11+[4]*12),(True,False))
        self.assertEqual(p.band(4*p.PITCH),1)
        self.assertEqual(p.band(-4*p.PITCH),3)
        self.assertEqual(p.band(0),0)
        self.assertEqual(p.band(5*p.PITCH),2)
        self.assertEqual(p.band(-5*p.PITCH),4)
        w,ds,taps = [0.]*48,[0.]*48,[1,2,3,4]*12
        gs,flags = p.fit_da(w,ds,taps,.5)
        self.assertEqual(flags,(True,True))
        self.assertEqual(gs,(.5,)*5)

    def test_zero_beta_matches_previous(self):
        s,u = exp.generate('noisy_levels')
        axes,chs,_ = p.prepare(s,u,short(),(0.,))
        for ax,ch in zip(axes,chs):
            for k,(d,a) in enumerate(ax.grid.grid):
                self.assertEqual(p.second_errors(ch.w[d],ax.ds,a,0.),ax.errors(k))
        for gap in (0,12):
            pairs = schedule(axes)
            ref = shared_windows(axes,axes[0].grid,pairs,'I',gap)
            rows = [p.score_window(chs,js,b-gap,b,b+16) for b,js in pairs]
            for j in range(4):
                base = [r['err'][0] for r in p.cells(rows,j)]
                self.assertEqual(ref[j],base)
                self.assertEqual([r['err'][2] for r in p.cells(rows,j)],base)

    def test_guard_does_not_fit_embargo_or_target(self):
        s,u = exp.generate('persistent_steps')
        original = windows(s,u)
        b,h = original['start'],original['end']
        changed = [r[:] for r in s]
        for i in range(h+1,len(s)):
            changed[i][0] += 3*(i-h)
        other = windows(changed,u)
        self.assertEqual(original['I'],other['I'])
        self.assertEqual(original['S2'],other['S2'])
        x,y = original['cells'][0],other['cells'][0]
        self.assertNotEqual(x['rho'],0.)
        for key in ('rho','flags','gains','supported'):
            self.assertEqual(x[key],y[key])
        # Only AR is allowed to see the last measured increment in the gap.
        for i in range(16):
            for k in (0,2,3,4):
                self.assertAlmostEqual(estimate(x,i,k),estimate(y,i,k),10)
            self.assertAlmostEqual(estimate(y,i,1)-estimate(x,i,1),3*x['rho'],10)

    def test_no_current_state_lookahead(self):
        s,u = exp.generate('persistent_steps')
        for gap in (0,12):
            base = windows(s,u,gap)['cells'][0]
            changed = [r[:] for r in s]
            changed[239+6][0] += 2.
            alt = windows(changed,u,gap)['cells'][0]
            for i in range(16):
                for k in range(5):
                    delta = estimate(alt,i,k)-estimate(base,i,k)
                    expected = 0.
                    if k==1 and i in (6,7):
                        expected = (2 if i==6 else -2)*base['rho']
                    self.assertAlmostEqual(delta,expected,11)

    def test_actions_strictly_precede_target(self):
        s,u = exp.generate('persistent_steps')
        x = windows(s,u)['cells'][0]
        changed = [r[:] for r in u]
        for r in changed[239+6:]:
            r[0] += 100
        y = windows(s,changed)['cells'][0]
        for i in range(6):
            for k in range(5):
                self.assertEqual(estimate(x,i,k),estimate(y,i,k))

    def test_missing_support(self):
        s,u = exp.generate('noisy_levels')
        self.assertRaises(p.InsufficientSupport,p.analyze,s,[[0]*6]*448,short())
        for v in (s,u):
            for row in v[:-14]:
                row[:4] = [0.]*4
        z = p.analyze(s,u,short(),(0.,))
        for name in ('guard12','forward'):
            self.assertEqual(z[name]['time_blocks'],0)
            self.assertEqual(z[name]['macro'],[None]*4)
            self.assertEqual(z[name]['gain_pct'],[None]*3)
            self.assertEqual(z[name]['AR_no_updates'],[None]*2)
        self.assertIsNone(p.improvement(0.,1.))
        json.dumps(z,allow_nan=False)

    def test_shared_weight_and_omissions(self):
        s,u = exp.generate('independent_steps')
        g = short()
        axes,chs,_ = p.prepare(s,u,g,(0.,-.30,.30))
        pairs = schedule(axes)
        rows = [p.score_window(chs,js,b-12,b,b+16) for b,js in pairs]
        rep = p.summary(rows,axes)
        self.assertEqual(rep['time_blocks'],len(rows))
        for k in range(4):
            scores = []
            for j in range(4):
                cell = p.cells(rows,j)
                scores.append(sum(v*v for r in cell for v in r['err'][k]) /
                              sum(x*x for r in cell for x in r['ds']))
            self.assertAlmostEqual(rep['macro'][k],math.sqrt(sum(scores)/4),6)
        for k in range(3):
            values = [p.differences(p.macro_score(rows[:i]+rows[i+1:]))[k] for i in range(len(rows))]
            self.assertEqual(rep['omit_gain_pct'][k],[len(rows),min(values),max(values),sum(x>0 for x in values)])

    def test_portable_and_modular_same(self):
        with tempfile.TemporaryDirectory() as td:
            file = Path(td)/'sample.py'
            file.write_text(build())
            ns = runpy.run_path(str(file))
            s,u = exp.generate('second_order')
            args = (s,u,short(),(0.,.30))
            self.assertEqual(p.analyze(*args),ns['analyze'](*args))
            self.assertNotIn('REFERENCE',ns)
            self.assertEqual(ns['STUDY'],'VLA-POLICIES-01F.7')

    def test_validation(self):
        s,u = exp.generate('one_way')
        self.assertRaises(ValueError,p.analyze,s,u,p.Grid((16,17),(.5,)))
        self.assertRaises(ValueError,p.analyze,s,u,short(),(0.,-1.))
        self.assertRaises(ValueError,p.analyze,s,u[:-1],short())
        s[2][4] = float('nan')
        self.assertRaises(ValueError,p.analyze,s,u,short())


class FullGrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = exp.reports()

    def test_synthetic_table(self):
        self.assertEqual(exp.table(self.out),Path(__file__).with_name('synthetic.csv').read_text())
        self.assertEqual(len(exp.table(self.out).splitlines()),22)
        json.dumps(self.out,allow_nan=False)

    def test_positive_and_negative_controls(self):
        self.assertLess(self.out['matched']['guard12']['macro'][0],2e-6)
        white = self.out['independent_steps']
        self.assertGreater(white['full447']['gain_pct'][0],0.)
        self.assertLess(white['guard12']['gain_pct'][0],0.)
        ar = self.out['persistent_steps']['guard12']
        self.assertGreater(ar['gain_pct'][0],20.)
        self.assertLess(abs(ar['AR_no_updates'][1]),1.)
        self.assertGreater(self.out['noisy_levels']['guard12']['gain_pct'][0],10.)
        plant = self.out['second_order']
        self.assertEqual(plant['full447']['S2'],[3.,.5,.30])
        self.assertLess(plant['guard12']['macro'][2],2e-6)
        self.assertGreater(self.out['sign_and_size']['guard12']['gain_pct'][2],50.)

    def test_one_way_fallback_and_nesting(self):
        for case,z in self.out.items():
            for idx in (1,2,3):
                self.assertLessEqual(z['full447']['macro'][idx],z['full447']['macro'][0]+1e-10)
            self.assertEqual(z['forward']['time_blocks'],z['guard12']['time_blocks'])
        for name in ('full447','forward','guard12'):
            for r in self.out['one_way'][name]['per_joint'].values():
                self.assertEqual(r['rel'][0],r['rel'][3])
                self.assertEqual(r['DA_active'],[0,0])
                self.assertEqual(r['DA_supported'],[0,None,None,None,None])
