"""Fixed-sample bounds for two regional means. No hardware or data collection.

Each histogram contains the counts of independent session scores at
-1, -1/2, 0, 1/2 and 1. Returned limits are in thousandths of a probability.
"""
from functools import lru_cache
from math import exp, log, prod

GRID = 1000
SCORES = (-1000, -500, 0, 500, 1000)
FRACTIONS = (2, 5, 10, 15, 19)  # all divided by 20, fixed before simulation
THRESHOLD = 80  # four one-sided tests at 0.05/4
TOTAL = THRESHOLD * len(FRACTIONS)
LIMIT = log(TOTAL)
MARGIN = 50  # offline illustration only
RANGE = (20, 80)  # percent lateral, offline illustration only


def exact_reject(counts, m):
    """Integer comparison, including the case of exact equality."""
    den = 20 * (GRID + m)
    total = sum(prod((den + c * (x - m)) ** n for x, n in zip(SCORES, counts))
                for c in FRACTIONS)
    return total > TOTAL * den ** sum(counts)


@lru_cache(maxsize=2 * GRID)
def log_table(m):
    den = 20 * (GRID + m)
    return tuple(tuple(log((den + c * (x - m)) / den) for x in SCORES)
                 for c in FRACTIONS)


def reject(counts, m):
    """Accelerate repeated inversions. Resolve borderline decisions exactly."""
    a, b, d, e, f = counts
    total = 0.0
    for v, w, x, y, z in log_table(m):
        value = a*v + b*w + d*x + e*y + f*z
        if value > LIMIT + 1e-8:
            return True
        total += exp(value)
    if abs(total - TOTAL) < 1e-8 * TOTAL:
        return exact_reject(counts, m)
    return total > TOTAL


def lower(counts, test=reject):
    """Outward endpoint. All the test functions decrease in the candidate m."""
    if len(counts) != 5 or any(type(n) is not int or n < 0 for n in counts) or not sum(counts):
        raise ValueError("Expected five counts of session scores with positive total")
    left, right = -GRID, GRID
    while right - left > 1:
        m = (left + right) // 2
        if test(counts, m):
            left = m
        else:
            right = m
    return left


def interval(low, high=None, exact=False):
    """Unknown outcomes supply the two least favorable score histograms."""
    if high is None:
        high = low
    if sum(low) != sum(high) or any(sum(low[:i]) < sum(high[:i]) for i in range(1, 5)):
        raise ValueError("Incompatible lower and upper histograms")
    test = exact_reject if exact else reject
    return lower(low, test), -lower(high[::-1], test)


def at(regions, w):
    """Convex mixture at a given lateral percentage. No rounding for decisions."""
    if not 0 <= w <= 100:
        raise ValueError("Lateral share must be between 0 and 100 percent")
    c, l = regions
    return ((100-w)*c + w*l) / 100


def decide(bands, weights=RANGE, delta=MARGIN):
    """Endpoint labels (+1 SmolVLA, -1 ACT, 0 unresolved) for one workload range."""
    if len(weights) != 2 or weights[0] > weights[1] or not 0 <= delta <= GRID:
        raise ValueError("Invalid range or margin")
    lows, highs = zip(*bands)
    return tuple(1 if at(lows, w) > delta else -1 if at(highs, w) < -delta else 0
                 for w in weights)


def wrong_anywhere(bands, truth, weights=RANGE, delta=MARGIN):
    """Test for an unsupported certificate anywhere, including inside the range.

    Truth and all band endpoints use integer thousandths. Intersect the range
    with each half-space where a certificate would be wrong. The extrema are
    at the two end points or where the true line hits +/-delta.
    """
    for sign in (1, -1):
        a, b = (sign*x for x in truth)
        c, d = (low if sign == 1 else -high for low, high in bands)
        for w in weights:
            if at((a, b), w) <= delta < at((c, d), w):
                return True
        if a != b:
            num, den = (delta-a)*100, b-a
            if den < 0:
                num, den = -num, -den
            if weights[0]*den < num < weights[1]*den:
                if (100*den-num)*c + num*d > 100*den*delta:
                    return True
    return False
