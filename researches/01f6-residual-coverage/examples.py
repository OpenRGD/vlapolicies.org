"""Small constructed examples. No operator data are read or needed."""
import csv
import io
import itertools
from pathlib import Path
import sys
import diagnostics as d

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '01f5-shared-dynamics'))
try:
    from controls import construct, noise
finally:
    sys.path.pop(0)


def traces():
    # Choose the level first, then invert its update. Dyadic values make zero error exact.
    z = [0.]*4 + list(noise(311))[:d.N-4]
    u = [0.] + [2*z[i]-z[i-1] for i in range(4,d.N)] + [0.]*3
    level = [x/16 for x in noise(909)]
    drift = [(-1)**k/32 for k,(a,b) in enumerate(d.PARTS) for _ in range(b-a)]
    mixed = list(itertools.accumulate(drift, initial=0.))
    for label, eps in (("matched", [0.]*d.N), ("level_noise", level),
                       ("block_drift", mixed), ("drift_plus_noise", [v+w for v,w in zip(mixed,level)])):
        yield label, u, [v+w for v,w in zip(z,eps)]


def orderings():
    steps = [1.]*224 + [-1.]*223
    # Sorting by deterministic keys preserves all magnitudes and signs.
    shuffled = [v for k,v in sorted(zip(noise(121),steps))]
    for label, du in (("one_turn",steps),("many_turns",shuffled)):
        yield label, list(itertools.accumulate(du, initial=0.))


def table():
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["case","rms_q","r1_all","r1_within","r1_local_center",
                     "positive","negative","turns","d_plus_eighth_rms_q",
                     "closest_gain","closest_rms_q","max_block_share","blocks90"])
    for label, u, s in traces():
        e, r = d.fixed_summary(u, d.increments(s), 3, .5)
        blocks = [e[a:b] for a,b in d.PARTS]
        writer.writerow([label, r["rms_q"], r["acf"][0], d.within(blocks),
                         d.within(blocks,True)] + [""]*8)
    for label, u in orderings():
        writer.writerow([label] + [""]*4 + d.coverage_row(d.increments(u))[:3]
                        + d.neighbor_probe(u,3,.5,1))
    return buf.getvalue()


if __name__ == "__main__":
    print(table(),end="")
