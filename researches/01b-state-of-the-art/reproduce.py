"""Reproduce the 01B calculations with Python 3.9+ using only local files."""

import csv
import json
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique_count(proportion, n):
    # The published proportions have two decimal places. No half-way cases at n=15.
    matches = [k for k in range(n + 1) if round(F(k, n), 2) == F(proportion)]
    check(len(matches) == 1, f"Non-unique or impossible rate {proportion} for n={n}")
    return matches[0]


def show(x):
    return f"{100 * float(x):.2f}"


def by_layout(layout, budgets):
    full, conditional = [], []
    act = smol = started = total = 0
    for row in layout:
        a, s, n, m = (int(row[k]) for k in ("act", "smolvla", "n_each", "smolvla_started"))
        check(n == 20 and 0 <= a <= n and 0 <= s <= m <= n and m > 0, "Invalid H02 row")
        act += a
        smol += s
        started += m
        total += n
        full.append(F(s - a, n))
        conditional.append(F(s, m) - F(a, n))

    # H02 Table 6 is a second view of those same attempts, never an additional sample.
    budget_counts = [[int(r[k]) for k in ("act", "smolvla", "n_each")] for r in budgets]
    check(all(n == 40 and 0 <= min(a, s) <= max(a, s) <= n for a, s, n in budget_counts), "H02 budget")
    check([sum(col) for col in zip(*budget_counts)] == [act, smol, total], "Tables 6 and 18 disagree")
    check((act, smol, started, total) == (102, 56, 106, 200), "Check Tables 6, 7, 9 and 18")
    print(f"H02  ACT {act}/{total} = {show(F(act,total))}%   SmolVLA {smol}/{total} = {show(F(smol,total))}%")
    print(f"     SmolVLA given start {smol}/{started} = {show(F(smol,started))}%")
    print("     Equal-layout conditional SmolVLA %:", show(sum(conditional)/len(layout) + F(act, total)))
    for label, gaps in (("all", full), ("given start", conditional)):
        print(f"     {label}  SmolVLA higher / tied / lower:",
              sum(x > 0 for x in gaps), gaps.count(0), sum(x < 0 for x in gaps))
    check(max(full) == 0 and full.count(0) == 1, "Check layout dominance")
    print("     SmolVLA minus ACT by budget (pp):", *(show(F(s-a, n)) for a, s, n in budget_counts))

    # Hypothetical binary pairings consistent only with the N01 margins.
    a, s, n = (int(layout[1][k]) for k in ("act", "smolvla", "n_each"))
    discordances = [a+s-2*both for both in range(max(0, a+s-n), min(a, s)+1)]
    print("     N01 possible discordances:", min(discordances), "to", max(discordances))


def by_task(tasks):
    groups = {"other": [0, 0, 0], "counting": [0, 0, 0]}
    for row in tasks:
        n = int(row["n_each"])
        group = row["group"]
        check(n == 15 and group == ("counting" if int(row["cell"]) >= 8 else "other"), "H04 design")
        for i, policy in enumerate(("act", "smolvla")):
            groups[group][i] += unique_count(row[policy], n)
        groups[group][2] += n
    check(groups == {"other": [23, 38, 105], "counting": [9, 6, 45]}, "Check H04 Table 4")
    print("H04  ACT, SmolVLA, attempts each:", groups)
    a, s, n = groups["other"]
    b, t, m = groups["counting"]
    d0 = F(s-a, n)
    print("     Equal-task gap (pp):", show(F((s+t)-(a+b), n+m)))
    for change in (-1, 0, 1):
        d1 = F(t+change-b, m)
        check(d0*d1 < 0, "No interior tie")
        tie = d0 / (d0 - d1)
        check((1-tie)*d0 + tie*d1 == 0, "Tie calculation")
        print(f"     Counting group, {change:+d} SmolVLA successes: {tie} = {show(tie)}%")


def main():
    rows, sources = read("observations.csv"), read("sources.csv")
    ids = {s["id"] for s in sources}
    check(len(sources) == len(ids) == 24 and all(r["source"] in ids for r in rows), "Source register")
    design = {
        "novelty": ("H01", "4", "reported_percent", ["familiar", "novel"]),
        "layout": ("H02", "18", "completed", [f"N{i:02}" for i in range(10)]),
        "budget": ("H02", "6", "completed", ["12", "25", "50", "100", "200"]),
        "task": ("H04", "4", "rounded_proportion", [str(i) for i in range(1, 11)]),
    }
    subsets = {}
    check(len(rows) == 27, "Check row count")
    for axis, (study, table, unit, cells) in design.items():
        subset = [r for r in rows if r["axis"] == axis]
        check([r["cell"] for r in subset] == cells, f"Unexpected cells or order for {axis}")
        check(all((r["source"], r["table"], r["unit"]) == (study, table, unit)
                  for r in subset), f"Invalid metadata for {axis}")
        subsets[axis] = subset

    # Check that the standalone report is using the very same observations and references.
    html = (HERE / "report.it.html").read_text(encoding="utf-8")
    bundle = html.split('<script id="data" type="application/json">', 1)[1].split('</script>', 1)[0]
    check(json.loads(bundle) == {"rows": rows, "sources": sources}, "HTML and CSV data differ")
    gaps = [int(r["smolvla"]) - int(r["act"]) for r in subsets["novelty"]]
    check(gaps == [20, 10], "Check H01 Table 4")
    print("H01  SmolVLA minus ACT (pp), familiar / novel:", *gaps, "→ no tie")
    by_layout(subsets["layout"], subsets["budget"])
    by_task(subsets["task"])


if __name__ == "__main__":
    main()
