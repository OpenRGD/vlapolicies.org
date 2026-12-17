"""Two stopping rules for 01D's four-pose schedule. Synthetic analysis only.

This second implementation specializes the product test to two pairs per
region and precomputes the coefficient once at the planned cap. It has no
dependency on 01C or 01D code. Public functions never receive a ground truth.
"""
from decimal import Decimal, localcontext
from functools import lru_cache
import json
from math import log, prod
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
THRESHOLD = PLAN["threshold"]
MARGIN = PLAN["margin_per_mille"]
WIDTH = PLAN["width_per_mille"]
WEIGHTS = PLAN["lateral_percent"]
LEVELS = (-1000, -500, 0, 500, 1000)
CUTOFF = log(THRESHOLD)


class Answer(NamedTuple):
    used: int
    reason: str
    bands: tuple
    signs: tuple


def looks(cap):
    if cap not in PLAN["caps"]:
        raise ValueError("This exercise uses only the planned caps")
    return tuple(cap*p//100 for p in PLAN["look_percent_floor"])


@lru_cache(maxsize=32)
def coefficient(cap):
    if type(cap) is not int or cap <= 0:
        raise ValueError("Invalid cap")
    with localcontext() as ctx:
        ctx.prec = 48
        return int((Decimal("8.764")/(cap*Decimal("0.225"))).sqrt()*10**6)


@lru_cache(maxsize=12000)
def factors(cap, mu):
    """Integer numerators and common denominator at one grid candidate."""
    if not -1000 < mu < 1000:
        raise ValueError("Interior candidates only")
    z = coefficient(cap)
    # lambda = min(z / 10^6, 950 / (1000 + mu))
    if z*(1000+mu) <= 950*10**6:
        a, b = z, 10**9
    else:
        a, b = 19, 20*(1000+mu)
    vals = tuple(b+a*(x-mu) for x in LEVELS)
    return vals, b, tuple(log(v/b) for v in vals)


def exceeds(counts, cap, mu, direct=False):
    vals, b, lines = factors(cap, mu)
    if not direct:
        x, y, z, u, v = lines
        gap = (counts[0]*x + counts[1]*y + counts[2]*z +
               counts[3]*u + counts[4]*v - CUTOFF)
        if abs(gap) > 1e-8:
            return gap > 0
    return prod(v**n for v, n in zip(vals, counts)) > THRESHOLD * b**sum(counts)


def limit(counts, cap, direct=False):
    # Binary lifting on the last rejected candidate. Counts sum to the
    # prefix size, or the full cap when bounding possible completions.
    m = -1000
    for step in (1024, 512, 256, 128, 64, 32, 16, 8, 4, 2, 1):
        cand = m+step
        if cand < 1000 and exceeds(counts, cap, cand, direct):
            m = cand
    return m


def validate(hist, cap):
    """Two low/high histogram pairs in order C low, C high, L low, L high."""
    if len(hist) != 4 or any(len(h) != 5 for h in hist):
        raise ValueError("Four five-bin histograms required")
    t = sum(hist[0])
    if not 0 < t <= cap:
        raise ValueError("No complete session or cap exceeded")
    for h in hist:
        if sum(h) != t or any(type(c) is not int or c < 0 for c in h):
            raise ValueError("Inconsistent counts")
    for lo, hi in (hist[:2], hist[2:]):
        if lo != hi and any(sum(lo[:j]) < sum(hi[:j]) for j in range(1, 5)):
            raise ValueError("Reversed missing-outcome bounds")
    return t


def bands(hist, cap, remaining=0, favorable=False, direct=False):
    """Project extreme completions for each bound separately.

    favorable=True returns inner limits that can cross. These are logic
    checks for impossibility and must never be published as intervals.
    """
    out = []
    for lo, hi in (hist[:2], hist[2:]):
        a, b = list(lo), list(reversed(hi))
        a[-1 if favorable else 0] += remaining
        b[-1 if favorable else 0] += remaining
        out.append((limit(a, cap, direct), -limit(b, cap, direct)))
    return tuple(out)


def blend(values, w):
    return (100-w)*values[0] + w*values[1]


def decision(box):
    lows, highs = zip(*box)
    return tuple(1 if blend(lows, w) > 100*MARGIN else
                 -1 if blend(highs, w) < -100*MARGIN else 0 for w in WEIGHTS)


def qualifies(box):
    return all(hi-lo <= WIDTH for lo, hi in box) and 0 not in decision(box)


def assess(hist, cap, rule, direct=False):
    """Return a terminal decision, or None to request the next complete look."""
    t = validate(hist, cap)
    if rule not in ("fixed", "completion", "stable") or t not in looks(cap):
        raise ValueError("Unknown rule or unscheduled look")
    if t == cap:
        box = bands(hist, cap, direct=direct)
        ok = qualifies(box)
        return Answer(t, "cap_yes" if ok else "cap_open", box, decision(box) if ok else ())
    if rule == "fixed":
        return None
    if rule == "stable":
        box = bands(hist, cap, direct=direct)
        return Answer(t, "early_yes", box, decision(box)) if qualifies(box) else None

    # For every possible continuation, its full-cap limits lie inside
    # the outer box and are no more favorable than the inner extremes.
    left = cap-t
    inner = bands(hist, cap, left, favorable=True, direct=direct)
    if not qualifies(inner):
        return Answer(t, "early_open", (), ())
    outer = bands(hist, cap, left, direct=direct)
    if qualifies(outer):
        return Answer(t, "early_yes", outer, decision(outer))
    return None
