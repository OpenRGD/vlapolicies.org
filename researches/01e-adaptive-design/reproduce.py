"""Run offline tests, compare the notebook and optionally repeat both studies."""
import argparse
import json
import re
import unittest

import experiment
import replication
from stopping import HERE, PLAN, looks
import test_adaptive as checks


def notebook_data():
    fields = ("mean_sessions", "mcse_sessions", "p90_sessions", "saved_percent",
              "combined", "wrong_anywhere", "early_yes", "early_open", "cap_yes",
              "cap_open", "miss_on_release")
    data = {}
    for row in checks.table("outcomes.csv"):
        key = row["case"]+"-"+row["cap"]
        vals = {k: (float(row[k]) if "." in row[k] else int(row[k])) for k in fields}
        vals["scope"] = row["scope"]
        data.setdefault(key, {})[row["rule"]] = vals
    return dict(cases=data, reps=PLAN["replicates_per_case_and_cap"],
                times={str(n): list(looks(n)) for n in PLAN["caps"]},
                audit=replication.summary(checks.table("replication.csv")))


def check(name, data):
    if (HERE/name).read_text(encoding="utf-8") != data:
        raise SystemExit("Different output in "+name)
    print(f"PASS {name} ({len(data.splitlines())-1} records)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="skip full Monte Carlo reruns")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be a positive integer")
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(checks))
    if not result.wasSuccessful():
        raise SystemExit(1)
    for n in PLAN["caps"]:
        hits, total = checks.crossings_at_zero(n)
        print(f"Exact fair-sign crossing probability at cap {n} = {hits/total:.6%}", flush=True)
    if not args.quick:
        check("replication.csv", replication.generate(args.workers))
        outcomes, stops = experiment.run(args.workers)
        check("outcomes.csv", outcomes)
        check("stops.csv", stops)
    html = (HERE/"report.it.html").read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    if not match or json.loads(match[1]) != notebook_data():
        raise SystemExit("Notebook data differ from study tables")
    print("PASS notebook data")
    print("01E offline checks complete" + (" (Monte Carlo reruns skipped)" if args.quick else ""))


if __name__ == "__main__":
    main()
