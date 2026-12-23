"""Assemble the reader on stdout using the preceding study's pinned file access."""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / "01f1-local-evidence" / "audit.py"
PIN = "bbb94a561eb60f563c697d17e9a55557153314b1595e8d1fa5e7101ed866d29c"

HEADER = '''"""VLA-POLICIES-01F.2 | Analisi offline del solo episodio SO-101.

Da Fedora, con il robot spento e i file locali fermi, in una shell Conda:
    (conda activate lerobot && python -I -B -S SO101-01F2.py)

JSON aggregato per la revisione privata. --html emette invece un quaderno
privato con tutte le serie e una nuova impronta da conservare localmente.
Nessuna connessione, scrittura, attuazione, calibrazione o esecuzione di policy.
Le letture di file regolari possono aggiornare atime. Usare solo una cache
fidata. Serve PyArrow già disponibile nell'ambiente. Nessun download.
Sorgente riproducibile in OpenRGD/vlapolicies.org, researches/01f2-offline-trajectories.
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

'''


def build():
    source = AUDIT.read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != PIN:
        raise ValueError("Reconcile 01F.1 reader revision")
    helpers = source[source.index("LIMIT = "):source.index("ROLES = ")] + "\n"
    helpers += source[source.index("class Skip("):source.index("def calibration(")]
    def module(name, start):
        code = (HERE / name).read_text(encoding="utf-8")
        return code[code.index(start):].strip() + "\n\n\n"
    result = (HEADER + helpers + module("trajectory.py", "from itertools import") +
              module("notebook.py", "TEMPLATE =") + module("reader.py", "ROOT = ") +
              'if __name__ == "__main__":\n    main()\n')
    compile(result, "SO101-01F2.py", "exec")
    return result


if __name__ == "__main__":
    sys.stdout.buffer.write(build().encode("utf-8"))
