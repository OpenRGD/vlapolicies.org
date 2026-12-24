"""Offline, input-conditioned simulations. No observation feedback after row zero."""
import math
from pathlib import Path
import sys

# Standalone checkout use. The single-file build embeds the selected definitions.
sys.path.insert(0,str(Path(__file__).resolve().parent.parent / "01f2-offline-trajectories"))
try:
    from trajectory import N, JOINTS, correlation, checked_matrix
finally:
    sys.path.pop(0)

LAGS = tuple(range(1, 13))
ALPHAS = tuple(sorted({j / 40 for j in range(1, 40)} | {1/3, 1/6, 2/3}))
FAMILIES = ("D", "G", "DG", "Q")
PITCH = 360 / 4095
BLOCK = 16
MIN_CHANGES = 12


def increments(x):
    return [v-u for u, v in zip(x, x[1:])]


def number(v):
    if v is None:
        return None
    if not math.isfinite(v):
        raise ValueError("nonfinite_result")
    return float(format(v, ".7g")) if v else 0.0


def energy(x):
    return math.fsum(v*v for v in x)


def norm_error(sse, total):
    return number(math.sqrt(sse/total)) if total else None


def parameters(family):
    if family not in FAMILIES:
        raise ValueError("family")
    delays = LAGS if family == "D" else LAGS[1:] if family == "DG" else (1,)
    gains = (1.0,) if family == "D" else ALPHAS
    return [(d, a) for d in delays for a in gains]


def rollout(u, d, alpha, quantize=False, scale=1.0, phase=0.0):
    """Output displacement relative to the starting state. Prehistory holds u[0]."""
    if not u or d not in LAGS or not 0 < alpha <= 1 or scale <= 0 or abs(phase)>=0.5:
        raise ValueError("response_settings")
    z = 0.0
    predicted = [0.0]*min(len(u), d)
    for k in range(d, len(u)):
        value = scale * (u[k-d] - u[0])
        z = value if alpha == 1.0 else z + alpha*(value-z)
        predicted.append(PITCH*round(z/PITCH+phase) if quantize else z)
    return predicted


def held_blocks(ds, du, guard=0):
    """Expanding prefixes, block ends aligned with episode end. All families share splits."""
    if len(ds) != len(du) or guard < 0:
        raise ValueError("split")
    n = len(ds)
    out = []
    for lo in range(n % BLOCK, n, BLOCK):
        end = lo - guard
        if end > 0 and min(sum(x != 0 for x in signal[:end]) for signal in (du, ds)) >= MIN_CHANGES:
            out.append((end, lo, lo + BLOCK))
    return out


def evaluate(s, u, family, blocks, scale=1.0):
    """Score every pair in the rolling split once. Fit on prefixes only."""
    ds = increments(s)
    total = energy(ds)
    if not total:
        raise ValueError("constant_state")
    ref = [x-s[0] for x in s]
    rows = []
    for d, a in parameters(family):
        p = rollout(u, d, a, family == "Q", scale)
        err2 = [(v-w)**2 for v,w in zip(increments(p), ds)]
        # Each candidate is a causal simulation of u. Prefix costs never see future state.
        rows.append((math.fsum(err2), d, a, err2, p))
    rows.sort(key=lambda t:(t[1],t[2]))
    best = min(rows, key=lambda t:t[0])
    loss,d,a,_,p = best
    # Keep every best-equivalent combination. Never use full-fit selection to break a prefix tie.
    wins = [(lag,g) for l,lag,g,_,_ in rows if l == loss]
    by_lag = {}
    for l,lag,_,_,_ in rows:
        by_lag[lag] = min(l, by_lag.get(lag,math.inf))
    out = {"lag":d, "alpha":number(a), "ties":len(wins),
           "rel":norm_error(loss,total),
           "pos_mae_pct":number(100*math.fsum(abs(x-y) for x,y in zip(p,ref))
                                /len(ref)/(max(s)-min(s)))}
    if len(by_lag)>1:
        out["rel_by_lag"] = [norm_error(v,total) for v in by_lag.values()]
    # Compute each prefix without subtracting future costs. Keep full precision before selection.
    costs = [0.0]*len(rows)
    last = 0
    losses = []
    for end,lo,hi in blocks:
        if not (last <= end <= lo < hi <= len(ds)):
            raise ValueError("invalid_split")
        for j,t in enumerate(rows):
            costs[j] = math.fsum([costs[j], *t[3][last:end]])
        last = end
        choice = min(range(len(rows)), key=costs.__getitem__)
        err = rows[choice][3]
        losses.append(math.fsum(err[lo:hi]))
    return out, losses


