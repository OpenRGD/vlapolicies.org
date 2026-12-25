"""Deterministic constructed inputs and an independent output-interpolation generator."""
import csv
import io
import struct
from scoring import N, PITCH, MODELS, analyze

CASES = ("shared_integer", "shared_fraction", "individual_fraction",
         "rounded_integer", "rounded_fraction", "off_grid", "shared_noisy",
         "one_tick_A", "one_tick_B")


def f32(z):
    return struct.unpack("<f", struct.pack("<f", z))[0]


def noise(seed):
    for _ in range(N):
        seed = (1664525 * seed + 1013904223) % (1 << 32)
        yield ((seed >> 16) - 32768) / 32768


def generate(u, delay, alpha, rounded=False, phase=0.0):
    """Filter at zero delay, then mix adjacent shifted outputs. All initial values are zero."""
    y = [0.0]
    for v in u[1:]:
        y.append((1-alpha) * y[-1] + alpha * (v-u[0]))
    m = int(delay)
    w = delay - m
    r = [(1-w)*y[max(0, t-m)] + w*y[max(0, t-m-1)] for t in range(N)]
    if rounded:
        return [round(x/PITCH+phase)*PITCH for x in r]
    return r


def construct(case):
    if case not in CASES:
        raise ValueError(case)
    outputs, inputs = [], []
    for j in range(4):
        d, a, phase = 2.375, 0.5, 0.0
        rounded = case.startswith("rounded")
        x = list(noise(19 + 27*j))
        u = [f32((j+2)*v) for v in x]
        if case in ("shared_integer", "rounded_integer"):
            d = 3.0
        if case == "individual_fraction":
            d = (1.25, 2.875, 3.625, 4.125)[j]
            a = (0.25, 0.5, 0.75, 0.625)[j]
        if case in ("off_grid", "shared_noisy"):
            u = [f32(sum(x[max(0, i-19):i+1]) * 0.25) for i in range(N)]
        if case == "off_grid":
            d, a, rounded, phase = 2.36, 0.37, True, 0.25
        if case.startswith("one_tick"):
            # Distinct internal dynamics can cross every rounding threshold on the same row.
            d, a = (2.25, 0.5) if case.endswith("A") else (3.0, 0.75)
            u = [f32(PITCH * ((i // (12 + j)) % 2)) for i in range(N)]
            rounded = True
        y = generate(u, d, a, rounded, phase)
        if case == "shared_noisy":
            y = [v + 0.09*n for v, n in zip(y, noise(311 + 7*j))]
        inputs.append(u)
        outputs.append(list(map(f32, y)))
    def six(values):
        return [list(row) + [0.0, 0.0] for row in zip(*values)]
    return six(outputs), six(inputs)


def table(reports):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["case", "model", "fit_macro", "paired_macro", "gap12_macro",
                     "all4_paired_macro", "shared_d", "shared_alpha", "shared_near_n",
                     "two_or_more_blocks", "all4_blocks"])
    for case in CASES:
        out = reports[case]
        blocks = out["paired_support"]["by_pool_size_2_3_4"]
        for i, model in enumerate(MODELS):
            f, how = model.split("_")
            fit = out["fit447"][f]
            pooled = how == "shared"
            writer.writerow([case, model, fit["shared"][2] if pooled else fit["individual_macro"],
                             out["forward"]["macro"][i], out["guard12"]["macro"][i],
                             out["forward"]["all4_macro"][i],
                             *(fit["shared"][:2] if pooled else ("", "")),
                             fit["near"][0][0] if f.startswith("F") and pooled else "",
                             sum(blocks), blocks[-1]])
    return buf.getvalue()


def reports():
    return {case: analyze(*construct(case)) for case in CASES}
