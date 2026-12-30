"""01F.8. No hardware and no data files. Inputs are sequences of encoder steps.
Each episode is (command levels, observed levels). Order is fixed by the caller.
Provide an integer delay and a first-order gain fixed independently of test data.
"""
import math
from itertools import product

HORIZONS=(1,2,3,5,8,12)
NAMES=("I","AR","DA","DA_AR")
WARM=24
CELL=12

def sumsquares(x):
    return math.fsum(y*y for y in x)

def series(item):
    u,s=item
    if len(u)!=len(s) or len(u)<=WARM+max(HORIZONS) or not all(
           type(x) in (float,int) and math.isfinite(x) and abs(x)<1e7 for col in item for x in col):
        raise ValueError("episode_shape")
    return u,s

def cell(u,k):
    if k<=0:
        return 0
    x=u[k]-u[k-1]
    return (1+2*int(x<0)+int(abs(x)>4)) if x else 0

def step(z,u,index,delay,gains,known):
    tap=index-delay
    k=max(0,min(tap,known))
    g=gains[0 if tap>known else cell(u,k)]
    return z+g*(u[k]-u[0]-z)

def simulate(item,delay,gains):
    u,s=series(item)
    y=[0.]
    e=[0.]
    for t in range(1,len(u)):
        y.append(step(y[-1],u,t,delay,gains,t-1))
        e.append(y[-1]-y[-2]-(s[t]-s[t-1]))
    return y,e

def dot_fit(pairs):
    x,y=zip(*pairs)
    den=sumsquares(x)
    return max(-.95,min(.95,math.fsum(a*b for a,b in zip(x,y))/den)) if den else 0.

def fit_model(training,delay,gain):
    if not training or type(delay) is not int or not 1<=delay<=12 or not 0<gain<1:
        raise ValueError("training_or_anchor")
    counts=[0]*5
    for part in training:
        u,_=series(part)
        for k in range(1,len(u)-delay):
            counts[cell(u,k)]+=1
    flags=[min(counts[j],counts[j+2])>=CELL for j in (1,2)]
    options=tuple(gain+d for d in (0,-.075,.075) if 0<gain+d<1)
    def loss(gs):
        return math.fsum(sumsquares(simulate(part,delay,(gain,)+gs)[1]) for part in training)
    best=min(product(*(options if on else (gain,) for on in flags*2)),key=loss)
    families=[]
    for gs in ((gain,)*5,(gain,)+best):
        train_e=[simulate(part,delay,gs)[1] for part in training]
        # At a sparse refresh t only states s[t-k], s[t] are needed.
        coeffs={k:dot_fit((math.fsum(e[t-k+1:t+1]),e[t+1])
                      for e in train_e for t in range(k,len(e)-1)) for k in HORIZONS}
        families.append((gs,coeffs))
    return dict(delay=delay,alpha=gain,training_counts=counts[1:],enabled=flags,
                families=families)

def forecast(u,t,y_now,last_error,delay,gs,rho,*,replay=False):
    """Terminal increment and displacement predictions. No future states accepted."""
    out=[]
    acc=0.
    z=y_now
    for h in range(1,max(HORIZONS)+1):
        next_y=step(z,u,t+h,delay,gs,len(u)-1 if replay else t)
        corr=rho**h*last_error
        acc+=corr
        if h in HORIZONS:
            inc=next_y-z
            delta=next_y-y_now
            out.append((inc,inc-corr,delta,delta-acc))
        z=next_y
    return out

def sparse_error(y,s,t,k,age,beta,rho):
    # Origin t is 'age' steps after the last of two observed positions.
    a=t-age
    return beta*rho**age*((y[a]-y[a-k])-(s[a]-s[a-k]))

def scores_on(item,model):
    u,s=series(item)
    origins=range(WARM,len(s)-max(HORIZONS))
    d=model['delay']
    tables={key:[[0.,0.,0.,0.] for h in HORIZONS] for key in
            ('hold_increment','hold_displacement','replay_increment','refresh')}
    energy_inc=[0.]*len(HORIZONS)
    energy_disp=[0.]*len(HORIZONS)
    for t in origins:
        for i,h in enumerate(HORIZONS):
            energy_inc[i]+=(s[t+h]-s[t+h-1])**2
            energy_disp[i]+=(s[t+h]-s[t])**2
    for m,(gs,beta) in enumerate(model['families']):
        y,e=simulate(item,d,gs)
        rho=beta[1]
        for t in origins:
            held=forecast(u,t,y[t],e[t],d,gs,rho)
            replayed=forecast(u,t,y[t],e[t],d,gs,rho,replay=True)
            for i,h in enumerate(HORIZONS):
                inc=s[t+h]-s[t+h-1]
                disp=s[t+h]-s[t]
                for ar in (0,1):
                    j=2*m+ar
                    tables['hold_increment'][i][j]+=(held[i][ar]-inc)**2
                    tables['hold_displacement'][i][j]+=(held[i][2+ar]-disp)**2
                    tables['replay_increment'][i][j]+=(replayed[i][ar]-inc)**2
                err=e[t+1]
                tables['refresh'][i][m*2]+=err*err
                tables['refresh'][i][m*2+1]+=math.fsum(
                    (err-sparse_error(y,s,t,h,age,beta[h],rho))**2 for age in range(h))/h
    return dict(sse=tables,inc=energy_inc,disp=energy_disp,origins=len(origins))

def aggregate_scores(parts):
    if not parts:
        raise ValueError("no_test")
    def score(key,i):
        kind='disp' if key=='hold_displacement' else 'inc'
        idx=0 if key=='refresh' else i
        den=math.fsum(row[kind][idx] for row in parts)
        return [float(format(math.sqrt(math.fsum(row['sse'][key][i][k] for row in parts)/den),'.8g'))
                if den else None for k in range(4)]
    return {key:[score(key,i) for i in range(len(HORIZONS))] for key in parts[0]['sse']}

def compare(training,testing,delay,gain):
    model=fit_model(training,delay,gain)
    parts=[scores_on(item,model) for item in testing]
    return dict(horizons=HORIZONS,order=NAMES,origins=[q["origins"] for q in parts],
                model=model,pooled=aggregate_scores(parts),
                by_episode=[aggregate_scores([q]) for q in parts])


def anchor_from_training(training):
    """Optional integer baseline fitted within one joint from disjoint training episodes."""
    if not training:
        raise ValueError("empty_training")
    den=math.fsum(sumsquares(y-x for x,y in zip(s,s[1:])) for _,s in training)
    if not den:
        raise ValueError("no_training_energy")
    gains=sorted({j/40 for j in range(1,40)}|{1/6,1/3,2/3})
    def cost(da):
        d,a=da
        return math.fsum(sumsquares(simulate(part,d,(a,)*5)[1]) for part in training)/den
    return min(product(range(1,13),gains),key=cost)

