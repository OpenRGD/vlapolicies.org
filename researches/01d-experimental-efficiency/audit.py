"""Exact controls and the session overhead calculation. No simulated pilot inputs."""
from fractions import Fraction
from math import comb

from method import BASELINE, GRID, PLAN, SCALED, interval, mc_guard, old
from study import DESIGNS, choose, read


def balanced(n, rule):
    if n < 2 or n % 2:
        raise ValueError("An even number of scores is required")
    hist = [n//2, 0, 0, 0, n//2]
    # The long-run illustration uses log evaluation, never a million-digit power.
    return interval(hist, hist, 2, rule, exact=n <= 1000)


def binomial_check(n, rule):
    """Regions share a fair sign in every independent session. True means equal 0."""
    mass = 0
    for positive in range(n+1):
        h = [n-positive, 0, 0, 0, positive]
        a, b = interval(h, h, 2, rule, exact=True)
        if a <= 0 <= b:
            mass += comb(n, positive)
    return Fraction(mass, 2**n)


def candidates(screen_rows, check_rows):
    """Join the five frozen screen selections to the untouched simulation streams."""
    picks = choose(screen_rows)
    radius = mc_guard(2*len(picks), PLAN["check_reps"])
    result = []
    for (rule, k), n in picks.items():
        matches = [r for r in check_rows if r["rule"] == rule and int(r["k"]) == k
                   and int(r["sessions"]) == n and r["case"] == "switch"]
        if len(matches) != 1 or int(matches[0]["reps"]) != PLAN["check_reps"]:
            raise ValueError("An independent check is missing or duplicated")
        r = matches[0]
        passed = int(r["combined"])/int(r["reps"]) - radius >= PLAN["goal"]
        result.append(dict(rule=rule, k=k, sessions=n, attempts=4*k*n, passed=passed,
                           hits=int(r["combined"]), reps=int(r["reps"])))
    return result


def cheapest(options, overhead, subset="all_poses"):
    """Return all cost minimizers under an explicit eligibility rule."""
    if overhead < 0 or subset not in ("all_poses", "allow_random", "same_schedule"):
        raise ValueError("Invalid cost or eligibility")
    valid = [r for r in options if r["passed"] and
             (subset == "allow_random" or r["k"] == 2 or (subset == "all_poses" and r["k"] > 2))]
    if not valid:
        return []
    def cost(r):
        return r["attempts"] + overhead*r["sessions"]
    best = min(map(cost, valid))
    return [(r["rule"], r["k"]) for r in valid if cost(r) == best]


def breakpoints(options, subset="all_poses"):
    result = {}
    for a in options:
        for b in options:
            if b["sessions"] >= a["sessions"]:
                continue
            h = Fraction(b["attempts"]-a["attempts"], a["sessions"]-b["sessions"])
            if h >= 0:
                ties = cheapest(options, h, subset)
                if len(ties) > 1:
                    result[h] = ties
    return result


if __name__ == "__main__":
    choices = candidates(read("screen.csv"), read("check.csv"))
    for d in choices:
        print(d)
    print("All four poses, overhead breakpoints", breakpoints(choices))
    print("Randomized subset allowed", breakpoints(choices, "allow_random"))
    for n in (100, 1000, 10000, 1000000):
        print("Balanced extremes, in thousandths", n, balanced(n, BASELINE), balanced(n, SCALED))
    for n in (10, 40, 100, 250):
        print("Exact joint coverage at fair signs", n,
              *(float(binomial_check(n, r)) for r in (BASELINE, SCALED)))
