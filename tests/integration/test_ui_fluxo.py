"""Teste de interface: fluxo T1 -> T2 -> T3 com um documento real (spec 20.1, nivel Interface).

Roda com a plataforma offscreen do Qt (sem abrir janela). Exercita o caminho
que o analista percorre: selecionar arquivo, processar em worker thread e
chegar ao painel de resultado.
"""

from __future__ import annotations

from pathlib import Path

from pytestqt.qtbot import QtBot

from metaforense.ui.main_window import JanelaPrincipal
from metaforense.ui.screens.t1_inicio import TelaInicio
from metaforense.ui.screens.t3_painel import TelaPainel

REPO_ROOT = Path(__file__).resolve().parents[2]
ARQUIVO = REPO_ROOT / "corpus" / "alterados" / "stru_revisao_pagina2_alterada.pdf"


def test_fluxo_da_selecao_ate_o_painel(qtbot: QtBot) -> None:
    janela = JanelaPrincipal()
    qtbot.addWidget(janela)

    pilha = janela.centralWidget()
    assert isinstance(pilha.currentWidget(), TelaInicio)

    # simula a selecao do arquivo (T1); a analise roda em worker thread
    janela._tela_inicio.arquivo_selecionado.emit(str(ARQUIVO))

    # T3 so aparece quando o pipeline inteiro termina
    qtbot.waitUntil(lambda: isinstance(pilha.currentWidget(), TelaPainel), timeout=60_000)

    painel = pilha.currentWidget()
    assert isinstance(painel, TelaPainel)

    # a analise ficou disponivel e o diretorio de trabalho ainda existe (ate a purga)
    assert janela._ultimo_resultado is not None
    assert janela._ultimo_resultado.analysis.score.score is not None

    # fecha a analise: purga o diretorio temporario
    working_dir = janela._ultimo_resultado.working_dir
    janela._orchestrator.purgar_apos_relatorio()
    qtbot.waitUntil(lambda: not working_dir.exists(), timeout=10_000)
