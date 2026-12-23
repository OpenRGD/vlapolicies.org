"""One didactic table with six independent synthetic channel examples."""
from fractions import Fraction
import csv
from io import StringIO

from trajectory import N, JOINTS, characterize

EXAMPLES = ("hold4", "shift1", "round24", "reverse", "affine", "constant")
SEGMENT = 144


def reference(i):
    # Three alternating ramps. 432 intervals plus 15 final intervals at rest.
    if i >= 3 * SEGMENT:
        return 1.0
    leg, k = divmod(i, SEGMENT)
    u = Fraction(k, SEGMENT)
    x = 10*u**3 - 15*u**4 + 6*u**5
    return float(1 - x if leg == 1 else x)


def simulated_columns():
    q = [reference(i) for i in range(N)]
    action, state = [], []
    for i, x in enumerate(q):
        action.append([x, x, x, x, x, 0.5])
        state.append([q[i - i % 4], q[max(i - 1, 0)], round(24*x) / 24,
                      1 - x, 2*x + 10, 0.5])
    return state, action


def demo():
    state, action = simulated_columns()
    summary = {"study": "VLA-POLICIES-01F.2", "scope": "SYNTHETIC_ONLY",
               "hardware_access": False, "hardware_authorized": False, "new_trials": 0,
               "pilot_ready": False, "policy_choice": "WITHHELD",
               **characterize(state, action)}
    return summary, state, action


def csv_result():
    report, _, _ = demo()
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["origin", "example", "stream", "frames", "span", "travel",
                     "flat_steps", "turns", "vmax", "a_rms", "shape_mae", "r_at_zero"])
    for joint, example in zip(JOINTS, EXAMPLES):
        values = report["joints"][joint]
        for col in ("state", "action"):
            v = values[col]
            writer.writerow([report["scope"], example, col, report["frames"],
                             v["span"], v["travel"], v["flat"], v["turns"],
                             v["vmax"], v["a_rms"],
                             values["pair"]["shape_mae"] if col == "state" else None,
                             values["pair"]["delta_r"][2] if col == "state" else None])
    return out.getvalue()
