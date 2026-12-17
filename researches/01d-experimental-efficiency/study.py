"""Generate synthetic paired experiments, operating counts and design choices."""
import csv
import io
import math
import random
from bisect import bisect_right
from collections import Counter
from itertools import accumulate

from method import BASELINE, HERE, PLAN, SCALED, flags, mc_guard

KS = PLAN["per_region_pairs"]
GRID = PLAN["also_test"] + list(range(PLAN["grid_start"], PLAN["grid_end"]+1, PLAN["grid_step"]))
DESIGNS = [(BASELINE, 2)] + [(SCALED, k) for k in KS]
# Central mean, lateral mean, discordance and session shock, in thousandths.
CASES = {
    "switch": (300, -300, 500, 200),
    "tie": (0, 0, 500, 200),
    "boundary": (50, 50, 500, 200),
    "small": (100, 100, 500, 200),
    "advantage": (250, 250, 500, 200),
    "drift": (-250, -250, 500, 200),
    "missing": (250, 250, 500, 200),
    "weak_switch": (200, -200, 500, 200),
    "high_discordance": (300, -300, 800, 200),
    "no_shock": (300, -300, 500, 0),
    "extreme": (0, 0, 1000, 1000),
    "same_day": (0, 0, 500, 400),
    "medium_discordance": (300, -300, 650, 200),
}
COLUMNS = ["case", "rule", "k", "sessions", "independent_units", "attempts", "seed", "reps",
           "covered", "precise", "endpoints", "wrong_anywhere", "combined", "unresolved"]
PAIRED = ["sessions", "seed", "reps", "both_pass", "only_01c", "only_scaled", "neither"]


