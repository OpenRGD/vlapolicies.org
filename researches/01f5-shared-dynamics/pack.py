"""Assemble the operator file from audited sources. No operator data are read."""
import argparse
import hashlib
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "01f4-response-dynamics"
DIGEST = "2420b54a5bb8db99efbdc91c27087c79423b6f49f9e9825f2691de61ef53e76a"
HEADER = '''"""SO-101 | VLA-POLICIES-01F.5 | Shared Dynamics & Model Identifiability

Fedora, robot spento, cache locale ferma e fidata, PyArrow gia disponibile.
    (conda activate lerobot && python -I -B -S SO101-01F5.py)

Lettore 01F.4 invariato. Tre file selezionati in sola lettura, nessun accesso
al robot o alla rete. Le letture possono aggiornare atime. Un solo JSON
aggregato ad uso privato. Non stampa le serie, i percorsi o le impronte.
Nessuno spostamento dei campioni o stima di latenza fisica.
I/F = indici interi/frazionari. Q = sola uscita arrotondata.
Gli errori relativi minori sono migliori. Una eventuale coppia di riferimento
e' solo retrospettiva ed esclusa dalle classifiche. I profili entro il 2%
sono descrittivi. Guida: OpenRGD/vlapolicies.org, researches/01f5-shared-dynamics.
"""
'''


def build(anchor=None):
    original = runpy.run_path(str(OLD / "pack.py"))["build"]()
    if hashlib.sha256(original.encode()).hexdigest() != DIGEST:
        raise ValueError("review the changed 01F.4 assembly")
    if anchor is not None:
        d, a = map(float, anchor)
        if not (1 <= d <= 12 and (8*d).is_integer() and
                a in ({j/40 for j in range(1, 40)} | {1/3, 1/6, 2/3})):
            raise ValueError("reference must be on the grid")
        anchor = (d, a)
    scoring = (HERE / "scoring.py").read_text(encoding="utf-8")
    reader = original[original.index("from collections import Counter"):original.index("def parameters(")]
    reader = reader.replace("VLA-POLICIES-01F.4", "VLA-POLICIES-01F.5")
    reader = reader.replace('FAMILIES = ("D", "G", "DG", "Q")\n', '')
    folds = original[original.index("def held_blocks("):original.index("def evaluate(")]
    end = original[original.index("# Final component of the portable source."):]
    end = end.replace("SO101-01F4", "SO101-01F5").replace(
        "values=compare_episode(states,actions)",
        'values=analyze(states, actions, anchor=REFERENCE)')
    end = end.replace("except Skip as exc:", "except (Skip, InsufficientSupport) as exc:")
    script = "\n\n".join([HEADER, reader, folds, scoring[scoring.index("from array import array"):],
                          "REFERENCE = " + repr(anchor), end])
    compile(script, "SO101-01F5.py", "exec")
    return script


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=float, nargs=2, metavar=("D", "ALPHA"),
                        help="include one unranked retrospective comparison in the local build")
    sys.stdout.buffer.write(build(parser.parse_args().reference).encode("utf-8"))
