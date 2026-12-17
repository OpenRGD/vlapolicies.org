"""Run 01F.1 checks in a repository checkout. Never read a real home by default."""
import argparse
import json
from pathlib import Path
import sys
import unittest

import archive
import audit
import test_recovery

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent/"01f-pilot-readiness"
sys.path.insert(0, str(PILOT))
import inventory  # noqa: E402
import pilot  # noqa: E402
sys.path.pop(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, help="local pinned OpenRGD/openrgd.org root")
    args = parser.parse_args()
    pilot.verified(PILOT, {
        "inventory.py": "0bc1ba4782d01362cc5565facace9011a5f002a2",
        "pilot.py": "8d54da3aef020a9fddce03ca2c8e56e43e9e2b46",
        "plan.json": "34620888b34775804a8dfcf9946bb842c3a1af9d",
        "readiness.csv": "29bca6b35d0020e4e945da8b59644f376c995dac"})
    pilot.require(audit.REFERENCE == {}, "Keep personal references outside the public tree")
    pilot.require(pilot.BASE["comparison"] == "SO101-X103", "Different target")
    pilot.require(len(pilot.review_rows()) == 18, "Reconcile the 01F baseline")
    pilot.require(inventory.local_digest(PILOT/"order.csv") == archive.sha(
        pilot.csv_text(pilot.order_table()).encode("utf-8")) or
        (PILOT/"order.csv").read_text(encoding="utf-8") == pilot.csv_text(pilot.order_table()),
        "Order changed")
    if args.upstream:
        pilot.verify_upstream(args.upstream)
        print("PASS pinned OpenRGD sources")
    print("PASS 01F baseline and empty public references")
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_recovery)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise SystemExit(1)
    print(json.dumps({"study": audit.SCHEMA, "scope": "TEST_FIXTURES_ONLY",
                      "hardware_access": False, "pilot_ready": False,
                      "policy_choice": "WITHHELD"}))


if __name__ == "__main__":
    main()
