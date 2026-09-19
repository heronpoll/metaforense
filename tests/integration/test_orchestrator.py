"""Teste de integracao do orquestrador: sinais Qt, pipeline completo, purga.

Usa pytest-qt (`qtbot`) para aguardar os sinais emitidos, exatamente como a
UI faria -- sem rodar em worker thread separada aqui (o teste roda sincrono
na thread principal), mas exercitando o mesmo contrato de sinais que a UI
vai consumir (spec 6.3.5).
"""

from __future__ import annotations

from pathlib import Path

from pytestqt.qtbot import QtBot

from metaforense.app.config import carregar_configuracao
from metaforense.app.orchestrator import Orchestrator, ResultadoAnalise

REPO_ROOT = Path(__file__).resolve().parents[2]


def _um_documento(corpus: list[Path]) -> Path:
    return next(c for c in corpus if c.name == "stru_revisao_pagina2_alterada.pdf")


def test_pipeline_completo_via_orquestrador(
    qtbot: QtBot, corpus_sintetico: list[Path]
) -> None:
    carregar_configuracao()
    orch = Orchestrator()

    with qtbot.waitSignal(orch.analysis_finished, timeout=30_000) as blocker:
        arquivo = _um_documento(corpus_sintetico)
        orch.analisar(str(arquivo))

    pacote: ResultadoAnalise = blocker.args[0]
    assert pacote.analysis.score.score is not None
    assert pacote.analysis.document.integrity_confirmed
    assert pacote.working_dir.exists()
    assert 1 in pacote.page_renders

    with qtbot.waitSignal(orch.purge_completed, timeout=10_000):
        orch.purgar_apos_relatorio()
    assert not pacote.working_dir.exists()


def test_arquivo_inexistente_emite_falha(qtbot: QtBot) -> None:
    orch = Orchestrator()
    with qtbot.waitSignal(orch.analysis_failed, timeout=5_000) as blocker:
        orch.analisar(str(REPO_ROOT / "corpus" / "nao_existe.pdf"))
    assert "Falha na ingestão" in blocker.args[0]
