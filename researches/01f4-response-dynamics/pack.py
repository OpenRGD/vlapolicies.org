"""Generate the private operator script from the public 01F.1 and 01F.2 reader."""
from pathlib import Path
import sys
import hashlib

HERE=Path(__file__).resolve().parent
OLD=HERE.parent / "01f2-offline-trajectories"
FIRST=HERE.parent / "01f1-local-evidence"
HEADER='''"""SO-101 | VLA-POLICIES-01F.4 | Confronto offline di quattro risposte.

Su Fedora, robot spento, cache locale fidata e ferma, PyArrow gia disponibile.
    (conda activate lerobot && python -I -B -S SO101-01F4.py)

Stesso lettore limitato di 01F.2. Legge soltanto le tre sorgenti selezionate.
Nessuna connessione, modifica esplicita, calibrazione, policy o accesso hardware.
Le letture possono aggiornare atime. Stampa un solo JSON aggregato privato.
Il confronto fra indici non identifica la latenza del sistema fisico.
D = ritardo puro, G = risposta graduale, DG = ritardo extra con risposta
graduale, Q = risposta G osservata su griglia. Nessuna correzione alle righe.
Origine del metodo: OpenRGD/vlapolicies.org, researches/01f4-response-dynamics.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import sysconfig
import math

'''


def source(path, expected=None):
    raw=path.read_bytes()
    if expected and hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("review existing reader before assembly")
    return raw.decode("utf-8")


def build():
    core=source(FIRST/'audit.py', 'bbb94a561eb60f563c697d17e9a55557153314b1595e8d1fa5e7101ed866d29c')
    tr=source(OLD/'trajectory.py','e221e8478bb5d1c06ca927e6c8b74b342535118220f0d83c324b742349586fbc')
    rd=source(OLD/'reader.py','51dc6b6113a0ac9eae8c01dac25715ddfc535677799c459323479c4ac2021a5f')
    dyn=source(HERE/'response.py')
    txt='\n\n'.join([HEADER,core[core.index('LIMIT = '):core.index('ROLES = ')],
         core[core.index('class Skip('):core.index('def calibration(')],
         tr[tr.index('JOINTS ='):tr.index('OFFSETS =')],
         tr[tr.index('def r6('):tr.index('def p95(')],
         tr[tr.index('def unit_range('):tr.index('def compare_shapes(')],
         tr[tr.index('def checked_matrix('):tr.index('def characterize(')],
         rd[rd.index('ROOT = '):rd.index('def inspect_episode(')].replace(
             'VLA-POLICIES-01F.2','VLA-POLICIES-01F.4'),
         dyn[dyn.index('LAGS = '):],
         source(HERE/'operator_tail.py')])
    compile(txt, 'SO101-01F4.py', 'exec')
    return txt


if __name__ == "__main__":
    sys.stdout.buffer.write(build().encode("utf-8"))
