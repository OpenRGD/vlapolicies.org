"""Causal time-index models for the 01F.5 simulated controls and offline reader."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '01f4-response-dynamics'))
try:
    from response import (N, JOINTS, LAGS, ALPHAS, MIN_CHANGES, PITCH, BLOCK, checked_matrix,
                          held_blocks, increments, energy, number, norm_error, correlation)
finally:
    sys.path.pop(0)

from array import array

DIV = 8
GAP = 12
STEPS = N - 1
FAMILY = ("I", "F", "IQ", "FQ")
MODELS = tuple(f + suffix for f in FAMILY for suffix in ("_individual", "_shared"))
NEAR = 1.02


class Grid:
    """One resolution for training and scoring. F includes the integer candidates."""
    def __init__(self, ticks=None, gains=ALPHAS):
        ticks = tuple(range(DIV, DIV * max(LAGS) + 1)) if ticks is None else tuple(ticks)
        if not ticks or tuple(sorted(set(ticks))) != ticks or any(
                type(t) is not int or not DIV <= t <= DIV * max(LAGS) for t in ticks):
            raise ValueError("delay_grid")
        if not gains or tuple(sorted(set(gains))) != tuple(gains) or not all(0 < a < 1 for a in gains):
            raise ValueError("gain_grid")
        self.grid = [(t / DIV, a) for t in ticks for a in gains]
        self.subsets = {"F": tuple(range(len(self.grid))),
                        "I": tuple(k for k, (d, _) in enumerate(self.grid) if d.is_integer()),
                        "DG": tuple(k for k, (d, _) in enumerate(self.grid)
                                    if d >= 2 and d.is_integer())}
        if not self.subsets["DG"]:
            raise ValueError("integer_reference_missing")

    def fit(self, scores, family):
        return min(self.subsets[family.rstrip("Q")], key=scores.__getitem__)


def drive(u, d):
    """Return x at delayed rows t=1..447, linearly interpolated from past inputs."""
    m = math.floor(d)
    f = d - m
    if not 1 <= d <= max(LAGS) or len(u) != N:
        raise ValueError("delay_scope")
    x = [v - u[0] for v in u]
    # At t=m the newest tap is x[0]=0. Both earlier taps are zero.
    w = [0.0] * m
    if f:
        w.extend((1 - f) * x[k] + f * x[k-1] for k in range(1, N-m))
    else:
        w.extend(x[1:N-m])
    return w


def latent(w, a):
    p = [0.0]
    z = 0.0
    for target in w:
        z += a * (target - z)
        p.append(z)
    return p


def observe(p, phase=0.0):
    # Only the observation is rounded. Initial displacement remains zero.
    if abs(phase) >= 0.5:
        raise ValueError("phase")
    return [PITCH * round(v / PITCH + phase) for v in p]


def residuals(p, ds):
    return [v - w - y for v, w, y in zip(p[1:], p, ds)]


def combine(columns):
    """Equal weight per axis after dividing each prefix SSE by its own energy."""
    if not columns:
        raise ValueError("empty_pool")
    return [math.fsum(cell) / len(columns) for cell in zip(*columns)]


def macro(sse, energies):
    if not energies or any(x <= 0 for x in energies):
        return None
    return number(math.sqrt(math.fsum(x / y for x, y in zip(sse, energies)) / len(energies)))


def peak_set(grid, scores):
    """Descriptive projections of a near-minimum set, never confidence bounds."""
    k = grid.fit(scores, "F")
    best = math.sqrt(scores[k])
    near = [(d, a) for v, (d, a) in zip(scores, grid.grid)
            if math.sqrt(v) <= NEAR * best + 1e-12]
    delay = [d for d, a in near]
    alpha = [a for d, a in near]
    centroid = [d + (1-a)/a for d, a in near]
    return [len(near), *[number(x) for v in (delay, alpha, centroid) for x in (min(v), max(v))]]


class Axis:
    """Materialize normalized prefix losses, never a fit using later targets."""
    def __init__(self, s, u, grid):
        self.u = u
        self.ds = increments(s)
        self.du = increments(u)
        self.grid = grid
        self.total = energy(self.ds)
        self.blocks = {g: held_blocks(self.ds, self.du, g) for g in (0, GAP)}
        ends = {end for blocks in self.blocks.values() for end, _, _ in blocks}
        cuts = sorted(ends | {STEPS})
        self.cost = {q: {end: array("d") for end in cuts} for q in (False, True)}
        self.cache = {}
        last_d = None
        spans = [(lo, hi, energy(self.ds[:hi])) for lo, hi in zip([0] + cuts, cuts)]
        if any(e <= 0 for _, _, e in spans):
            raise ValueError("empty_prefix_energy")
        for d, a in grid.grid:
            if d != last_d:
                w = drive(u, d)
                last_d = d
            p = latent(w, a)
            for q, predicted in ((False, p), (True, observe(p))):
                sq = [r * r for r in residuals(predicted, self.ds)]
                acc = 0.0
                table = self.cost[q]
                for lo, hi, e in spans:
                    acc = math.fsum([acc, *sq[lo:hi]])
                    table[hi].append(acc/e)

    def errors(self, k, q=False, phase=0.0):
        """Re-simulate from the start. Reuse only previously requested predictions."""
        key = (k, q, phase)
        if key not in self.cache:
            d, a = self.grid.grid[k]
            p = latent(drive(self.u, d), a)
            self.cache[key] = residuals(observe(p, phase) if q else p, self.ds)
        return self.cache[key]

    def reference(self):
        # Original 01F.4 eligibility and delay range. This is separate from the paired mask.
        full = self.cost[False][STEPS]
        k = self.grid.fit(full, "DG")
        out = {"fit": fit_row(self.grid, full, k)}
        for gap, key in ((0, "forward"), (GAP, "guard12")):
            sse, den = [], []
            for end, b, stop in self.blocks[gap]:
                idx = self.grid.fit(self.cost[False][end], "DG")
                sse.append(energy(self.errors(idx)[b:stop]))
                den.append(energy(self.ds[b:stop]))
            out[key] = [len(den), norm_error(math.fsum(sse), math.fsum(den))]
        return out


def fit_row(grid, scores, k):
    d, a = grid.grid[k]
    return [d, number(a), number(math.sqrt(scores[k]))]


def full_fit(axes, grid):
    out = {}
    for family in FAMILY:
        q = family.endswith("Q")
        costs = [ax.cost[q][STEPS] for ax in axes]
        pooled = combine(costs)
        k = grid.fit(pooled, family)
        own = [grid.fit(c, family) for c in costs]
        # Hold out the entire target joint. Other joints may use the whole episode.
        other = [grid.fit(combine(costs[:j] + costs[j+1:]), family)
                 for j in range(len(axes))]
        indiv = [fit_row(grid, c, idx) for c, idx in zip(costs, own)]
        result = {"individual": indiv,
                  "individual_macro": macro([c[t] for c, t in zip(costs, own)], [1]*4),
                  "shared": fit_row(grid, pooled, k),
                  "shared_rel": [number(math.sqrt(c[k])) for c in costs],
                  "held_joint_rel": [number(math.sqrt(c[t])) for c, t in zip(costs, other)]}
        if family.startswith("F"):
            result["near"] = [peak_set(grid, c) for c in [pooled, *costs]]
        if family == "FQ":
            # Never optimize a phase on the target. Hold the selected d and alpha fixed.
            result["phase_at_shared"] = [
                [norm_error(energy(ax.errors(k, quant, phase)), ax.total)
                 for quant, phase in ((False, 0), (True, -0.25), (True, 0), (True, 0.25))]
                for ax in axes]
        out[family] = result
    return out


def interval_check(axes, grid):
    """Lower envelope over continuous interpolations at the tested gains. Full fit only."""
    indices = {m: [k for k, (d, a) in enumerate(grid.grid) if d == m] for m in LAGS}
    if not all(indices.values()):
        return None  # abbreviated test grids
    # Zero-extend du at the start. First-order filtering and shifts are contractions.
    lag_energy = math.fsum(energy(increments([0.0]+ax.du))/ax.total for ax in axes)/len(axes)
    budget = PITCH * math.sqrt(STEPS * math.fsum(1/ax.total for ax in axes)/len(axes))
    costs = [ax.cost[False][STEPS] for ax in axes]
    floors = [math.fsum(min(c[k] for k in indices[m]) for c in costs)/len(axes) for m in LAGS]
    pooled = combine(costs)
    quant = combine([ax.cost[True][STEPS] for ax in axes])
    bounds, raw, rounded = [], [], []
    for m, left, right in zip(LAGS, floors, floors[1:]):
        f = max(0.0, min(1.0, 0.5+(left-right)/(2*lag_energy))) if lag_energy else float(right < left)
        lower = math.sqrt(max(0.0, (1-f)*left + f*right - f*(1-f)*lag_energy))
        choices = [k for k, (d, a) in enumerate(grid.grid) if m <= d <= m+1]
        bounds.append(number(lower))
        raw.append(number(math.sqrt(min(pooled[k] for k in choices))))
        rounded.append(number(math.sqrt(min(quant[k] for k in choices))))
    return {"delay_step_cap": number(math.sqrt(lag_energy)), "rounding_cap": number(budget),
            "integer_relaxed": [number(math.sqrt(x)) for x in floors],
            "interval_lower_F": bounds, "shared_F_grid": raw, "shared_FQ_grid": rounded}


def schedule(axes):
    # Require the stricter support rule in BOTH passes. One contributor cannot test pooling.
    allowed = [{b for _, b, _ in ax.blocks[GAP]} for ax in axes]
    pairs = []
    for b in sorted(set.union(*allowed)):
        ready = tuple(j for j, blocks in enumerate(allowed) if b in blocks)
        if len(ready) >= 2:
            pairs.append((b, ready))
    return pairs


def coverage(axes, pairs):
    covered = []
    for j, ax in enumerate(axes):
        tests = [energy(ax.ds[b:b+BLOCK]) for b, js in pairs if j in js]
        covered.append([len(tests), sum(x > 0 for x in tests), number(math.fsum(tests)/ax.total)])
    return covered


def winners(scores):
    valid = [s for s in scores if s is not None]
    return [MODELS[i] for i, s in enumerate(scores) if s == min(valid)] if valid else []


def pooled_scores(rows, size=4):
    # rows: one time block -> (axis, sum ds^2, model-specific SSE) for each eligible axis.
    cells = [[row for block in rows for row in block if row[0] == j] for j in range(size)]
    den = [math.fsum(row[1] for row in cell) for cell in cells]
    costs = [[math.fsum(row[2][k] for row in cell) for k in range(len(MODELS))] for cell in cells]
    return ([macro(v, den) for v in zip(*costs)],
            [[norm_error(x, e) for x in v] for v, e in zip(costs, den)])


def diagnose(samples):
    """Descriptive residual check for the shared F model on its paired forward blocks."""
    # Use the most recent prior action increment for all candidates. Never sort by target error.
    # Per class: number of observations, signed mean and RMS in units of the assumed pitch.
    bands = [[] for _ in range(5)]
    left, right = [], []
    for previous, residual in samples:
        left.extend(residual[:-1])
        right.extend(residual[1:])
        for change, error in zip(previous, residual):
            k = 0 if not change else 1 + 2 * (change < 0) + (abs(change) > 4 * PITCH)
            bands[k].append(error / PITCH)
    return {"r1": correlation(left, right) if left else None,
            "bands": [[len(v), number(math.fsum(v)/len(v)), number(math.sqrt(energy(v)/len(v)))]
                      if v else [0, None, None] for v in bands]}


def paired(axes, grid, pairs, gap):
    rows = []
    diagnostics = [[] for _ in axes]
    selected = {family: [] for family in ("F", "FQ")}
    for b, js in pairs:
        end = b - gap
        span = slice(b, b+BLOCK)
        losses = {j: [] for j in js}
        for family in FAMILY:
            q = family.endswith("Q")
            costs = [axes[j].cost[q][end] for j in js]
            k = grid.fit(combine(costs), family)
            if family in selected:
                selected[family].append(grid.grid[k])
            for j, cost in zip(js, costs):
                idx = grid.fit(cost, family)
                ax = axes[j]
                rs = ax.errors(k, q)[span]
                losses[j].extend((energy(ax.errors(idx, q)[span]), energy(rs)))
                if not gap and family == "F":
                    diagnostics[j].append((ax.du[b-1:b+BLOCK-1], rs))
        rows.append([(j, energy(axes[j].ds[span]), losses[j]) for j in js])
    scores, by_joint = pooled_scores(rows)
    all_four = [block for block in rows if len(block) == 4]
    strict, _ = pooled_scores(all_four)
    omit_counts = [0] * (len(MODELS) + 2)
    for h in range(len(rows)):
        win = winners(pooled_scores(rows[:h]+rows[h+1:])[0])
        pos = MODELS.index(win[0]) if len(win) == 1 else (-2 if win else -1)
        omit_counts[pos] += 1
    picks = {}
    for family, sel in selected.items():
        picks[family] = ([sum(not d.is_integer() for d, _ in sel),
                          *[number(t) for v in zip(*sel) for t in (min(v), max(v))]]
                         if sel else None)
    out = {"macro": scores, "best": winners(scores), "per_joint": by_joint,
           "all4_macro": strict, "omit_one_time_block": omit_counts, "shared_picks": picks}
    if not gap:
        out["shared_F_residuals"] = [diagnose(v) for v in diagnostics]
    return out


def retrospective(axes, pairs, grid, anchor):
    # Prior inspection may have informed this reference. It never enters the rankings.
    k = grid.grid.index(anchor)
    table = {}
    for name, q in (("latent", False), ("rounded", True)):
        full = [ax.cost[q][STEPS][k] for ax in axes]
        e, r = [], []
        for j, ax in enumerate(axes):
            blocks = [slice(b, b + BLOCK) for b, js in pairs if j in js]
            e.append(math.fsum(energy(ax.ds[s]) for s in blocks))
            r.append(math.fsum(energy(ax.errors(k, q)[s]) for s in blocks))
        table[name] = {"full": [number(math.sqrt(v)) for v in full],
                       "full_macro": macro(full, [1]*4),
                       "paired": [norm_error(x, y) for x, y in zip(r, e)],
                       "paired_macro": macro(r, e)}
    return {"d_alpha": list(anchor), "eligible_for_ranking": False, **table}


class InsufficientSupport(ValueError):
    pass


def analyze(states, actions, grid=None, anchor=None):
    sm, am = checked_matrix(states), checked_matrix(actions)
    if any(abs(x) > 1e6 or (x and abs(x) < 1e-20) for mat in (sm, am) for row in mat for x in row):
        raise ValueError("unsupported_numeric_range")
    signals = list(zip(zip(*sm), zip(*am)))
    counts = [[sum(x != 0 for x in increments(v)) for v in (u, s)] for s, u in signals]
    if any(min(c) < MIN_CHANGES for c in counts[:4]):
        raise InsufficientSupport("insufficient_axis_support")
    grid = grid or Grid()
    axes = [Axis(s, u, grid) for s, u in signals[:4]]
    pairs = schedule(axes)
    out = {"frames": N, "increments": STEPS, "procedure": "shared_grid_v1",
           "series_shifted": False, "physical_onset_verified": False,
           "joint_order": list(JOINTS[:4]), "changes_action_state": counts[:4],
           "support_only": dict(zip(JOINTS[4:], counts[4:])), "model_order": list(MODELS),
           "pitch_hypothesis": number(PITCH), "delay_step": 1 / DIV,
           "candidate_counts_I_F": [len(grid.subsets[k]) for k in ("I", "F")],
           "dg_01f4": [ax.reference() for ax in axes],
           "fit447": full_fit(axes, grid),
           "profile447": interval_check(axes, grid),
           "paired_support": {"block_size": BLOCK, "by_pool_size_2_3_4":
                              [sum(len(js) == m for _, js in pairs) for m in (2, 3, 4)],
                              "per_joint": coverage(axes, pairs),
                              "all4": coverage(axes, [(b, js) for b, js in pairs if len(js) == 4])},
           "forward": paired(axes, grid, pairs, 0),
           "guard12": paired(axes, grid, pairs, GAP)}
    if anchor is not None:
        out["retrospective_reference"] = retrospective(axes, pairs, grid, anchor)
    return out
