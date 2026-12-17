"""Re-estimate all 392 cells in the 01D follow-up, with fresh draws.

No code from the original study is imported. The input is the published table,
read for its cell definitions and for comparisons after numerical evaluation.
"""
from functools import lru_cache
from math import exp, log, prod, sqrt
from random import Random
import csv

from stopping import HERE, PLAN, LEVELS, bands, qualifies
from experiment import csv_text, draw_pair, wrong

SOURCE = HERE.parent/PLAN["previous_folders"][1]/"sensitivity.csv"
CASES = ("switch", "medium_discordance", "high_discordance", "weak_switch")
SESSIONS = tuple(range(200, 601, 10)) + tuple(range(650, 1001, 50))
REPS = 6000
FIELDS = ("case", "sessions", "rule", "seed", "reps", "published", "fresh",
          "change_pp", "fresh_covered", "fresh_wrong_anywhere")
M = 2*len(CASES)*len(SESSIONS)


@lru_cache(maxsize=2048)
def mixture_table(m):
    # Multiply all denominators by 100. The component weights are equal.
    denom = 100*(1000+m)
    rows = [tuple(denom + z*(x-m) for x in LEVELS) for z in (10, 25, 50, 75, 95)]
    return denom, rows, [tuple(log(v/denom) for v in row) for row in rows]


def below(h, m, direct=False):
    denom, rows, logs = mixture_table(m)
    if not direct:
        total = 0.0
        a, b, c, d, e = h
        for p, q, r, s, t in logs:
            z = a*p+b*q+c*r+d*s+e*t
            if z > 6:  # exp(6) > 400, suffices on its own
                return True
            total += exp(z)
        if abs(total-400) > 1e-6:
            return total > 400
    return sum(prod(x**n for x, n in zip(row, h)) for row in rows) > 400*denom**sum(h)


def mixture_limit(h, direct=False):
    # First non-rejected candidate, minus one grid step.
    a, b = -999, 1000
    while a != b:
        j = (a+b)//2
        if below(h, j, direct):
            a = j+1
        else:
            b = j
    return a-1


def one(case):
    i = CASES.index(case)
    seed = 620000+i
    rand = Random(seed).randrange
    central, lateral, discord, shock = PLAN["cases_per_mille"][case]
    truth = central, lateral
    counts = {(n, method): [0, 0, 0] for n in SESSIONS for method in ("01C", "scaled")}
    for _ in range(REPS):
        c, l = [0]*5, [0]*5
        done = 0
        for n in SESSIONS:
            for _ in range(n-done):
                h = shock if rand(2) else -shock
                for hist, g in ((c, central+h), (l, lateral+h)):
                    first = draw_pair(rand, g, discord, False)[0]
                    second = draw_pair(rand, g, discord, False)[0]
                    hist[first+second] += 1
            done = n
            original = tuple((mixture_limit(h), -mixture_limit(h[::-1])) for h in (c, l))
            scaled = bands((c, c, l, l), n)
            for method, box in (("01C", original), ("scaled", scaled)):
                tally = counts[n, method]
                error = wrong(box, truth)
                tally[0] += qualifies(box) and not error
                tally[1] += all(a <= g <= b for (a, b), g in zip(box, truth))
                tally[2] += error
    return case, seed, counts


def generate(workers=1):
    if workers == 1:
        results = list(map(one, CASES))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(one, CASES))
    with SOURCE.open(encoding="utf-8", newline="") as src:
        records = list(csv.DictReader(src))
    baseline = {(r["case"], int(r["sessions"]), r["rule"]): r for r in records}
    if len(records) != M or len(baseline) != M:
        raise ValueError("Unexpected original grid")
    rows = []
    for case, seed, counts in results:
        for (n, method), (fresh, covered, bad) in counts.items():
            previous = baseline[case, n, method]
            if int(previous["reps"]) != REPS or previous["k"] != "2":
                raise ValueError("Incompatible reference cell")
            old = int(previous["combined"])
            vals = (case, n, method, seed, REPS, old, fresh, f"{100*(fresh-old)/REPS:.4f}",
                    covered, bad)
            rows.append(dict(zip(FIELDS, vals)))
    return csv_text(FIELDS, rows)


def crossings(rows, key):
    threshold = .80 + sqrt(log(2*M/.05)/(2*REPS))
    return [[min((int(r["sessions"]) for r in rows if r["case"] == case and
                  r["rule"] == rule and int(r[key])/REPS >= threshold), default=None)
             for rule in ("01C", "scaled")] for case in CASES]


def summary(rows):
    largest = max(rows, key=lambda x: abs(int(x["fresh"])-int(x["published"])))
    return dict(published=crossings(rows, "published"), fresh=crossings(rows, "fresh"),
                max_change_pp=abs(float(largest["change_pp"])), case=largest["case"],
                rule=largest["rule"], sessions=int(largest["sessions"]),
                joint_diagnostic_pp=100*sqrt(log(2*M/.05)/REPS))
