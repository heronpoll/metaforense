"""Configuracao compartilhada de testes.

Acrescenta scripts/ ao sys.path para que os testes de scripts/corpus_lib
(ferramentas de geracao do corpus sintetico, fora do pacote metaforense
instalado) possam ser importados como `from corpus_lib import ...`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))


# Fixtures de corpus geradas em diretorio temporario (DEC-12): o corpus
# deixou de ser versionado.
from tests.fixtures_corpus import corpus_sintetico  # noqa: E402, F401
