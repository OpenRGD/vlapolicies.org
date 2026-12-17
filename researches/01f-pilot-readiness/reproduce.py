"""Run offline conformance checks. Supply an optional pinned OpenRGD checkout."""
import argparse
from io import StringIO
import json
from pathlib import Path
import re
import unittest

import inventory
import pilot as p
import test_pilot as suite


def source_check(root):
    columns = p.verify_upstream(root)
    empty = inventory.inspect_csv(StringIO(",".join(columns)+"\n"))
    p.require(empty["rows"] == 0 and not empty["hardware_authorized"], "Empty template")
    full = suite.read_upstream_fixture(columns)
    p.require(full == inventory.inspect_rows(suite.projection()), "CSV mapping drift")
    p.require(full["flags"] == {"illustrative_identifier": 40}, "Unexpected fixture flags")
    try:
        inventory.inspect_csv(StringIO(",".join(reversed(columns))+"\n"))
    except ValueError:
        pass
    else:
        raise ValueError("Reordered template was accepted")
    print("PASS 5 upstream files, canonical header, empty and synthetic exports, reordered header rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, help="local OpenRGD/openrgd.org root at the pinned revision")
    args = parser.parse_args()
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(suite))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.upstream:
        source_check(args.upstream)
    else:
        print("Upstream checkout comparison skipped. Supply --upstream to repeat it.")
    data = p.report_data()
    for name, key in (("order", "order"), ("budget", "distribution"), ("rehearsal", "rehearsal")):
        content = (p.HERE/(name+".csv")).read_text(encoding="utf-8")
        p.require(content == p.csv_text(data[key]), "Drift in "+name+".csv")
        print(f"PASS {name}.csv ({len(data[key])} rows)")
    html = (p.HERE/"report.it.html").read_text(encoding="utf-8")
    mat = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    p.require(mat and json.loads(mat[1]) == data, "Notebook data mismatch")
    print("PASS notebook data and 18 open inputs")
    print("OFFLINE ONLY | no physical observations | no authorization | no policy choice")


if __name__ == "__main__":
    main()
