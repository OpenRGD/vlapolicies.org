"""Reproduce the constructed controls. Python 3.9+, standard library only."""
import csv
import io
from pathlib import Path
import math
import random
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
try:
    import horizons as m
finally:
    sys.path.pop(0)

CASES=("plain","memory","sign_size","hybrid","level_noise","one_sign")
D,A=3,.5

def artificial(kind,seed,n=601):
    rnd=random.Random(seed)
    held=kind=="one_sign"
    u=[0]
    latent=[0.]
    s=[0.]
    residual=drift=0.
    for t in range(1,n):
        direction=1 if held or rnd.randrange(2) else -1
        step=(0,2,6)[rnd.randrange(3)]*direction
        u.append(u[-1]+step)
        k=max(0,t-D)
        du=u[k]-u[max(0,k-1)]
        gain=A
        if du and kind in ("sign_size","hybrid","one_sign"):
            gain+=(1 if du>0 else -1)*(.075 if abs(du)>4 else -.075)
        latent.append((1-gain)*latent[-1]+gain*u[k])
        noise=(rnd.randrange(33)-16)/32
        if kind in ("memory","hybrid"):
            residual=.72*residual+noise
            drift+=residual
        s.append(latent[-1]+(noise if kind=="level_noise" else drift))
    return u,s

def suite():
    episodes=[0,1,2,3]
    results={}
    for case in CASES:
        items=[artificial(case,9001+k) for k in episodes]
        results[case]=m.compare(items[:2],items[2:],D,A)
    return results

def render(data):
    buf=io.StringIO()
    out=csv.writer(buf,lineterminator="\n")
    out.writerow(["case","measure","h_or_interval","test_origins",*m.NAMES])
    def rounded(x):
        return "NA" if x is None else format(x if x>=1e-12 else 0,'.7f')
    for case in CASES:
        for name,table in data[case]['pooled'].items():
            for n,row in zip(m.HORIZONS,table):
                out.writerow([case,name,n,sum(data[case]['origins']),*map(rounded,row)])
    return buf.getvalue()

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=suite()
        cls.item=artificial("hybrid",9222)
        cls.params=cls.out["hybrid"]["model"]
    def test_origins(self):
        for v in self.out.values():
            self.assertEqual(v['origins'],[565,565])
    def test_forecast_does_not_read_future(self):
        u,s=self.item
        gs,b=self.params['families'][1]
        y,e=m.simulate(self.item,D,gs)
        for t in (24,120,240,500):
            args=(t,y[t],e[t],D,gs,b[1])
            base=m.forecast(u,*args)
            self.assertEqual(base,m.forecast(u[:t+1],*args))
            other=u[:t+1]+[77.]*(len(u)-t-1)
            self.assertEqual(base,m.forecast(other,*args))
            self.assertNotEqual(base,m.forecast(other,*args,replay=True))
    def test_past_state_only(self):
        u,s=self.item
        gs=self.params['families'][1][0]
        t=164
        a=m.simulate((u,s),D,gs)
        b=m.simulate((u[:t+1]+[0]*436,s[:t+1]+[999]*436),D,gs)
        for v,w in zip(a,b):
            self.assertEqual(v[:t+1],w[:t+1])
    def test_sparse_uses_observed_endpoints(self):
        u,s=self.item
        y,_=m.simulate(self.item,D,self.params['families'][0][0])
        for k in m.HORIZONS:
            for age in range(k):
                t=152
                obs={i:s[i] for i in [t-age,t-age-k]}
                self.assertEqual(m.sparse_error(y,obs,t,k,age,.44,.53),
                                 m.sparse_error(y,s,t,k,age,.44,.53))
    def test_reference_identity(self):
        for v in self.out.values():
            p=v['pooled']
            for a,b in zip(p['hold_increment'][0],p['refresh'][0]):
                self.assertAlmostEqual(a,b,delta=1e-14)  # rounding order near an exact fit
            self.assertEqual(p['hold_increment'][0],p['hold_displacement'][0])
            self.assertEqual(p['hold_increment'][:3],p['replay_increment'][:3])
            self.assertEqual(p['refresh'][0][0],p['refresh'][-1][0])
    def test_separate_fit(self):
        a,b=self.item
        v=m.compare([self.item],[(a,[0.]*len(b))],D,A)
        self.assertEqual(v['model'],m.fit_model([self.item],D,A))
        self.assertEqual(v['pooled']['hold_increment'][0],[None]*4)
    def test_hybrid_improves(self):
        p=self.out['hybrid']['pooled']['hold_increment'][0]
        self.assertLess(p[3],min(p[:3]))
    def test_support(self):
        v=self.out['one_sign']
        self.assertEqual(v['model']['enabled'],[False,False])
        for row in v['pooled']['hold_increment']:
            self.assertEqual(row[:2],row[2:])
    def test_recover_gains(self):
        v=self.out['sign_size']
        self.assertEqual(v['model']['families'][1][0],(.5,.425,.575,.575,.425))
        self.assertLess(v['pooled']['hold_increment'][0][2],1e-12)
    def test_match(self):
        v=self.out['plain']['pooled']
        self.assertLess(max(v['hold_increment'][0]),1e-12)
        self.assertLess(max(v['replay_increment'][-1]),1e-12)
        self.assertGreater(min(v['hold_increment'][-1]),.5)
    def test_steps_and_episode_resets(self):
        s=[0.]*80
        u=[50.]+[52.]*79
        levels,_=m.simulate((u,s),2,(.5,)*5)
        self.assertEqual(levels[:5],[0.,0.,0.,1.,1.5])
        self.assertEqual(m.cell([0,4],1),1)
        self.assertEqual(m.cell([0,-5],1),4)
    def test_reject_bad_inputs(self):
        for d,a in [(0,.5),(1,1.),(13,.1)]:
            with self.assertRaises(ValueError):m.fit_model([self.item],d,a)
        with self.assertRaises(ValueError):m.series(([0]*40,[1.]*39+[float('inf')]))
        with self.assertRaises(ValueError):m.series(([1.]*40,[1.]*45))
    def test_exact_refresh_h1(self):
        gs,b=self.params['families'][1]
        y,e=m.simulate(self.item,D,gs)
        for t in range(24,70):
            self.assertAlmostEqual(m.sparse_error(y,self.item[1],t,1,0,b[1],b[1]),b[1]*e[t])
    def test_fit_anchor(self):
        episodes=[artificial("plain",9001+i,150) for i in (0,1)]
        self.assertEqual(m.anchor_from_training(episodes),(D,A))
        with self.assertRaises(ValueError):
            m.anchor_from_training([([0]*100,[0]*100)])
    def test_csv(self):
        self.assertEqual(render(self.out),(HERE/'synthetic.csv').read_text(encoding='utf-8'))

if __name__=="__main__":
    if sys.argv[1:]==["--csv"]:
        sys.stdout.write(render(suite()))
    else:
        unittest.main()
