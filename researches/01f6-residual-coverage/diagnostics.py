"""01F.6. Residual and input diagnostics in index space, without device or data IO."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '01f5-shared-dynamics'))
try:
    from scoring import (N, JOINTS, STEPS, PITCH, ALPHAS, DIV, BLOCK, GAP, MIN_CHANGES,
                         Axis, Grid, schedule, InsufficientSupport, checked_matrix, number,
                         increments, energy, norm_error, correlation, drive, latent,
                         residuals, observe, combine)
finally:
    sys.path.pop(0)

ACF_LAGS = (1, 2, 3, 4, 8, 12)
INPUT_LAGS = (1, 2, 3, 4, 5, 6)
CUT = 4 * PITCH
STARTS = (0,) + tuple(range(STEPS % BLOCK, STEPS, BLOCK))
PARTS = tuple(zip(STARTS, STARTS[1:] + (STEPS,)))


def ratio(num, den):
    return number(num / den) if den else None


def rms_q(v):
    return number(math.sqrt(energy(v)/len(v)) / PITCH) if v else None


def corr(x, y):
    if len(x) != len(y):
        raise ValueError("unmatched_pairs")
    return correlation(x, y) if len(x) >= 2 else None


def sequential(v, lag=1, mask=None):
    """Only original endpoints at the specified distance. Never join across holes."""
    if lag < 1:
        raise ValueError("lag")
    idx = [i for i in range(len(v)-lag) if mask is None or (mask[i] and mask[i+lag])]
    return [v[i] for i in idx], [v[i+lag] for i in idx]


def within(windows, centered=False):
    """Lag one within each window, optionally subtract the two local endpoint means."""
    past, future = [], []
    for r in windows:
        if len(r) < 2:
            continue
        x, y = r[:-1], r[1:]
        if centered:
            mx = x[0] if min(x) == max(x) else math.fsum(x) / len(x)
            my = y[0] if min(y) == max(y) else math.fsum(y) / len(y)
            x = [v-mx for v in x]
            y = [v-my for v in y]
        past.extend(x)
        future.extend(y)
    return corr(past, future)


def extent(values):
    valid = [x for x in values if x is not None]
    return [len(valid), min(valid), max(valid)] if valid else [0, None, None]


def spread(v):
    """Sum of squares in the original 15+27*16 intervals, sorted only after summing."""
    chunks = sorted((energy(v[a:b]) for a, b in PARTS), reverse=True)
    total = math.fsum(chunks)
    if not total:
        return [None, None]
    count = next(k for k in range(1, len(chunks)+1) if math.fsum(chunks[:k]) >= .9*total)
    return [number(chunks[0]/total), count]


def coverage_row(v):
    signs = [1 if x > 0 else -1 for x in v if x]
    travel = math.fsum(map(abs, v))
    negative = math.fsum(-x for x in v if x < 0)
    return [signs.count(1), signs.count(-1), sum(a != b for a,b in zip(signs,signs[1:])),
            ratio(negative, travel), ratio(travel*travel, energy(v)), *spread(v)]


def starts_and_support(du, ds):
    # Reproduce 01F.4's at-risk set. Separate size and sign counts from isolated starts.
    quiet = isolated = 0
    for i in range(12, len(du)-12):
        if du[i] and not any(du[i-12:i]) and not any(ds[i-12:i+1]):
            quiet += 1
            if not any(du[i+1:i+13]):
                isolated += 1
    return {"u": coverage_row(du), "s": coverage_row(ds),
            "large_pm": [[sum(x > m*PITCH for x in du), sum(x < -m*PITCH for x in du)]
                         for m in (2, 4, 8)],
            "near_cut": [sum(abs(abs(x)/PITCH - m) <= .001 for x in du) for m in (2,4,8)],
            "quiet_isolated": [quiet, isolated]}


def concurrency(signals, threshold):
    hist = [0]*5
    solo = [0]*4
    for row in zip(*signals):
        changed = [j for j, v in enumerate(row) if abs(v) > threshold]
        hist[len(changed)] += 1
        if len(changed) == 1:
            solo[changed[0]] += 1
    return [hist, solo]


def moments(values, total):
    return [len(values), ratio(math.fsum(values), len(values)*PITCH),
            rms_q(values), ratio(energy(values), total)]


def cross_axis(inputs, errors, lag):
    """Simultaneous fixed residuals, with and without a mask based only on input history."""
    flags = [[any(du[max(0, i-lag-12):i-lag+1]) if i >= lag else False
              for i in range(len(du))] for du in inputs]
    rows = []
    for a in range(len(inputs)):
        for b in range(a+1, len(inputs)):
            both = [i for i, (x, y) in enumerate(zip(flags[a], flags[b])) if x and y]
            x, y = errors[a], errors[b]
            rows.append([a, b, corr(x,y), len(both), corr([x[i] for i in both], [y[i] for i in both])])
    return rows


def phases(du, errors, lag):
    """Assign the first possible driving tap to each error. Keep censored inputs separate."""
    buckets = [[] for _ in range(4)]
    bands = [[] for _ in range(4)]
    recent = []
    last = None
    for i, err in enumerate(errors):
        change = du[i-lag] if i >= lag else 0
        if change:
            last = i
            k = 1
            bands[2*(change < 0) + (abs(change) > CUT)].append(err)
        elif last is None:
            k = 0
        else:
            k = 2 if i-last <= 12 else 3
        buckets[k].append(err)
        recent.append(k in (1, 2))
    total = energy(errors)
    x, y = sequential(errors, mask=recent)
    return {"phase": [moments(v,total) for v in buckets],
            "signed": [moments(v,total) for v in bands],
            "recent_r1": [len(x), corr(x,y)], "changed_tail": sum(bool(x) for x in du[-lag:])}


def neighbor_probe(u, lag, gain, direction):
    """Distance between two model outputs for the SAME input. No target state enters."""
    reference = increments(latent(drive(u, lag), gain))
    w = drive(u, lag + direction/DIV)
    def difference(a):
        return [v-t for v,t in zip(increments(latent(w, a)), reference)]
    costs = [(energy(difference(a)), a) for a in ALPHAS]
    _, best = min(costs)
    delta = difference(best)
    return [rms_q(difference(gain)), number(best), rms_q(delta), *spread(delta)]


def fixed_summary(u, ds, lag, gain):
    du = increments(u)
    pred = latent(drive(u, lag), gain)
    e = residuals(pred, ds)
    er = residuals(observe(pred), ds)
    sse = energy(e)
    acf = [corr(*sequential(e, lag=k)) for k in ACF_LAGS]
    omissions = []
    for a, b in PARTS:
        keep = [not (a <= i < b) for i in range(STEPS)]
        omissions.append(corr(*sequential(e, mask=keep)))
    first = max(INPUT_LAGS)
    links = [corr(e[first:], du[first-k:STEPS-k]) for k in INPUT_LAGS]
    absolute = sorted(abs(x)/PITCH for x in e)
    result = {"rel": norm_error(sse, energy(ds)), "rms_q": rms_q(e),
              "bias_q": number(math.fsum(e)/(STEPS*PITCH)),
              "abs95_q": number(absolute[math.ceil(.95*STEPS)-1]),
              "over_q": sum(x>1 for x in absolute), "sse_blocks": spread(e),
              "acf": acf, "r1_omit": extent(omissions), "corr_du": links,
              "rounded": [norm_error(energy(er),energy(ds)),rms_q(er),corr(*sequential(er))],
              **phases(du,e,lag)}
    return e, result


def shared_windows(axes, grid, pairs, family, gap):
    """01F.5 schedule. Fit only prefixes, carrying simulated state across the gap."""
    windows = [[] for _ in axes]
    for b, js in pairs:
        cols = [axes[j].cost[False][b-gap] for j in js]
        k = grid.fit(combine(cols), family)
        for j in js:
            windows[j].append(axes[j].errors(k)[b:b+BLOCK])
    return windows


def window_summary(windows, den):
    err = [x for block in windows for x in block]
    return [norm_error(energy(err), den), rms_q(err), within(windows), within(windows, True)]


def analyze(states, actions, anchor, grid=None):
    lag, gain = anchor
    if type(lag) is not int or not 2 <= lag <= 11 or gain not in ALPHAS:
        raise ValueError("reference_outside_grid")
    sm, am = checked_matrix(states), checked_matrix(actions)
    if any(abs(x) > 1e6 or (x and abs(x) < 1e-20) for mat in (sm,am) for row in mat for x in row):
        raise ValueError("unsupported_numeric_range")
    signals = list(zip(zip(*sm), zip(*am)))
    counts = [[sum(x != 0 for x in increments(v)) for v in (u,s)] for s,u in signals]
    if any(min(c) < MIN_CHANGES for c in counts[:4]):
        raise InsufficientSupport("insufficient_axis_support")
    grid = grid or Grid()
    axes = [Axis(s, u, grid) for s,u in signals[:4]]
    pairs = schedule(axes)
    results, errors = {}, []
    for j, ax in enumerate(axes):
        u, du, ds = ax.u, ax.du, ax.ds
        e, summary = fixed_summary(u, ds, lag, gain)
        errors.append(e)
        starts = [b for b, js in pairs if j in js]
        den = math.fsum(energy(ds[b:b+BLOCK]) for b in starts)
        fixed = [e[b:b+BLOCK] for b in starts]
        results[JOINTS[j]] = {
            "coverage": starts_and_support(du,ds), "fixed": summary,
            "neighbors": [neighbor_probe(u,lag,gain,z) for z in (-1,1)],
            "paired": {"blocks": len(starts), "state_fraction": ratio(den,ax.total),
                       "fixed_sse_fraction": ratio(math.fsum(map(energy,fixed)),energy(e)),
                       "fixed": window_summary(fixed,den)}}
    for name, family, gap in (("I","I",0),("F","F",0),("I12","I",GAP),("F12","F",GAP)):
        all_windows = shared_windows(axes,grid,pairs,family,gap)
        for j, (ax,windows) in enumerate(zip(axes,all_windows)):
            den = math.fsum(energy(ax.ds[b:b+BLOCK]) for b,js in pairs if j in js)
            stats = results[JOINTS[j]]["paired"]
            stats[name] = window_summary(windows,den)
            if name == "I":
                stats["I_r1_omit"] = extent([within(windows[:i]+windows[i+1:])
                                             for i in range(len(windows))])
    return {"frames": N, "increments": STEPS, "procedure": "residual_support_v1",
            "series_shifted": False, "physical_onset_verified": False,
            "reference_d_alpha": [lag, number(gain)], "reference_retrospective": True,
            "pitch_hypothesis": number(PITCH), "acf_lags": list(ACF_LAGS),
            "input_lags": list(INPUT_LAGS), "joint_order": list(JOINTS[:4]),
            "phase_order": ["before","change","after_1_12","after_13_plus"],
            "signed_order": ["small_pos","large_pos","small_neg","large_neg"],
            "support_only": dict(zip(JOINTS[4:],counts[4:])),
            "pool_size_2_3_4": [sum(len(js)==k for b,js in pairs) for k in (2,3,4)],
            "fixed_cross": cross_axis([ax.du for ax in axes], errors, lag),
            "concurrency": {"u": concurrency([ax.du for ax in axes],0),
                            "s": concurrency([ax.ds for ax in axes],0),
                            "u_large": concurrency([ax.du for ax in axes],CUT)},
            "joints": results}
