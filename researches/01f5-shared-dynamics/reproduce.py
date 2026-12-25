"""Run predeclared synthetic cases. No access to an operator cache."""
import argparse
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_scoring


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet",action="store_true",help="Linux with PyArrow, temporary data only")
    opt = parser.parse_args()
    modules = [test_scoring]
    if opt.parquet:
        if not sys.platform.startswith("linux"):
            raise SystemExit("Synthetic reader checks require Linux")
        import test_portable
        modules.append(test_portable)
    tests = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
    result = unittest.TextTestRunner().run(tests)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("SYNTHETIC ONLY | tests=%d | cases=9 | table rows=72 | historical rankings=0 | physical trials=0"
          % result.testsRun)


if __name__=="__main__":
    main()
