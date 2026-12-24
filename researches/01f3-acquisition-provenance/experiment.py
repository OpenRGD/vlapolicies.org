"""Synthetic index experiments. No hardware, external runtime or recorded samples."""
import csv
from fractions import Fraction
import hashlib
from io import StringIO
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "01f2-offline-trajectories"
for name, expected in {
    "trajectory.py": "e221e8478bb5d1c06ca927e6c8b74b342535118220f0d83c324b742349586fbc",
    "examples.py": "62c3799758ed71880a86a20d2dd6a74920c0ead0824ba5dbb8eda5b8c43edd5c",
}.items():
    if hashlib.sha256((PRIOR / name).read_bytes()).hexdigest() != expected:
        raise ValueError("Check prior study source before use")
sys.path.insert(0, str(PRIOR))
try:
    from trajectory import N, RATE, correlation, diff
    from examples import reference
finally:
    sys.path.pop(0)

SCENARIOS = ("next_read", "queue_before_update", "queue_after_update", "gradual")
WAVES = ("smooth", "step")
MARGIN = 12
ANCHOR = tuple(range(MARGIN, N - 1 - MARGIN))
GRID = tuple(range(-MARGIN, MARGIN + 1))


def f32(z):
    return struct.unpack("<f", struct.pack("<f", z))[0]


def signal(kind):
    if kind == "smooth":
        return [reference(i) for i in range(N)]
    if kind == "step":
        return [float(i >= N // 2) for i in range(N)]
    raise ValueError("unknown input")


class Channel:
    """Scalar, normalized synthetic state. Read first, then submit a new value."""
    def __init__(self, mode):
        if mode not in SCENARIOS:
            raise ValueError("unknown mode")
        self.value = 0.0
        self.mode = mode
        self.pending = [0.0, 0.0]

    def read(self):
        if self.mode == "queue_after_update":
            self.pending.append(self.value)
            return self.pending.pop(0)
        return self.value

    def send(self, command):
        if self.mode == "queue_before_update":
            self.pending.append(command)
            command = self.pending.pop(0)
        if self.mode == "gradual":
            self.value += (command - self.value) / 3.0
        else:
            self.value = command


def simulate(kind, mode):
    channel = Channel(mode)
    states, actions = [], []
    for value in signal(kind):
        states.append(f32(channel.read()))
        channel.send(value)
        actions.append(f32(value))
    return states, actions


def curve(state, action):
    if len(state) != N or len(action) != N:
        raise ValueError("require the full synthetic episode")
    s, a = diff(state), diff(action)
    x = [a[i] for i in ANCHOR]
    return [correlation(x, [s[i + k] for i in ANCHOR]) for k in GRID]


def winners(scores):
    if len(scores) != len(GRID):
        raise ValueError("incomplete grid")
    valid = [v for v in scores if v is not None]
    if not valid:
        return []
    top = max(valid)
    return [k for k, v in zip(GRID, scores) if v == top]


def examples_csv():
    out = StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["scope", "input", "response", "pairs", "first_action_step_end",
                "first_state_step_end", "argmax_k"] + [f"r_{k:+d}" for k in GRID])
    for kind in WAVES:
        for mode in SCENARIOS:
            s, a = simulate(kind, mode)
            scores = curve(s, a)
            first = lambda v: next((i + 1 for i, d in enumerate(diff(v)) if d), None)
            w.writerow(["SYNTHETIC_ONLY", kind, mode, len(ANCHOR), first(a), first(s),
                        " ".join(map(str, winners(scores))), *scores])
    return out.getvalue()


def clock_example(extra_us):
    """Stop based on elapsed time. Only the frame counter supplies stored timestamps."""
    if type(extra_us) is not int or extra_us < 0:
        raise ValueError("nonnegative integral microseconds required")
    interval = Fraction(1, RATE) + Fraction(extra_us, 1000000)
    count = math.ceil(Fraction(15, 1) / interval)
    return [(i * interval, f32(i / RATE)) for i in range(count)]


if __name__ == "__main__":
    print(examples_csv(), end="")
