"""Per-axis offline descriptors. No device, planner, model, clock or file IO."""
from itertools import groupby
import math
from statistics import median

JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
RATE = 30
N = 448
OFFSETS = (-2, -1, 0, 1, 2)


def diff(x):
    return [b - a for a, b in zip(x, x[1:])]


def sign(x):
    return (x > 0) - (x < 0)


def r6(x):
    """Keep enough significant figures for small nonzero stored changes."""
    if x is None:
        return None
    if not math.isfinite(x):
        raise ValueError("nonfinite_summary")
    return float(format(x, ".7g")) if x else 0.0


def p95(x):
    # Nearest rank. Include zero intervals.
    return sorted(x)[(95 * len(x) + 99) // 100 - 1]


def describe(x, fps):
    """One signal. All slopes are computed on the nominal frame grid."""
    d = diff(x)
    up = [i for i in d if i > 0]
    down = [-i for i in d if i < 0]
    moving = up + down
    v = [abs(i) * fps for i in d]
    a = [abs(i) * fps**2 for i in diff(d)]
    signs = [sign(i) for i in d if i]
    turns = sum(a1 != b1 for a1, b1 in zip(signs, signs[1:]))
    flat = max(sum(1 for _ in group) for _, group in groupby(x))
    return {
        "lo": r6(min(x)), "hi": r6(max(x)), "span": r6(max(x) - min(x)),
        "travel": r6(math.fsum(moving)), "net": r6(x[-1] - x[0]),
        "up": len(up), "flat": len(d) - len(moving), "down": len(down),
        "flat_run_frames": flat, "turns": turns,
        "min_step": r6(min(moving)) if moving else None,
        "up_med": r6(median(up)) if up else None,
        "down_med": r6(median(down)) if down else None,
        "v95": r6(p95(v)), "vmax": r6(max(v)),
        "amax": r6(max(a)), "a95": r6(p95(a)),
        "a_rms": r6(math.hypot(*a) / math.sqrt(len(a))),
        "peak_step_end": 1 + v.index(max(v)) if moving else None,
    }


def unit_range(x):
    lo, hi = min(x), max(x)
    if lo == hi:
        return None
    return [(v - lo) / (hi - lo) for v in x]


def correlation(x, y):
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("unequal_support")
    if min(x) == max(x) or min(y) == max(y):
        return None
    # Rescale before centering. This also handles very small values.
    def centered(z):
        u = unit_range(z)
        mean = math.fsum(u) / len(u)
        delta = [v - mean for v in u]
        norm = math.hypot(*delta)
        return [v / norm for v in delta]
    dot = math.fsum(a * b for a, b in zip(centered(x), centered(y)))
    return r6(max(-1., min(1., dot)))


def compare_shapes(state, action):
    """No common unit, applied reference or qualified physical time is assumed."""
    s, a = unit_range(state), unit_range(action)
    error = None
    if s is not None and a is not None:
        error = [abs(i - j) for i, j in zip(s, a)]
    ds, da = diff(state), diff(action)
    # Rows: action -, 0, +. Columns: state -, 0, +.
    counts = [[0] * 3 for _ in range(3)]
    for u, v in zip(da, ds):
        counts[sign(u) + 1][sign(v) + 1] += 1
    margin = max(map(abs, OFFSETS))
    stop = len(da) - margin
    anchor = da[margin:stop]
    scores = [correlation(anchor, ds[margin + k:stop + k]) for k in OFFSETS]
    return {
        "shape_mae": r6(math.fsum(error) / len(error)) if error is not None else None,
        "shape_p95": r6(p95(error)) if error is not None else None,
        "sign_table": counts,
        "delta_r": scores,
    }


def active_counts(matrix):
    bins = [0] * (len(JOINTS) + 1)
    for row, after in zip(matrix, matrix[1:]):
        bins[sum(a != b for a, b in zip(row, after))] += 1
    return bins


def checked_matrix(rows):
    if len(rows) != N:
        raise ValueError("frame_count")
    for row in rows:
        if len(row) != len(JOINTS):
            raise ValueError("channels")
        # A computational bound, never a physical limit. Exclude bools,
        # outsize magnitudes and integer precision loss in float conversion.
        for value in row:
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("nonfinite_input")
            if abs(value) > 1e100 or (value and abs(value) < 1e-100):
                raise ValueError("outside_numeric_scope")
            if type(value) is int and abs(value) > 2**53 - 1:
                raise ValueError("integer_precision")
    return [tuple(map(float, row)) for row in rows]


def characterize(states, actions):
    """One ordered 448 by 6 episode, after time, index and label checks."""
    s, a = checked_matrix(states), checked_matrix(actions)
    joints = {}
    for key, x, u in zip(JOINTS, zip(*s), zip(*a)):
        joints[key] = {"state": describe(x, RATE), "action": describe(u, RATE),
                       "pair": compare_shapes(x, u)}
    return {"frames": N, "increments": N - 1, "second_differences": N - 2,
            "nominal_fps": RATE, "offsets_frames": list(OFFSETS),
            "pairs_per_offset": N - 1 - 2 * max(map(abs, OFFSETS)),
            "changed_axes_histogram": {"state": active_counts(s), "action": active_counts(a)},
            "joints": joints}
