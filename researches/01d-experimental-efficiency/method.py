"""Paired design comparison, using the original 01C decision code unchanged."""
import json
import math
import sys
from functools import lru_cache
from operator import mul
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
BASE = HERE.parent / PLAN["baseline_directory"]
sys.path.insert(0, str(BASE))
import bounds as old  # noqa: E402
import validation as prior  # noqa: E402
sys.path.pop(0)

BASELINE = "01C"
SCALED = "scaled"
GRID = old.GRID
LIMIT = math.log(old.THRESHOLD)


@lru_cache(maxsize=None)
def rate(n, k):
    """Floor sqrt(8.764 / (n * (.04 + .37/k))) to six places, as an integer."""
    return math.isqrt(8764*k*10**12 // (n*(40*k+370)))


def factor_parts(n, k, m):
    """Rational form of 1 + min(rate, .95/(1+m)) * (x-m), grid m in thousandths."""
    u, v = rate(n, k), 10**6
    cap_num, cap_den = 19*GRID, 20*(GRID+m)
    if u*cap_den > v*cap_num:
        u, v = cap_num, cap_den
    denom = v*GRID*k
    return denom, tuple(denom + u*(j*GRID - m*k) for j in range(-k, k+1))


@lru_cache(maxsize=16384)
def logs(n, k, m):
    d, factors = factor_parts(n, k, m)
    return tuple(math.log(a/d) for a in factors)


def integer_reject(counts, n, k, m):
    d, factors = factor_parts(n, k, m)
    return math.prod(z**f for z, f in zip(factors, counts) if f) > old.THRESHOLD * d**n


def lower(counts, n, k, exact=False):
    """Lower limit for the mean of independent scores in [-1,1]."""
    left, right = -GRID, GRID
    while right-left > 1:
        m = (right+left)//2
        if exact:
            reject = integer_reject(counts, n, k, m)
        else:
            diff = sum(map(mul, counts, logs(n, k, m))) - LIMIT
            reject = (diff > 0) if abs(diff) > 1e-8 else integer_reject(counts, n, k, m)
        if reject:
            left = m
        else:
            right = m
    return left


def interval(lo, hi, k, rule=SCALED, exact=False):
    if rule == BASELINE:
        if k != 2:
            raise ValueError("Original 01C uses two pairs per region")
        return old.interval(lo, hi, exact=exact)
    if rule != SCALED or type(k) is not int or k < 1:
        raise ValueError("Unexpected method or cluster size")
    n = sum(lo)
    if (not n or n != sum(hi) or len(lo) != 2*k+1 or len(hi) != len(lo)
            or any(type(j) is not int or j < 0 for j in lo+hi)):
        raise ValueError("Invalid session histogram")
    if lo != hi:
        balance = 0
        for a, b in zip(lo, hi):
            balance += a-b
            if balance < 0:
                raise ValueError("Reversed missing-outcome limits")
    return lower(lo, n, k, exact), -lower(hi[::-1], n, k, exact)


def flags(hist, truth, k, rule):
    """Same criterion as 01C. All four endpoints are in thousandths."""
    bands = (interval(hist[0], hist[1], k, rule), interval(hist[2], hist[3], k, rule))
    coverage = all(a <= g <= b for (a, b), g in zip(bands, truth))
    tight = all(b-a <= PLAN["max_full_width_pp"] * 10 for a, b in bands)
    verdict = old.decide(bands)
    target = old.decide(tuple((g, g) for g in truth))
    correct = 0 not in target and target == verdict
    wrong = old.wrong_anywhere(bands, truth)
    if wrong and coverage:
        raise ArithmeticError("Wrong direction inside the simultaneous bands")
    return (coverage, tight, correct, wrong, tight and correct and not wrong,
            verdict == (0, 0))


def mc_guard(cells, reps):
    """Simultaneous two-sided Hoeffding radius for a family of MC proportions."""
    return math.sqrt(math.log(2*cells/PLAN["mc_error_per_stage"])/(2*reps))
