"""Generate matched prefixes from individual pair differences, then audit offline.

Truth is used in data generation and post-run scoring only. The three
policies for stopping see identical prefixes and no future outcomes.
"""
from collections import Counter
import csv
import io
from math import ceil, sqrt
from random import Random

from stopping import MARGIN, PLAN, WEIGHTS, assess, looks

RULES = ("fixed", "completion", "stable")
COLUMNS = ("case", "cap", "rule", "scope", "seed", "reps", "early_yes", "early_open",
           "cap_yes", "cap_open", "released", "combined", "wrong_anywhere", "miss_on_release",
           "total_sessions", "sum_squared_sessions", "mean_sessions", "mcse_sessions",
           "median_sessions", "p90_sessions", "mean_attempts", "saved_percent",
           "only_fixed_combined", "only_this_combined")
HIST = ("case", "cap", "rule", "look", "yes", "open")


def csv_text(keys, rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def classification(name, rule):
    if name == "same_day":
        return "invalid_dependence"
    if name == "reversal" and rule == "stable":
        return "invalid_drift"
    return "in_scope"


def draw_pair(draw, gap, discord, hidden):
    """Integer bins 0,1,2 encode ACT-only success, equal outcomes, S-only success."""
    x = draw(2000)
    if x < discord-gap:
        return 0, 0
    if x < 2*discord:
        return (1, 2) if hidden and draw(5) < 2 else (2, 2)
    return 1, 1


def observe(draw, case, cap):
    """Yield snapshots of a single schedule, with draws shared across methods."""
    center, side, q, size = PLAN["cases_per_mille"][case]
    hidden = case == "missing"
    hist = [[0]*5 for _ in range(4)]
    last = 0
    h = 0
    for t in looks(cap):
        for i in range(last, t):
            if case == "reversal":
                h = 500 if i < cap//2 else -500
            elif case != "same_day" or i % 5 == 0:
                h = size if draw(2) else -size
            for j, g in ((0, center+h), (2, side+h)):
                a, b = draw_pair(draw, g, q, hidden)
                c, d = draw_pair(draw, g, q, hidden)
                hist[j][a+c] += 1
                hist[j+1][b+d] += 1
        last = t
        yield t, tuple(tuple(h) for h in hist)


def wrong(box, truth):
    """Check all continuous workload shares using the vertices of each segment.

    Ratios are represented as integer pairs. The vertices are the workload
    endpoints and any point where truth touches the signed practical margin.
    """
    for sign in (-1, 1):
        a, b = [sign*x-MARGIN for x in truth]
        c, d = [min(sign*lo, sign*hi)-MARGIN for lo, hi in box]
        for w in WEIGHTS:
            if a*(100-w)+b*w <= 0 < c*(100-w)+d*w:
                return True
        if a*b < 0:
            den = abs(a)+abs(b)
            if WEIGHTS[0]*den < 100*abs(a) < WEIGHTS[1]*den and c*abs(b)+d*abs(a) > 0:
                return True
    return False


def score(result, truth):
    if not result.signs:
        return False, False, False
    missed = any(not lo <= true <= hi for (lo, hi), true in zip(result.bands, truth))
    bad = wrong(result.bands, truth)
    if bad and not missed:
        raise ArithmeticError("Incorrect certification despite simultaneous containment")
    return not bad, bad, missed


def run_path(draw, case, cap):
    done = {}
    for t, hist in observe(draw, case, cap):
        for rule in ("completion", "stable"):
            if rule not in done:
                ans = assess(hist, cap, rule)
                if ans is not None:
                    done[rule] = ans
        if t == cap:
            done["fixed"] = assess(hist, cap, "fixed")
    locked, fixed = done["completion"], done["fixed"]
    if locked.signs != fixed.signs:
        raise ArithmeticError("Completion certificate changed final signs or release")
    if locked.signs and any(a > c or b < d for (a, b), (c, d) in zip(locked.bands, fixed.bands)):
        raise ArithmeticError("Early box excludes the full-schedule box")
    if fixed.signs and not done["stable"].signs:
        raise ArithmeticError("Stable rule missed an eligible cap decision")
    return done


def quantile(counts, fraction):
    need = ceil(sum(counts.values())*fraction)
    for t, count in sorted(counts.items()):
        need -= count
        if need <= 0:
            return t
    raise ValueError("Empty duration distribution")


def one(job):
    name, cap, seed, reps = job
    truth = PLAN["cases_per_mille"][name][:2]
    totals = {rule: Counter() for rule in RULES}
    draw = Random(seed).randrange
    for _ in range(reps):
        answers = run_path(draw, name, cap)
        scores = {rule: score(ans, truth) for rule, ans in answers.items()}
        for rule, ans in answers.items():
            counts = totals[rule]
            good, bad, miss = scores[rule]
            counts[ans.reason] += 1
            counts[ans.used, bool(ans.signs)] += 1
            counts["good"] += good
            counts["bad"] += bad
            counts["miss"] += miss
            counts["lost"] += scores["fixed"][0] and not good
            counts["gained"] += good and not scores["fixed"][0]
    rows, times = [], []
    for rule in RULES:
        c = totals[rule]
        spent = {t: c[t, True]+c[t, False] for t in looks(cap)}
        if sum(spent.values()) != reps:
            raise ArithmeticError("Incomplete trajectory count")
        s = sum(t*freq for t, freq in spent.items())
        ss = sum(t*t*freq for t, freq in spent.items())
        mean = s/reps
        se = sqrt((reps*ss-s*s)/(reps*reps*(reps-1)))
        values = (name, cap, rule, classification(name, rule), seed, reps, c["early_yes"],
                  c["early_open"], c["cap_yes"], c["cap_open"], c["good"]+c["bad"],
                  c["good"], c["bad"], c["miss"], s, ss, f"{mean:.4f}", f"{se:.4f}",
                  quantile(spent, .5), quantile(spent, .9), f"{mean*8:.4f}",
                  f"{100*(1-mean/cap):.4f}", c["lost"], c["gained"])
        rows.append(dict(zip(COLUMNS, values)))
        for t in looks(cap):
            times.append(dict(zip(HIST, (name, cap, rule, t, c[t, True], c[t, False]))))
    return rows, times


def run(workers=1):
    jobs = [(name, cap, PLAN["seed"]+100*j+i, PLAN["replicates_per_case_and_cap"])
            for j, cap in enumerate(PLAN["caps"]) for i, name in enumerate(PLAN["cases_per_mille"])]
    if workers == 1:
        results = list(map(one, jobs))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(one, jobs))
    return (csv_text(COLUMNS, [r for result, _ in results for r in result]),
            csv_text(HIST, [r for _, times in results for r in times]))
