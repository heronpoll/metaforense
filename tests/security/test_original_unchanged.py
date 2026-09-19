"""test_original_unchanged (spec 20.2) -- obrigatorio a partir do MVP 1.

SHA-256 do original identico antes e depois, para todo o corpus.
"""

from __future__ import annotations

from pathlib import Path

from metaforense.domain.model.identity import OriginalPath
from metaforense.infra.intake.hashing import calcular_sha256
from metaforense.infra.intake.ingest import confirmar_inalteracao, ingerir
from metaforense.infra.intake.purge import purgar


def test_original_unchanged(corpus_sintetico: list[Path]) -> None:
    assert corpus_sintetico, "o corpus sintetico nao foi gerado"
    for caminho in corpus_sintetico:
        sha_antes = calcular_sha256(caminho)
        resultado = ingerir(OriginalPath(str(caminho)))
        try:
            assert confirmar_inalteracao(OriginalPath(str(caminho)), sha_antes), caminho.name
            assert calcular_sha256(caminho) == sha_antes, caminho.name
        finally:
            purgar(resultado.working_dir)
