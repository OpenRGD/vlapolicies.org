"""Default mode is a standalone synthetic check. Upstream comparisons are opt-in."""
import argparse
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_experiment
from bindings import check, manifest, select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Local clean LeRobot tree for a pinned revision")
    parser.add_argument("--revision", choices=list(manifest()))
    parser.add_argument("--parquet", action="store_true", help="Exercise selected source bodies on synthetic values")
    args = parser.parse_args()
    if bool(args.source) != bool(args.revision) or (args.parquet and not args.source):
        parser.error("Pass --source and --revision together for the optional source or Parquet checks")
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_experiment)
    out = unittest.TextTestRunner().run(tests)
    if not out.wasSuccessful():
        raise SystemExit(1)
    if args.source:
        files = select(args.source, args.revision)
        print("Matched files:", len(files), "calls:", check(files))
        if args.parquet:
            from roundtrip import integration
            integration(args.source,args.revision)
    print("SYNTHETIC ONLY | tests=%d | historical import unverified | no physical latency" % out.testsRun)


if __name__ == "__main__":
    main()
