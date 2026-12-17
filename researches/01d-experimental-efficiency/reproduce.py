"""Run offline tests, verify the report, and regenerate all synthetic counts."""
import argparse
import json
import unittest

import audit
from method import BASELINE, HERE, PLAN, SCALED
import study as s
import test_efficiency


def text(name):
    return (HERE/name).read_text(encoding="utf-8")


def notebook_data():
    checks = s.read("check.csv")
    choices = audit.candidates(s.read("screen.csv"), checks)
    follow = s.read("sensitivity.csv")
    budgets = s.thresholds(follow)
    shifts = []
    for case in PLAN["sensitivity"]["cases"]:
        g, _, q, _ = s.CASES[case]
        pair = [budgets[case, rule] for rule in (BASELINE, SCALED)]
        curve = [[int(r["sessions"]), int(r["combined"]), int(r["reps"])]
                 for r in follow if r["case"] == case and r["rule"] == SCALED]
        shifts.append(dict(gap=g/10, discordance=q/10, budgets=pair, curve=curve))
    days = [[int(r["covered"]), int(r["reps"]), int(r["wrong_anywhere"])]
            for r in s.read("stress.csv") if r["case"].startswith("same_day_")]
    return dict(choices=choices, shifts=shifts, days=days)


def verify(name, columns, rows):
    if s.encode(columns, rows) != text(name):
        raise SystemExit("Counts differ in "+name)
    print(f"{name} reproduced ({len(rows)} rows)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    parser.add_argument("--quick", action="store_true", help="Skip Monte Carlo regeneration")
    args = parser.parse_args()
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_efficiency)
    if not unittest.TextTestRunner().run(tests).wasSuccessful():
        raise SystemExit(1)
    data = notebook_data()
    payload = text("report.it.html").split('<script id="data" type="application/json">')[1]
    if data != json.loads(payload.split("</script>", 1)[0]):
        raise SystemExit("Notebook inputs differ from the study")
    print("SYNTHETIC ONLY. Follow-up budgets (01C, scaled):",
          [c["budgets"] for c in data["shifts"]], flush=True)
    if args.quick:
        print("Quick checks complete. Monte Carlo regeneration skipped.")
        return
    screen = s.screen(args.workers)
    verify("screen.csv", s.COLUMNS, screen)
    selected = s.choose(screen)
    checks, pairs = s.check(selected, args.workers)
    verify("check.csv", s.COLUMNS, checks)
    verify("paired.csv", s.PAIRED, pairs)
    verify("stress.csv", s.COLUMNS, s.stress(selected, args.workers))
    verify("sensitivity.csv", s.COLUMNS, s.sensitivity(args.workers))


if __name__ == "__main__":
    main()
