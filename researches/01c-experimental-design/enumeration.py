"""Small exact checks independent of the Monte Carlo sampler."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from math import comb

from bounds import GRID, MARGIN, RANGE, interval


def unanimously_better(n):
    return interval([0, 0, 0, 0, n], exact=True)[0]


def extreme(n=10):
    """Both regions share the same random sign, independently across sessions."""
    good = 0
    for positive in range(n+1):
        a, b = interval([n-positive, 0, 0, 0, positive], exact=True)
        if a <= 0 <= b:
            good += comb(n, positive)
    return Fraction(good, 2**n)


@lru_cache(maxsize=None)
def exact_band(hist, copies):
    return interval([copies*k for k in hist], exact=True)


def conditional_histograms(n, positive):
    """Exact regional mass given the number of positive shocks in the tie model.

    One pose has probabilities (3,10,7)/20 for differences -1,0,+1 under
    a positive shock. Two independent poses give (9,60,142,140,49)/400.
    Reverse the list under the opposite shock.
    """
    hist = {(0, 0, 0, 0, 0): 1}
    for i in range(n):
        weights = (9, 60, 142, 140, 49)
        if i >= positive:
            weights = weights[::-1]
        new = Counter()
        for state, p in hist.items():
            for j, q in enumerate(weights):
                dest = state[:j] + (state[j]+1,) + state[j+1:]
                new[dest] += p*q
        hist = new
    return hist


def tie_check(n=8, copies=5):
    """Joint coverage and probability of any unjustified choice over the range."""
    covered = wrong = 0
    for positive in range(n+1):
        mass = Counter()
        for hist, p in conditional_histograms(n, positive).items():
            mass[exact_band(hist, copies)] += p
        if sum(mass.values()) != 400**n:
            raise ArithmeticError("Incomplete enumeration")
        weight = comb(n, positive)
        # Given the shocks, the two regional histograms are independent.
        covered += weight * sum(p for (a, b), p in mass.items() if a <= 0 <= b)**2
        if all(a <= MARGIN and b >= -MARGIN for a, b in mass):
            continue  # every convex combination also abstains
        bad = 0
        for (a, b), p in mass.items():
            for (c, d), q in mass.items():
                for w in RANGE:
                    if ((100-w)*a + w*c > 100*MARGIN or
                            (100-w)*b + w*d < -100*MARGIN):
                        bad += p*q
                        break
        wrong += weight*bad
    den = 2**n * 400**(2*n)
    return Fraction(covered, den), Fraction(wrong, den)


if __name__ == "__main__":
    for n in (5, 8, 9):
        print(f"Unanimous +1 at {n} sessions gives lower bound {unanimously_better(n)/GRID:.3f}")
    print(f"Extreme joint coverage at 10 sessions = {extreme()}")
    for copies in (1, 5):
        cov, err = tie_check(copies=copies)
        print(f"8 sessions repeated {copies}x, exact joint coverage {float(cov):.6%}, "
              f"any false choice {float(err):.6%}")
