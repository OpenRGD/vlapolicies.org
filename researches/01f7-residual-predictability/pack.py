"""Portable assembly from the verified 01F.6 code. No operator data or fitted values."""
from pathlib import Path
import hashlib
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'01f6-residual-coverage'
SHA256 = '4412bb1934ed33515608e174ef72525ca138cbe1731cc097faee8b60f6f8e4c2'
HEADER = '''"""SO-101 | VLA-POLICIES-01F.7 | Residual Predictability & Dynamic Model Adequacy

Fedora, robot spento. Cache locale fidata e ferma, PyArrow gia disponibile.
    (conda activate lerobot && python -I -B -S SO101-01F7.py)

Lettore 01F.6. Sola lettura dei tre file selezionati, nessuna porta del
robot o connessione di rete. Il sistema puo aggiornare i tempi di accesso.
Nessuna riga, percorso, impronta o calibrazione nel JSON privato.
Confronto principale guard12. I, S2 e DA usano le azioni passate.
AR usa anche lo stato appena osservato. AR_no_updates e' un controllo.
full447 e' retrospettivo. Nessuna stima di latenza o unita fisiche.
Metodo pubblico in OpenRGD/vlapolicies.org, researches/01f7-residual-predictability.
"""
'''


def build():
    # Assembly check uses the public synthetic example, stripped before export.
    old = runpy.run_path(str(OLD/'pack.py'))['build']((3,.5))
    if hashlib.sha256(old.encode()).hexdigest()!=SHA256:
        raise ValueError('review the preceding assembly')
    reader = old[old.index('from collections import Counter'):old.index('ACF_LAGS =')]
    reader = reader.replace('VLA-POLICIES-01F.6','VLA-POLICIES-01F.7')
    stats = old[old.index('def rms_q('):old.index('def extent(')]
    code = (HERE/'predict.py').read_text(encoding='utf-8')
    tail = old[old.index('# Final component of the portable source.'):]
    tail = tail.replace('SO101-01F6','SO101-01F7').replace('analyze(states, actions, anchor=REFERENCE)',
                                                          'analyze(states, actions)')
    assembled = '\n\n'.join((HEADER,reader,stats,code[code.index('from itertools import product'):],tail))
    compile(assembled,'SO101-01F7.py','exec')
    return assembled


if __name__=='__main__':
    sys.stdout.buffer.write(build().encode('utf-8'))
