"""Public controls using the smooth input from 01F.3. All values are dimensionless."""
import csv
import hashlib
from io import StringIO
import math
from pathlib import Path
import sys

from response import FAMILIES, PITCH, compare_axis

PREVIOUS = Path(__file__).resolve().parent.parent / "01f3-acquisition-provenance"
if hashlib.sha256((PREVIOUS/"experiment.py").read_bytes()).hexdigest() != (
        "6d3fcb2760c153308d0746e8a46c39efab51755a9845ee2179acf1aacbaa0549"):
    raise ValueError("review 01F.3 synthetic inputs")
sys.path.insert(0,str(PREVIOUS))
try:
    from experiment import Channel, signal, f32
finally:
    sys.path.pop(0)


CASES = ("command_queue", "reading_queue", "gradual", "mixed", "rounded",
         "off_grid", "switch", "last_burst")


def make(case):
    """Independent generators. No calls to the fitted recurrence."""
    if case not in CASES:
        raise ValueError("unknown control")
    u = [80*f32(v) for v in signal("smooth")]
    if case == "last_burst":
        u = [0.0]*416 + [float(k) for k in range(32)]
    if case in ("command_queue","reading_queue","gradual","rounded","last_burst"):
        mode = {"command_queue":"queue_before_update","reading_queue":"queue_after_update",
                "last_burst":"queue_before_update"}.get(case,"gradual")
        channel = Channel(mode)
        s = []
        for v in u:
            measurement = channel.read()
            if case == "rounded":
                measurement = PITCH*round(measurement/PITCH)
            s.append(measurement)
            channel.send(v)
    elif case in ("mixed","off_grid"):
        # The mixed model uses a geometric convolution, evaluated directly.
        a = 0.5 if case=="mixed" else 0.37
        w = [a*(1-a)**j for j in range(len(u))]
        s = [math.fsum(u[i-2-j]*w[j] for j in range(i-1)) for i in range(len(u))]
        if case == "off_grid":
            s = [PITCH*round(v/PITCH) for v in s]
    else:
        # A change in mechanism. This example belongs to none of the four families.
        s = [u[max(0,i-(1 if i<304 else 6))] for i in range(len(u))]
    return [f32(x) for x in s], [f32(x) for x in u]


def results():
    return {case:compare_axis(*make(case)) for case in CASES}


def table(rows):
    stream = StringIO()
    write = csv.writer(stream,lineterminator="\n").writerow
    write(["source","input_case","positive_peak","model","lag","alpha","fit_ties",
           "error_full","position_mae_pct","forward_blocks","forward_moving_blocks",
           "forward_steps","error_forward","guarded_steps","error_guard12"])
    for case,report in rows.items():
        f,g = report["forward"],report["guard12"]
        for m in FAMILIES:
            q = report["full"][m]
            write(["SYNTHETIC_ONLY", case, " ".join(map(str,report["corr_peak_positive"])),
                   m,q["lag"],q["alpha"],q["ties"],q["rel"],q["pos_mae_pct"],
                   f["blocks"],f["moving_blocks"],f["tested_steps"],
                   f["rel"][m],g["blocks"]*16,g["rel"][m]])
    return stream.getvalue()


if __name__=="__main__":
    print(table(results()),end="")
