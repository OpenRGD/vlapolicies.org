"""Forward comparison in index space. No I/O. See 01F.7 for the information sets."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '01f6-residual-coverage'))
try:
    from diagnostics import (N, JOINTS, STEPS, PITCH, ALPHAS, DIV, BLOCK, GAP, MIN_CHANGES,
                             Axis, Grid, schedule, InsufficientSupport, checked_matrix, number,
                             increments, energy, norm_error, drive, residuals, combine, within, rms_q)
finally:
    sys.path.pop(0)

from itertools import product
from array import array

ORDER = ('I', 'AR', 'S2', 'DA')
BETA = (0., -.15, .15, -.30, .30, -.45, .45)
DELTA = (0., -.075, .075)
MIN_CELL = 12
RHO_LIMIT = .95
CUT = 4*PITCH


def integer_grid():
    return Grid(ticks=range(DIV, 12*DIV+1, DIV))


def second_errors(w, ds, gain, beta):
    z = v = 0.
    result = []
    for x, measured in zip(w,ds):
        old = z
        z = z + gain*(x-z) + beta*v
        v = z-old
        result.append(v-measured)
    return result


class Channel:
    """Reuse the integer costs. Add stable second-order choices with identical prefix cuts."""
    def __init__(self, base, betas):
        self.base = base
        self.betas = betas
        self.grid = base.grid
        self.w = {d:drive(base.u,d) for d in sorted({d for d,a in self.grid.grid})}
        costs = base.cost[False]
        self.second = {end:array('d',col) for end,col in costs.items()}
        cuts = sorted(costs)
        spans = [(lo,end,energy(base.ds[:end])) for lo,end in zip([0]+cuts, cuts)]
        for beta in betas[1:]:
            for d,alpha in self.grid.grid:
                if not (-1 < beta < 1 and 0 < alpha < 2*(1+beta)):
                    raise ValueError('unstable_model')
                e = second_errors(self.w[d], base.ds, alpha, beta)
                acc = 0.
                for lo,end,den in spans:
                    acc = math.fsum([acc,energy(e[lo:end])])
                    self.second[end].append(acc/den)

    def decode(self,k):
        ib,ik = divmod(k,len(self.grid.grid))
        d,a = self.grid.grid[ik]
        return int(d),a,self.betas[ib]


def select(channels, end, js):
    # Both minimizations have the same normalized joint weights. First exact tie wins.
    losses = combine([channels[j].second[end] for j in js])
    size = len(channels[0].grid.grid)
    i = min(range(size),key=losses.__getitem__)
    k = min(range(len(losses)),key=losses.__getitem__)
    return i,k


def estimate_rho(prefix):
    den = energy(prefix[:-1])
    if not den:
        return 0.
    xy = math.fsum(a*b for a,b in zip(prefix,prefix[1:]))
    return min(RHO_LIMIT,max(-RHO_LIMIT,xy/den))


def ar_errors(e,rho,end,lo,hi):
    """Residual sign is model minus recorded. Never use e[i] for the correction at i."""
    updated = [e[i]-(rho*e[i-1] if i else 0.) for i in range(lo,hi)]
    if end > lo:
        return updated, None  # Whole-episode descriptive fit, no holdout.
    last = e[end-1] if end else 0.
    frozen = [e[i]-last*rho**(i-end+1) for i in range(lo,hi)]
    return updated, frozen


def band(x):
    if not x:
        return 0
    return 1+2*int(x<0)+int(abs(x)>CUT)


def support(taps):
    # A size band is adaptable only when both signs have enough transmitted changes.
    n = [taps.count(k) for k in range(1,5)]
    return tuple(min(n[i],n[i+2]) >= MIN_CELL for i in (0,1))


def da_errors(w,ds,taps,gains):
    z = 0.
    out = []
    for x,y,c in zip(w,ds,taps):
        old = z
        z += gains[c]*(x-z)
        out.append(z-old-y)
    return out


def fit_da(w,ds,taps,a):
    active = support(taps)
    choices = tuple(v for v in (a+s for s in DELTA) if 0 < v < 1)
    options = [choices if yes else (a,) for yes in active*2]
    best, params = math.inf, None
    for gs in product(*options):
        candidate = (a,)+gs
        cost = energy(da_errors(w,ds,taps,candidate))
        if cost < best:
            best, params = cost,candidate
    return params,active


def score_window(channels,js,end,lo,hi):
    i,k = select(channels,end,js)
    lag,a,_ = channels[0].decode(i)
    d2,a2,beta = channels[0].decode(k)
    cells = {}
    for j in js:
        ch = channels[j]
        b = ch.base
        e = b.errors(i)
        rho = estimate_rho(e[:end])
        ar, frozen = ar_errors(e,rho,end,lo,hi)
        s2 = second_errors(ch.w[d2][:hi],b.ds[:hi],a2,beta)[lo:hi]
        taps = [0]*lag+[band(x) for x in b.du[:-lag]]
        w = ch.w[lag]
        gains,active = fit_da(w[:end],b.ds[:end],taps[:end],a)
        da = da_errors(w[:hi],b.ds[:hi],taps[:hi],gains)[lo:hi]
        mask = taps[lo:hi]
        cells[j] = dict(ds=b.ds[lo:hi],err=[e[lo:hi],ar,s2,da],frozen=frozen,
                        rho=rho,flags=active,gains=gains,taps=mask,
                        supported=[bool(t) and active[(t-1)%2] for t in mask])
    return dict(start=lo,end=end,I=(lag,a),S2=(d2,a2,beta),cells=cells)


def improvement(x,y):
    # Relative reduction in root error. Percent not defined for a perfect reference.
    return number(100*(1-y/x)) if x and y is not None else None


def relative(rs):
    den = math.fsum(energy(r['ds']) for r in rs)
    if not den:
        return [None]*4
    return [math.sqrt(math.fsum(energy(r['err'][k]) for r in rs)/den) for k in range(4)]


def cells(rows,j):
    return [r['cells'][j] for r in rows if j in r['cells']]


def macro_score(rows):
    by_axis = [relative(cells(rows,j)) for j in range(4)]
    return [math.sqrt(energy(v)/4) if None not in v else None for v in zip(*by_axis)]


def differences(scores):
    return [improvement(scores[0],v) for v in scores[1:]]


def masked(rs,name):
    idx = [(r,i) for r in rs for i,x in enumerate(r[name]) if x]
    return [len(idx),*[rms_q([r['err'][k][i] for r,i in idx]) for k in range(4)]]


def flat(chunks):
    return [v for chunk in chunks for v in chunk]


def rounded(v):
    return [number(x) for x in v]


def summary(rows,axes,full=False):
    scores = macro_score(rows)
    out = {'time_blocks':len(rows),'macro':rounded(scores),'gain_pct':differences(scores),
           'per_joint':{}}
    frozen_rel = []
    for j,joint in enumerate(JOINTS[:4]):
        rs = cells(rows,j)
        rel = relative(rs)
        windows = [[r['err'][k] for r in rs] for k in range(4)]
        den = math.fsum(energy(r['ds']) for r in rs)
        z = {'n':sum(len(r['ds']) for r in rs),'state_fraction':number(den/axes[j].total),
             'rel':rounded(rel),'rms_q':[rms_q(flat(w)) for w in windows],
             'r1':[within(w) for w in windows],
             'changes':masked(rs,'taps'),'DA_supported':masked(rs,'supported'),
             'DA_active':[sum(r['flags'][k] for r in rs) for k in range(2)]}
        if full:
            z.update(rho=number(rs[0]['rho']), DA_gains=rounded(rs[0]['gains'][1:]))
        else:
            rhos = [r['rho'] for r in rs]
            f = flat([r['frozen'] for r in rs])
            frozen_rel.append(math.sqrt(energy(f)/den) if den else None)
            z.update(AR_no_updates=number(frozen_rel[-1]),
                     rho_range=rounded([min(rhos),max(rhos)]) if rhos else None,
                     gain_pct=differences(rel))
        out['per_joint'][joint] = z
    if full:
        out.update(retrospective=True,I=rounded(rows[0]['I']),S2=rounded(rows[0]['S2']))
        return out
    fval = math.sqrt(energy(frozen_rel)/4) if None not in frozen_rel else None
    out['AR_no_updates'] = [number(fval),improvement(scores[0],fval)]
    omitted = [differences(macro_score(rows[:i]+rows[i+1:])) for i in range(len(rows))]
    out['omit_gain_pct'] = []
    for k in range(3):
        v = [o[k] for o in omitted if o[k] is not None]
        out['omit_gain_pct'].append([len(v),min(v),max(v),sum(x>0 for x in v)]
                                    if v else [0,None,None,0])
    out['S2_nonzero_blocks'] = sum(r['S2'][2]!=0 for r in rows)
    return out


def prepare(states,actions,grid,betas):
    sm, am = checked_matrix(states),checked_matrix(actions)
    if any(abs(x)>1e6 or (x and abs(x)<1e-20) for mat in (sm,am) for row in mat for x in row):
        raise ValueError('unsupported_numeric_range')
    signals = list(zip(zip(*sm),zip(*am)))
    counts = [[sum(x!=0 for x in increments(v)) for v in (u,s)] for s,u in signals]
    if any(min(c)<MIN_CHANGES for c in counts[:4]):
        raise InsufficientSupport('insufficient_axis_support')
    if not betas or betas[0]!=0 or any(not d.is_integer() for d,a in grid.grid):
        raise ValueError('comparison_grid')
    axes = [Axis(s,u,grid) for s,u in signals[:4]]
    return axes,[Channel(ax,betas) for ax in axes],counts


def analyze(states,actions,grid=None,betas=BETA):
    grid = grid or integer_grid()
    axes,chs,counts = prepare(states,actions,grid,betas)
    pairs = schedule(axes)
    out = dict(frames=N,increments=STEPS,procedure='residual_forward_v1',
               series_shifted=False,physical_onset_verified=False,
               joint_order=list(JOINTS[:4]),model_order=list(ORDER),
               gain_order=list(ORDER[1:]),pitch_hypothesis=number(PITCH),
               primary='guard12',online_state_update=['AR'],block_size=BLOCK,
               new_episode_tested=False,DA_min_each_sign=MIN_CELL,
               changes_action_state=counts[:4],support_only=dict(zip(JOINTS[4:],counts[4:])),
               pool_size_2_3_4=[sum(len(js)==k for b,js in pairs) for k in (2,3,4)])
    # Forward estimates never depend on the retrospective solution.
    for name,gap in (('guard12',GAP),('forward',0)):
        rows = [score_window(chs,js,b-gap,b,b+BLOCK) for b,js in pairs]
        out[name] = summary(rows,axes)
    out['full447'] = summary([score_window(chs,tuple(range(4)),STEPS,0,STEPS)],axes,True)
    return out
