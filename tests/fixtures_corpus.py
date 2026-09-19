"""Geração de corpus sintético em diretório temporário (DEC-12).

O corpus deixou de ser versionado: incomodava na distribuição e um dos
documentos era um extrato bancário pessoal do responsável. Os arquivos agora
nascem em `tmp_path` durante a execução dos testes, a partir do mesmo
gerador de `scripts/corpus_lib`, e morrem com ela.

Documentos reais de teste ficam fora do repositório, em `corpus_local/`,
coberta pelo `.gitignore`. Quando essa pasta existe, os testes que a usam
rodam; quando não existe, são pulados -- nunca falham por ausência dela.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from corpus_lib.scenarios import TODOS_OS_CENARIOS

REPO_ROOT = Path(__file__).resolve().parents[1]
CORPUS_LOCAL = REPO_ROOT / "corpus_local"


@pytest.fixture(scope="session")
def corpus_sintetico(tmp_path_factory: pytest.TempPathFactory) -> list[Path]:
    """Gera o corpus sintético uma vez por sessão e devolve os caminhos."""
    destino = tmp_path_factory.mktemp("corpus_sintetico")
    caminhos: list[Path] = []
    for construir in TODOS_OS_CENARIOS:
        cenario = construir(destino)
        caminhos.append(destino / cenario.arquivo)
    return caminhos


def documentos_locais() -> list[Path]:
    """PDFs reais colocados pelo analista em `corpus_local/`, se houver."""
    if not CORPUS_LOCAL.is_dir():
        return []
    return sorted(CORPUS_LOCAL.rglob("*.pdf"))