def rolling(s, u, guard=0):
    """A rank is descriptive and is withheld when the evaluation signal is constant."""
    ds, du = increments(s), increments(u)
    blocks = held_blocks(ds, du, guard)
    E = [energy(ds[lo:hi]) for _,lo,hi in blocks]
    total = math.fsum(E)
    moving = sum(v > 0 for v in E)
    report = {"guard":guard, "blocks":len(blocks), "moving_blocks":moving,
              "tested_steps":BLOCK*len(blocks),
              "changes":[sum(v != 0 for _,lo,hi in blocks for v in signal[lo:hi])
                         for signal in (du,ds)],
              "first_test_step":blocks[0][1] if blocks else None,
              "state_energy_fraction":number(total/energy(ds)) if energy(ds) else None}
    full, scores, losses = {}, {}, {}
    for m in FAMILIES:
        full[m], losses[m] = evaluate(s,u,m,blocks)
        scores[m] = norm_error(math.fsum(losses[m]),total)
    report["rel"] = scores
    report["best"] = [m for m,x in scores.items() if x==min(scores.values())] if total else []
    # Remove one scored block at a time, retaining the already fitted causal predictions.
    omit = {m:0 for m in FAMILIES}
    multi = undefined = 0
    for j in range(len(blocks)):
        e = math.fsum(E[:j]+E[j+1:])
        if not e:
            undefined += 1
            continue
        reduced = {m:norm_error(math.fsum(z[:j]+z[j+1:]),e) for m,z in losses.items()}
        winners = [m for m in FAMILIES if reduced[m]==min(reduced.values())]
        if len(winners)==1:
            omit[winners[0]] += 1
        else:
            multi += 1
    report["omit_score_block"] = [*[omit[m] for m in FAMILIES],multi,undefined]
    return full,report


def starts(ds,du):
    """First nonzero state increment after a new command following joint quiet."""
    hist = [0]*5
    isolated = [0]*5
    opposite = 0
    for i in range(12,len(du)-12):
        if not du[i] or any(du[i-12:i]) or any(ds[i-12:i+1]):
            continue
        k = next((k for k in LAGS if ds[i+k]),0)
        idx = min(k,4)-1 if k else 4
        hist[idx] += 1
        if k and du[i]*ds[i+k]<0:
            opposite += 1
        if not any(du[i+1:i+13]):
            isolated[idx] += 1
    return {"quiet":hist, "isolated":isolated, "opposite":opposite}


def compare_axis(s,u):
    ds,du = increments(s),increments(u)
    ns,nu = (sum(x != 0 for x in v) for v in (ds,du))
    fixed=range(12,len(du)-12)
    out = {"changes":[nu,ns]}
    if min(ns,nu)<MIN_CHANGES:
        return dict(out,status="support_only")
    # Keep the earlier 423-pair statistic separate from the 447-step loss.
    r = [correlation([du[i] for i in fixed], [ds[i+d] for i in fixed]) for d in LAGS]
    valid = [v for v in r if v is not None]
    out["corr_peak_positive"] = [k for k,v in zip(LAGS,r) if v==max(valid)] if valid else []
    out["corr_at_3"] = r[2]
    out["discordant_at_3"] = sum(bool(du[i]) != bool(ds[i+3]) for i in fixed)
    out["events"] = starts(ds,du)
    # Exact first-order recursion with positive gain cannot yield a flat next
    # state when one change is nonzero and the two changes have no opposing sign.
    out["G_zero_conflicts"] = sum((x!=0 or y!=0) and x*y>=0 and z==0
                                   for x,y,z in zip(du,ds,ds[1:]))
    out["lattice_max_fraction"] = number(max(abs(v-round(v))
                                    for v in ((x-s[0])/PITCH for x in s)))
    out["full"],out["forward"] = rolling(s,u)
    _,g = rolling(s,u,12)
    out["guard12"] = {k:g[k] for k in ("blocks","moving_blocks","rel","best")}
    # Test sensitivity of the Q observation grid, holding the G response fixed.
    d = 1
    alpha = out["full"]["G"]["alpha"]
    a = min(ALPHAS, key=lambda a:abs(a-alpha))
    out["Q_at_G_alpha"] = []
    for phase in (-0.25, 0.0, 0.25):
        dq = increments(rollout(u,d,a,True,phase=phase))
        out["Q_at_G_alpha"].append(norm_error(energy([x-y for x,y in zip(dq,ds)]),energy(ds)))
    out["status"] = "descriptive_only"
    return out


def compare_episode(states, actions):
    sm, am = checked_matrix(states), checked_matrix(actions)
    # This numerical bound is deliberately much wider than the recorded ranges.
    if any(abs(x)>1e6 or (x and abs(x)<1e-20) for mat in (sm,am) for row in mat for x in row):
        raise ValueError("unsupported_numeric_range")
    result = {}
    for j,(key,s,u) in enumerate(zip(JOINTS,zip(*sm),zip(*am))):
        if j>=4:
            result[key] = {"status":"support_only",
                          "changes":[sum(x!=0 for x in increments(seq)) for seq in (u,s)]}
        else:
            result[key] = compare_axis(s,u)
    return {"frames":N,"increments":N-1,"procedure":"response_grid_v1",
            "model_order":list(FAMILIES),"pitch_hypothesis":number(PITCH),
            "event_bins":["1","2","3","4_to_12","none"],
            "series_shifted":False,"physical_onset_verified":False,
            "joints":result}
