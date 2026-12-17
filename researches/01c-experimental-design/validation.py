"""Reproducible, synthetic fixed-budget study. Python standard library only."""
import csv
import io
import random
from bisect import bisect_right
from collections import Counter
from itertools import accumulate

from bounds import MARGIN, RANGE, at, decide, interval, wrong_anywhere

REPS = 5000
BUDGETS = (5, 10, 20, 40, 80, 120, 160, 240, 320, 480)
# ID, seed, center and lateral truths in thousandths. See protocol.md.
SCENARIOS = (
    ("tie",       31001,    0,    0),
    ("boundary",  31002,   50,   50),
    ("small",     31003,  100,  100),
    ("advantage", 31004,  250,  250),
    ("switch",    31005,  300, -300),
    ("drift",     31006, -250, -250),
    ("missing",   31007,  250,  250),
    ("extreme",   31008,    0,    0),
    ("copies",    31009,    0,    0),
)

COLUMNS = ("scenario", "seed", "sessions", "pairs", "attempts", "replicates",
           "simultaneous_coverage", "both_widths_le_20pp", "smolvla_throughout",
           "act_throughout", "smolvla_to_act", "act_to_smolvla", "no_supported_share",
           "partial_support", "wrong_anywhere", "coverage_after_deduplication",
           "correct_endpoints_and_precision")


def distribution(gap, masked):
    """Two poses. Pair scores are (minimum, maximum) on {-1, 0, 1}.

    Discordance probability 1/2. If masked, 40% of SmolVLA-only successes
    lose their SmolVLA outcome. The ACT failure remains known.
    """
    if abs(gap) > 500:
        raise ValueError("Conditional gap incompatible with discordance")
    plus = 500 + gap
    hide = 2*plus//5 if masked else 0
    law = {(-1, -1): 500-gap, (0, 0): 1000, (1, 1): plus-hide, (0, 1): hide}
    scores = Counter()
    for (a, b), p in law.items():
        for (c, d), q in law.items():
            if p*q:
                scores[a+c+2, b+d+2] += p*q
    return scores


def joint(name, truth, shocks):
    """Integer masses on the four histogram indices for a single session."""
    result = Counter()
    for shock in shocks:
        center, side = (distribution(t+shock, name == "missing") for t in truth)
        for a, p in center.items():
            for b, q in side.items():
                result[a+b] += p*q
    if sum(result.values()) != len(shocks) * (2000**4):
        raise ValueError("Incomplete probability law")
    return result


def laws(name, truth):
    if name == "extreme":
        return [{(0, 0, 0, 0): 1, (4, 4, 4, 4): 1}]
    if name == "drift":
        return [joint(name, truth, (s,)) for s in (-200, 200, 0)]
    return [joint(name, truth, (-200, 200))]


def sampler(law):
    cells = tuple(law)
    cuts = tuple(accumulate(law.values()))
    total = cuts[-1]
    def draw(random_float):
        return cells[bisect_right(cuts, random_float * total)]
    return draw


def summarize(hist, truth, copies, target):
    bands = (interval(hist[0], hist[1]), interval(hist[2], hist[3]))
    coverage = all(a <= g <= b for (a, b), g in zip(bands, truth))
    precise = all(b-a <= 200 for a, b in bands)
    a, b = decide(bands)
    wrong = wrong_anywhere(bands, truth)
    if wrong and coverage:
        raise ArithmeticError("False certificate inside simultaneous coverage")
    corrected = False
    if copies:
        corrected = all(lo <= 0 <= hi for lo, hi in
                        (interval([k//5 for k in hist[j]]) for j in (0, 2)))
    return (coverage, precise, a == b == 1, a == b == -1, a == 1 and b == -1,
            a == -1 and b == 1, a == b == 0, (a == 0) != (b == 0), wrong, corrected,
            precise and (a, b) == target and not wrong)


def simulate(spec, reps=REPS):
    name, seed, gc, gl = spec
    truth = gc, gl
    target = tuple(1 if at(truth, w) > MARGIN else -1 if at(truth, w) < -MARGIN else 0
                   for w in RANGE)
    rng = random.Random(seed).random
    draw = [sampler(law) for law in laws(name, truth)]
    copies = (name == "copies")
    mult = 5 if copies else 1
    counts = [[0] * (len(COLUMNS)-6) for _ in BUDGETS]
    # Replicates are independent. Budgets reuse prefixes within each replicate.
    # Drift counts are added in pairs, then sorted conceptually into early/late.
    for _ in range(reps):
        hist = [[0]*5 for _ in range(4)]
        done = 0
        for n, tallies in zip(BUDGETS, counts):
            even = n - n % 2 if name == "drift" else n
            for i in range(done, even, mult):
                a, b, c, d = draw[i % 2 if name == "drift" else 0](rng())
                hist[0][a] += mult
                hist[1][b] += mult
                hist[2][c] += mult
                hist[3][d] += mult
            done = even
            snapshot = hist
            if even != n:
                snapshot = [h[:] for h in hist]
                for h, idx in zip(snapshot, draw[2](rng())):
                    h[idx] += 1
            for j, event in enumerate(summarize(snapshot, truth, copies, target)):
                tallies[j] += int(event)
    output = []
    for n, results in zip(BUDGETS, counts):
        if not copies:
            results[-2] = ""
        if 0 in target:
            results[-1] = ""
        if sum(results[2:8]) != reps:
            raise ArithmeticError("Decision categories do not partition the replicates")
        output.append([name, seed, n, 4*n, 8*n, reps] + results)
    return output


def generate(workers=1):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    if workers == 1:
        for spec in SCENARIOS:
            writer.writerows(simulate(spec))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for rows in pool.map(simulate, SCENARIOS):
                writer.writerows(rows)
    return out.getvalue()
