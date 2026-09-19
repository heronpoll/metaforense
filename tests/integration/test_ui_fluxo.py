"""Teste de interface: fluxo T1 -> T2 -> T3 com um documento real (spec 20.1, nivel Interface).

Roda com a plataforma offscreen do Qt (sem abrir janela). Exercita o caminho
que o analista percorre: selecionar arquivo, processar em worker thread e
chegar ao painel de resultado.
"""

from __future__ import annotations

from pathlib import Path

from pytestqt.qtbot import QtBot

from metaforense.domain.model.document_type import TipoDocumento
from metaforense.ui.main_window import JanelaPrincipal
from metaforense.ui.screens.t1_inicio import TelaInicio
from metaforense.ui.screens.t3_painel import TelaPainel

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_fluxo_da_selecao_ate_o_painel(
    qtbot: QtBot, corpus_sintetico: list[Path]
) -> None:
    janela = JanelaPrincipal()
    qtbot.addWidget(janela)

    pilha = janela.centralWidget()
    assert isinstance(pilha.currentWidget(), TelaInicio)

    # simula a selecao do arquivo e do tipo (T1); a analise roda em worker thread
    arquivo = next(
        c for c in corpus_sintetico if c.name == "stru_revisao_pagina2_alterada.pdf"
    )
    janela._tela_inicio.arquivo_selecionado.emit(str(arquivo), TipoDocumento.NAO_DECLARADO)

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


def test_selecao_bloqueada_ate_o_tipo_ser_declarado(qtbot: QtBot) -> None:
    """DEC-15: sem tipo declarado nao ha como escolher arquivo.

    O relatorio da homologacao saiu com "Tipo declarado: Nao declarado"
    porque o campo era pulavel. Bloquear o botao *e* o arrastar-e-soltar e o
    que fecha os dois caminhos.
    """
    tela = TelaInicio()
    qtbot.addWidget(tela)

    assert not tela._botao_selecionar.isEnabled()
    assert not tela._drop.acceptDrops()
    assert tela.tipo_declarado is None

    indice = tela._combo_tipo.findData(TipoDocumento.FATURA_CONSUMO)
    assert indice > 0, "o tipo precisa estar na lista"
    tela._combo_tipo.setCurrentIndex(indice)

    assert tela._botao_selecionar.isEnabled()
    assert tela._drop.acceptDrops()
    assert tela.tipo_declarado is TipoDocumento.FATURA_CONSUMO


def test_nao_declarado_saiu_do_seletor(qtbot: QtBot) -> None:
    """"Nao declarado" nao pode ser escolhivel: e o estado que cega o eixo."""
    tela = TelaInicio()
    qtbot.addWidget(tela)

    assert tela._combo_tipo.findData(TipoDocumento.NAO_DECLARADO) == -1


def test_tipo_escolhido_chega_intacto_ao_orquestrador(qtbot: QtBot) -> None:
    """Regressao do bug que produziu "Tipo declarado: Nao declarado".

    TipoDocumento herda de str; o Qt devolve currentData() como str pura, e a
    checagem de tipo original descartava a escolha do analista sem avisar.
    Todos os tipos do seletor precisam voltar como membro do enum.
    """
    tela = TelaInicio()
    qtbot.addWidget(tela)

    for indice in range(1, tela._combo_tipo.count()):
        tela._combo_tipo.setCurrentIndex(indice)
        obtido = tela.tipo_declarado
        assert isinstance(obtido, TipoDocumento), (
            f"indice {indice} ({tela._combo_tipo.itemText(indice)}) devolveu "
            f"{obtido!r}, do tipo {type(obtido).__name__}"
        )
        assert obtido is not TipoDocumento.NAO_DECLARADO


def test_sinal_emite_o_tipo_declarado(qtbot: QtBot, tmp_path: Path) -> None:
    """O que a T1 emite e o que o orquestrador usa -- precisa ser o tipo escolhido."""
    tela = TelaInicio()
    qtbot.addWidget(tela)
    tela._combo_tipo.setCurrentIndex(tela._combo_tipo.findData(TipoDocumento.EXTRATO_BANCARIO))

    recebidos: list[object] = []
    tela.arquivo_selecionado.connect(lambda c, t: recebidos.append(t))
    tela._selecionar(str(tmp_path / "qualquer.pdf"))

    assert recebidos == [TipoDocumento.EXTRATO_BANCARIO]
