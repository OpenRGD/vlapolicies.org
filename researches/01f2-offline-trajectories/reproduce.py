"""Reproduce synthetic controls only. Never read a real cache."""
import argparse
import hashlib
from pathlib import Path
import sys
import unittest

import examples
from notebook import render
from pack import build
import test_trajectory


HERE = Path(__file__).resolve().parent
PORTABLE_SHA256 = "ca8af0dccafb6c06f1faeb8ac62e19e4613f7a8e5d0a97c35d9b53f163b1f096"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", action="store_true", help="Also test temporary files with PyArrow on Linux")
    args = parser.parse_args()
    require(hashlib.sha256(build().encode()).hexdigest() == PORTABLE_SHA256,
            "Review the changed portable source")
    csv = examples.csv_result()
    require(csv == (HERE / "synthetic.csv").read_text(encoding="utf-8"), "Reconcile CSV")
    page = render(*examples.demo())
    require(page == (HERE / "report.it.html").read_text(encoding="utf-8"), "Reconcile HTML")
    modules = [test_trajectory]
    if args.parquet:
        if not sys.platform.startswith("linux"):
            raise SystemExit("--parquet requires Linux")
        import test_reader
        modules.append(test_reader)
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("PASS 01F.1 reader pin + portable source + 12 CSV rows + Italian notebook")
    print("SYNTHETIC ONLY | tests=%d | physical trials=0 | policy choice withheld" % result.testsRun)


if __name__ == "__main__":
    main()
