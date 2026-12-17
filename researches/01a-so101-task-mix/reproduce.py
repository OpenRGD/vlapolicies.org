"""Recalculate the comparisons in VLA-POLICIES-01A from the adjacent CSV."""

import csv
from fractions import Fraction as F
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load_data():
    data = {"A": {}, "B": {}, "C": {}}
    with Path(__file__).with_name("observations.csv").open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src):
            study, group = row["study"], row["group"]
            key = (row["condition"], row["policy"])
            value, trials = int(row["value"]), int(row["trials"])
            check(key not in data[study], f"Duplicate observation {study} {key}")
            check(trials == {"A": 20, "B": 30, "C": 40}[study], "Unexpected trial count")
            if study == "B":
                check(row["unit"] == "rounded_percent", "Expected a rounded percentage")
                matches = [k for k in range(trials + 1) if round(F(100 * k, trials)) == value]
                check(len(matches) == 1, f"Ambiguous or impossible percentage for {key}")
                value = matches[0]
            else:
                check(row["unit"] == "successes", "Expected success counts")
            check(0 <= value <= trials, "Invalid count")
            data[study][key] = (group, value, trials)
    check([len(data[s]) for s in "ABC"] == [8, 24, 10], "Unexpected row counts")
    return data


def rate(rows, condition, policy):
    _, successes, attempts = rows[condition, policy]
    return F(successes, attempts)


def pct(value):
    return f"{float(100 * value):.2f}%"


def study_a(rows):
    tasks = ["pen_transfer", "color_sorting", "multi_object_packing", "precision_pen_placement"]
    pi, wall = [[rate(rows, task, policy) for task in tasks] for policy in ("pi0.5", "Wall-X")]

    def score(rates, weight):
        return (1 - weight) * sum(rates[:3]) / 3 + weight * rates[3]

    other_gap = (sum(pi[:3]) - sum(wall[:3])) / 3

    def crossover(change):
        precision_gap = pi[3] + F(change, 20) - wall[3]
        check(other_gap * precision_gap < 0, "No interior crossover")
        return other_gap / (other_gap - precision_gap)

    ties = [crossover(change) for change in (-1, 0, 1)]
    check(ties == [F(7, 19), F(7, 16), F(7, 13)], "Check A sensitivity")
    print("A   Precision share | pi0.5 | Wall-X")
    for weight in [F(1, 4), ties[1], F(7, 10)]:
        print("   ", pct(weight), pct(score(pi, weight)), pct(score(wall, weight)))
    print("    Tie with -1, 0, +1 pi0.5 placement success:", *(pct(t) for t in ties))


def study_b(rows):
    for policy, expected in [("ACT", [66, 3]), ("SmolVLA", [36, 18])]:
        rates = []
        for group, n, target in zip(["single_arm", "bimanual"], [240, 120], expected):
            selected = [r for (_, p), r in rows.items() if p == policy and r[0] == group]
            k = sum(r[1] for r in selected)
            check((k, sum(r[2] for r in selected)) == (target, n), f"Check B {policy} {group}")
            rates.append(F(k, n))
            print("B  ", policy, group, f"{k}/{n}")
        print("   ", policy, "equal groups", pct(sum(rates) / 2))


def study_c(rows):
    gaps = [100 * (rate(rows, n, "ACT") - rate(rows, n, "pi0.5_expert_only"))
            for n in ("12", "25", "50", "100", "200")]
    check(gaps == [-37.5, -42.5, -22.5, 17.5, 15], "Check C contrasts")
    print("C   ACT minus pi0.5 (percentage points):", *(f"{float(g):+.1f}" for g in gaps))


if __name__ == "__main__":
    dataset = load_data()
    study_a(dataset["A"])
    study_b(dataset["B"])
    study_c(dataset["C"])
