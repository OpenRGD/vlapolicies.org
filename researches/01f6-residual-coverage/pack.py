"""Assemble the standalone program from pinned public code. Reads no laboratory files."""
import argparse
import hashlib
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "01f5-shared-dynamics"
DIGEST = "0fb5e96de6fa0c991b8ae2ca9f84396feac10e2e57cb548350a0fc8580e2d714"
HEADER = '''"""SO-101 | VLA-POLICIES-01F.6 | Residual Structure & Excitation Coverage

Fedora, robot spento, cache locale ferma e fidata, PyArrow gia disponibile.
    (conda activate lerobot && python -I -B -S SO101-01F6.py)

Lettore 01F.5. Tre file selezionati in sola lettura. Nessuna rete o porta
del robot, nessuna modifica dei dati. Le letture possono aggiornare atime.
Un solo JSON privato. Nessuna serie, percorso, calibrazione o impronta.
La coppia fissa e' retrospettiva. I e F sono ristimati sui prefissi di 01F.5.
Residuo = incremento previsto meno incremento di stato registrato.
I risultati descrivono indici. Nessuna misura di latenza o unita' fisiche.
Guida: OpenRGD/vlapolicies.org, researches/01f6-residual-coverage.
"""
'''


def build(anchor):
    delay, alpha = map(float, anchor)
    if not (2 <= delay <= 11 and delay.is_integer() and
            alpha in ({k/40 for k in range(1,40)} | {1/6,1/3,2/3})):
        raise ValueError("use an interior integer delay and a gain from 01F.5")
    prior = runpy.run_path(str(OLD / "pack.py"))["build"]()
    if hashlib.sha256(prior.encode()).hexdigest() != DIGEST:
        raise ValueError("check the previous portable assembly")
    def section(a, b):
        return prior[prior.index(a):prior.index(b)]
    reader = section("from collections import Counter", "def peak_set(")
    reader = reader.replace("VLA-POLICIES-01F.5", "VLA-POLICIES-01F.6")
    end = prior[prior.index("# Final component of the portable source."):]
    body = (HERE / "diagnostics.py").read_text(encoding="utf-8")
    assembled = "\n\n".join([HEADER, reader, section("class Axis:", "    def reference(self)"),
                              section("def schedule(axes):", "def coverage(axes"),
                              section("class InsufficientSupport", "def analyze("),
                              body[body.index("ACF_LAGS ="):],
                              "REFERENCE = " + repr((int(delay),alpha)),
                              end.replace("SO101-01F5", "SO101-01F6")])
    compile(assembled, "SO101-01F6.py", "exec")
    return assembled


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=float, nargs=2, required=True, metavar=("D","ALPHA"))
    sys.stdout.buffer.write(build(parser.parse_args().reference).encode("utf-8"))
