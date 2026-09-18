"""test_no_residue (spec 20.2) -- zero arquivos temporarios apos conclusao ou cancelamento.

Nota: cobre purge.py isoladamente. Extensao para cobrir cancelamento e
encerramento forcado (kill -9) fica para quando o orquestrador com
cancelamento (app/orchestrator.py) estiver pronto.
"""

from __future__ import annotations

from pathlib import Path

from metaforense.domain.model.identity import OriginalPath
from metaforense.infra.intake.ingest import ingerir
from metaforense.infra.intake.paths import area_temporaria_base
from metaforense.infra.intake.purge import purgar, varrer_orfaos

REPO_ROOT = Path(__file__).resolve().parents[2]
ARQUIVO_TESTE = REPO_ROOT / "corpus" / "alterados" / "stru_revisao_pagina2_alterada.pdf"


def test_purge_remove_o_diretorio_de_trabalho() -> None:
    resultado = ingerir(OriginalPath(str(ARQUIVO_TESTE)))
    assert resultado.working_dir.exists()
    purgar(resultado.working_dir)
    assert not resultado.working_dir.exists()


def test_purge_e_idempotente() -> None:
    resultado = ingerir(OriginalPath(str(ARQUIVO_TESTE)))
    purgar(resultado.working_dir)
    purgar(resultado.working_dir)  # nao pode levantar excecao


def test_varredura_de_orfaos_remove_diretorios_remanescentes() -> None:
    resultado = ingerir(OriginalPath(str(ARQUIVO_TESTE)))
    # simula encerramento abrupto: nao purga, so confere que a varredura limpa depois
    assert resultado.working_dir.exists()
    removidos = varrer_orfaos()
    assert removidos >= 1
    assert not resultado.working_dir.exists()
    assert list(area_temporaria_base().iterdir()) == []
