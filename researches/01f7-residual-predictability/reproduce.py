"""Run 01F.7 checks. Only constructed inputs are used."""
from pathlib import Path
import argparse
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_predict


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parquet',action='store_true',help='Linux with PyArrow, temporary files only')
    opt = parser.parse_args()
    modules = [test_predict]
    if opt.parquet:
        if not sys.platform.startswith("linux"):
            raise SystemExit("Synthetic reader checks require Linux")
        import test_portable
        modules.append(test_portable)
    tests = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
    result = unittest.TextTestRunner().run(tests)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("SYNTHETIC ONLY | tests=%d | cases=7 | table rows=21 | physical trials=0" % result.testsRun)