def encode(columns, rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def read(name):
    with (HERE/name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def law(k, g, q, missing=False):
    """Integer masses for indices of the worst and best regional session score."""
    if k < 1 or not abs(g) <= q <= 1000:
        raise ValueError("Impossible regional law")
    hidden = 2*(q+g)//5 if missing else 0
    pair = {(0, 0): q-g, (1, 1): 2*(1000-q), (2, 2): q+g-hidden, (1, 2): hidden}
    scores = {(0, 0): 1}
    for _ in range(k):
        nxt = Counter()
        for (i, j), p in scores.items():
            for (a, b), v in pair.items():
                if v:
                    nxt[i+a, j+b] += p*v
        scores = nxt
    if sum(scores.values()) != 2000**k:
        raise ArithmeticError("Invalid generating probabilities")
    return scores


def sampler(masses, rng):
    scale = math.gcd(*masses.values())
    cuts = tuple(accumulate(v//scale for v in masses.values()))
    total = cuts[-1]
    states = tuple(masses)
    bits = (total-1).bit_length()
    draw = rng.getrandbits
    def sample():
        u = draw(bits)
        while u >= total:
            u = draw(bits)
        return states[bisect_right(cuts, u)]
    return sample


def generator(k, name, rng):
    c, l, q, a = CASES[name]
    return [[sampler(law(k, d+h, q, name == "missing"), rng) for d in (c, l)]
            for h in (-a, a)]


def blank(k):
    return [[0]*(2*k+1) for _ in range(4)]


def add(hist, a, b, c, d):
    hist[0][a] += 1
    hist[1][b] += 1
    hist[2][c] += 1
    hist[3][d] += 1


def row(name, rule, k, n, units, seed, reps, counts):
    entries = [name, rule, k, n, units, 4*k*n, seed, reps] + counts
    data = dict(zip(COLUMNS, entries))
    if name in ("tie", "boundary", "extreme") or name.startswith("same_day"):
        data["combined"] = data["endpoints"] = ""
    return data


def run_job(job):
    """All budgets and rules within a job share the simulated trajectory."""
    name, k, seed, reps, jobs = job
    truth = CASES[name][:2]
    rng = random.Random(seed)
    draws = generator(k, name, rng)
    budgets = sorted(jobs)
    if name == "drift" and any(n % 2 for n in budgets):
        raise ValueError("Fixed drift requires equal early and late groups")
    tally = {(rule, n): [0]*6 for n in budgets for rule in jobs[n]}
    paired = {n: [0]*4 for n in budgets if len(jobs[n]) == 2}
    for _ in range(reps):
        hist = blank(k)
        done = 0
        for n in budgets:
            for i in range(done, n):
                # Alternation has the same histogram law as half early, half late.
                center, side = draws[i % 2 if name == "drift" else rng.getrandbits(1)]
                a, b = center()
                c, d = side()
                add(hist, a, b, c, d)
            done = n
            passed = {}
            for rule in jobs[n]:
                events = flags(hist, truth, k, rule)
                counts = tally[rule, n]
                for i, v in enumerate(events):
                    counts[i] += v
                passed[rule] = events[4]
            if n in paired:
                index = 2*int(not passed[BASELINE]) + int(not passed[SCALED])
                paired[n][index] += 1
    rows = [row(name, rule, k, n, n, seed, reps, counts)
            for (rule, n), counts in tally.items()]
    comparisons = [dict(zip(PAIRED, [n, seed, reps]+counts)) for n, counts in paired.items()]
    return rows, comparisons


def day_control(n, seed, reps):
    """Fresh outcomes, shared latent shock every five sessions. Same data twice."""
    k, block = 2, 5
    if n % block:
        raise ValueError("Incomplete day")
    rng = random.Random(seed)
    draws = generator(k, "same_day", rng)
    totals = [[0]*6, [0]*6]
    for _ in range(reps):
        raw, daily = blank(k), blank(k*block)
        for _ in range(n//block):
            center, side = draws[rng.getrandbits(1)]
            x = y = 0
            for _ in range(block):
                a, b = center()
                c, d = side()
                add(raw, a, b, c, d)
                x += a
                y += c
            add(daily, x, x, y, y)
        for j, (hist, size) in enumerate(((raw, k), (daily, k*block))):
            for i, v in enumerate(flags(hist, (0, 0), size, SCALED)):
                totals[j][i] += v
    return [row("same_day_"+label, SCALED, k, n, n//block, seed, reps, counts)
            for label, counts in zip(("naive", "grouped"), totals)]


def run(jobs, workers):
    if workers == 1:
        results = list(map(run_job, jobs))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(run_job, jobs))
    return ([r for rows, _ in results for r in rows],
            [p for _, pairs in results for p in pairs])


def screen(workers=1):
    tasks = [("switch", k, PLAN["screen_seed"]+k, PLAN["screen_reps"],
              {n: [rule for rule, size in DESIGNS if size == k] for n in GRID}) for k in KS]
    return run(tasks, workers)[0]


def choose(screen_rows):
    """One budget per design. Never retune it on the independent check."""
    keys = [(r["rule"], int(r["k"]), int(r["sessions"])) for r in screen_rows]
    if sorted(keys) != sorted((rule, k, n) for rule, k in DESIGNS for n in GRID):
        raise ValueError("Missing or repeated design/grid cells")
    radius = mc_guard(len(keys), PLAN["screen_reps"])
    selected = {}
    for rule, k in DESIGNS:
        passing = [int(r["sessions"]) for r in screen_rows
                   if (r["rule"], int(r["k"])) == (rule, k)
                   and int(r["combined"])/int(r["reps"])-radius >= PLAN["goal"]]
        if not passing:
            raise ValueError(f"No budget passes for {rule} k={k} in this grid")
        selected[rule, k] = min(passing)
    return selected


def check(selected, workers=1):
    tasks = []
    for k in KS:
        rules = [method for method, size in DESIGNS if size == k]
        budgets = {n-d for (method, size), n in selected.items()
                   for d in (0, PLAN["grid_step"]) if size == k}
        if k == 2:
            budgets.add(320)  # 01C's original coarse-grid report
        tasks.append(("switch", k, PLAN["check_seed"]+k, PLAN["check_reps"],
                      {n: rules for n in budgets}))
    return run(tasks, workers)


def stress(selected, workers=1):
    tasks = []
    for i, name in enumerate(CASES):
        if name in ("switch", "same_day", "medium_discordance"):
            continue
        for k in KS:
            jobs = {}
            for (rule, size), n in selected.items():
                if size == k:
                    jobs.setdefault(n, []).append(rule)
            tasks.append((name, k, PLAN["stress_seed"]+i*100+k, PLAN["stress_reps"], jobs))
    rows = run(tasks, workers)[0]
    rows.extend(day_control(selected[SCALED, 2], PLAN["stress_seed"]+9999, PLAN["check_reps"]))
    return rows


def sensitivity(workers=1):
    """Follow-up only. Fresh random streams, no change to the original selections."""
    s = PLAN["sensitivity"]
    grid = [n for a, b, step in s["grid"] for n in range(a, b+1, step)]
    jobs = [(name, s["k"], s["seed"]+i, s["reps"],
             {n: [BASELINE, SCALED] for n in grid}) for i, name in enumerate(s["cases"])]
    return run(jobs, workers)[0]


def thresholds(rows):
    """First tested budget to clear the simultaneous simulation-error guard."""
    s = PLAN["sensitivity"]
    radius = mc_guard(len(rows), s["reps"])
    results = {}
    for case in s["cases"]:
        for rule in (BASELINE, SCALED):
            good = [int(r["sessions"]) for r in rows if r["case"] == case and r["rule"] == rule
                    and int(r["combined"])/int(r["reps"]) - radius >= PLAN["goal"]]
            results[case, rule] = min(good, default=None)
    return results
