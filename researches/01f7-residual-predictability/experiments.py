"""Deterministic 448-row controls. The targets are generated independently of the learner."""
import csv
import io
import itertools
from pathlib import Path
import sys
import predict as p

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'01f5-shared-dynamics'))
try:
    from controls import noise, f32, construct
finally:
    sys.path.pop(0)


CASES = ('matched','independent_steps','persistent_steps','noisy_levels',
         'second_order','sign_and_size','one_way')


def inputs(j,case):
    # Both magnitude groups. The last case removes negative increments.
    values = list(noise(121+j*21))
    steps = [(.125 if abs(v)<.5 else .75) * (-1 if case!='one_way' and v<0 else 1)
             for v in values[1:]]
    return list(itertools.accumulate(steps,initial=0.))


def generate(case):
    if case not in CASES:
        raise ValueError(case)
    states,actions = [],[]
    for j in range(4):
        u = inputs(j,case)
        z = [0.]
        # Direct recursion in levels. The first changed input can affect row four.
        for t in range(1,len(u)):
            i = max(0,t-3)
            change = u[i]-u[max(0,i-1)]
            gain = .5
            if case=='sign_and_size' and change:
                sign = 1 if change>0 else -1
                gain += sign*(.075 if abs(change)>.35 else -.075)
            mom = .30 if case=='second_order' else 0.
            prev = z[-2] if t>1 else 0.
            z.append((1-gain+mom)*z[-1]-mom*prev+gain*u[i])
        if case in ('noisy_levels','independent_steps','persistent_steps'):
            drift = error = 0.
            coeff = .75 if case=='persistent_steps' else 0.
            for i,v in enumerate(noise(991+53*j)):
                if not i:
                    continue
                error = coeff*error+v/16
                drift += error
                z[i] += error if case=='noisy_levels' else drift
        states.append([f32(y) for y in z])
        actions.append(u)
    six = lambda x: [list(row)+[0.,0.] for row in zip(*x)]
    return six(states),six(actions)


def table(reports):
    buf = io.StringIO()
    writer = csv.writer(buf,lineterminator='\n')
    writer.writerow(['case','evaluation','time_blocks','I','AR','S2','DA','AR_no_updates',
                     'DA_supported_steps','nonzero_beta_blocks'])
    for case in CASES:
        for name in ('full447','guard12','forward'):
            out = reports[case][name]
            eligible = sum(z['DA_supported'][0] for z in out['per_joint'].values())
            writer.writerow([case,name,out['time_blocks'],*out['macro'],
                             out.get('AR_no_updates',[''])[0],eligible,out.get('S2_nonzero_blocks','')])
    return buf.getvalue()


def reports():
    return {case:p.analyze(*generate(case)) for case in CASES}
