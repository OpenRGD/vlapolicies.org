"""Reproduce the 01C offline study from this folder or the repository root."""
import argparse
import csv
import io
import json
import unittest

import enumeration
import paired
import test_protocol
import validation


def read(name):
    return (paired.HERE/name).read_text(encoding="utf-8")


def notebook_data():
    rows = list(csv.DictReader(io.StringIO(read("operating.csv"))))
    numeric = [{k: (v if k == "scenario" else int(v) if v else None)
                for k, v in r.items()} for r in rows]
    example = paired.analyze(csv.DictReader(io.StringIO(read("synthetic.csv"))))
    return dict(rows=numeric, assumptions=paired.SIM, joint=example["joint"],
                bands=example["bands"], duplicates=[float(v) for v in enumeration.tie_check()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 10))
    parser.add_argument("--quick", action="store_true", help="Skip Monte Carlo regeneration")
    args = parser.parse_args()
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_protocol)
    if not unittest.TextTestRunner().run(tests).wasSuccessful():
        raise SystemExit(1)
    data = notebook_data()
    payload = read("report.it.html").split('<script id="data" type="application/json">')[1]
    expected = json.loads(json.dumps(data))
    if json.loads(payload.split("</script>", 1)[0]) != expected:
        raise SystemExit("Notebook and study inputs disagree")
    print("SYNTHETIC ONLY. Exact coverage with copies:", round(data["duplicates"][0], 8))
    cell = next(r for r in data["rows"] if r["scenario"] == "switch" and r["sessions"] == 320)
    print("Switch at 320 sessions, combined check:", cell["correct_endpoints_and_precision"],
          "/", cell["replicates"])
    if args.quick:
        print("Quick checks complete. Monte Carlo regeneration skipped.")
        return
    if validation.generate(args.workers) != read("operating.csv"):
        raise SystemExit("Synthetic operating counts changed")
    print("All 90 simulation rows reproduced, including the negative control.")


if __name__ == "__main__":
    main()
