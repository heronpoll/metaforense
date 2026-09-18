"""test_original_unchanged (spec 20.2) -- obrigatorio a partir do MVP 1.

SHA-256 do original identico antes e depois, para o corpus inteiro.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from metaforense.domain.model.identity import OriginalPath
from metaforense.infra.intake.hashing import calcular_sha256
from metaforense.infra.intake.ingest import confirmar_inalteracao, ingerir
from metaforense.infra.intake.purge import purgar

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS = sorted((REPO_ROOT / "corpus" / "alterados").glob("*.pdf")) + sorted(
    (REPO_ROOT / "corpus" / "limpos").glob("*.pdf")
)


@pytest.mark.parametrize("caminho", CORPUS, ids=lambda p: p.name)
def test_original_unchanged(caminho: Path) -> None:
    sha_antes = calcular_sha256(caminho)
    resultado = ingerir(OriginalPath(str(caminho)))
    try:
        assert confirmar_inalteracao(OriginalPath(str(caminho)), sha_antes)
        sha_depois = calcular_sha256(caminho)
        assert sha_depois == sha_antes
    finally:
        purgar(resultado.working_dir)


def test_corpus_nao_esta_vazio() -> None:
    """Se isso falhar, os testes acima passaram vacuamente -- confere que rodaram de verdade."""
    assert len(CORPUS) > 0
