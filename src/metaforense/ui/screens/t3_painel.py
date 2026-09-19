"""T3 -- Painel do documento (spec 4.5). Tela principal de resultado.

Simplificacao desta primeira versao (ver relatorio de entrega): T4/T5/T6 nao
sao telas separadas ainda -- o detalhe de achado abre num dialogo simples, e
a aba "Detalhes tecnicos" mostra uma lista bruta em vez dos acordeoes
completos da spec.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from metaforense.app.orchestrator import ResultadoAnalise
from metaforense.domain.model.finding import Finding, Severidade, StatusRegra
from metaforense.domain.model.score import NOME_EIXO, FaixaClassificacao
from metaforense.ui.theme import colors
from metaforense.ui.widgets.rotulos import rotulo_dado

_COR_SEVERIDADE = {
    Severidade.CRITICA: (colors.SEVERIDADE_CRITICA_ALTA, colors.SEVERIDADE_CRITICA_ALTA_FUNDO),
    Severidade.ALTA: (colors.SEVERIDADE_CRITICA_ALTA, colors.SEVERIDADE_CRITICA_ALTA_FUNDO),
    Severidade.MEDIA: (colors.SEVERIDADE_MEDIA_TEXTO, colors.SEVERIDADE_MEDIA_FUNDO),
    Severidade.BAIXA: (colors.SEVERIDADE_BAIXA_OK, colors.SEVERIDADE_BAIXA_OK_FUNDO),
    Severidade.INFORMATIVA: (colors.TEXTO_SECUNDARIO, colors.FUNDO_APP),
}

_COR_FAIXA = {
    FaixaClassificacao.INTEGRIDADE_ELEVADA: colors.SEVERIDADE_BAIXA_OK,
    FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES: colors.SEVERIDADE_BAIXA_OK,
    FaixaClassificacao.INTEGRIDADE_MODERADA: colors.SEVERIDADE_MEDIA,
    FaixaClassificacao.INTEGRIDADE_REDUZIDA: colors.SEVERIDADE_CRITICA_ALTA,
    FaixaClassificacao.INTEGRIDADE_CRITICA: colors.SEVERIDADE_CRITICA_ALTA,
    FaixaClassificacao.INCONCLUSIVA: colors.TEXTO_SECUNDARIO,
    FaixaClassificacao.NAO_AVALIADO: colors.TEXTO_TERCIARIO,
}


class _DialogoAchado(QDialog):
    """Aproxima T4 (detalhe do achado) -- versao simplificada em dialogo."""

    def __init__(self, achado: Finding, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(achado.message_user)
        self.resize(560, 420)
        layout = QVBoxLayout(self)

        cor_texto, cor_fundo = _COR_SEVERIDADE[achado.severity]
        etiqueta = rotulo_dado(
            f"Classe de evidência {achado.evidence_class.value}  ·  {achado.rule_id}"
        )
        etiqueta.setStyleSheet(
            f"background-color: {cor_fundo}; color: {cor_texto}; padding: 6px 10px; "
            "border-radius: 4px;"
        )
        layout.addWidget(etiqueta)

        titulo = rotulo_dado(achado.message_user, quebrar_linha=True)
        titulo.setStyleSheet("font-size: 17px; font-weight: 600; margin-top: 8px;")
        layout.addWidget(titulo)

        paginas = (
            "Páginas afetadas: " + ", ".join(str(p) for p in achado.pages)
            if achado.pages
            else "Este achado é do documento como um todo, não de uma página específica."
        )
        caixa_significado = QTextEdit()
        caixa_significado.setReadOnly(True)
        caixa_significado.setPlainText(
            f"O QUE ISSO SIGNIFICA\n\n{achado.name}.\n\n{paginas}"
        )
        layout.addWidget(caixa_significado)

        caixa_normal = QTextEdit()
        caixa_normal.setReadOnly(True)
        caixa_normal.setPlainText(f"QUANDO ISSO É NORMAL\n\n{achado.false_positives}")
        layout.addWidget(caixa_normal)

        # Spec 4.10: codigo de regra e condicao tecnica so como referencia
        # secundaria, aqui na T4 -- nunca na T3.
        rodape = rotulo_dado(
            f"Referência técnica: {achado.rule_id} · {achado.message_detail}\n"
            f"Impacto no score: {achado.penalty_applied}"
            + (f" · {achado.nota_score}" if achado.nota_score else ""),
            quebrar_linha=True,
        )
        rodape.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO}; font-size: 11px;")
        layout.addWidget(rodape)

        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.accept)
        layout.addWidget(fechar)


class _CartaoAchado(QFrame):
    clicado = Signal(object)

    def __init__(self, achado: Finding) -> None:
        super().__init__()
        self._achado = achado
        self.setObjectName("cartao")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(self)

        cor_texto, cor_fundo = _COR_SEVERIDADE[achado.severity]
        etiqueta = QLabel(achado.evidence_class.value)
        etiqueta.setFixedWidth(24)
        etiqueta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        etiqueta.setStyleSheet(
            f"background-color: {cor_fundo}; color: {cor_texto}; border-radius: 4px; "
            "font-weight: 700;"
        )
        layout.addWidget(etiqueta)

        titulo = rotulo_dado(achado.message_user, quebrar_linha=True)
        titulo.setStyleSheet("font-weight: 600;")
        layout.addWidget(titulo)

        # Spec 4.10: nenhum codigo de regra nem expressao tecnica aparece na T3.
        # A segunda linha do cartao traz a contencao de falso positivo, em
        # linguagem corrente -- que e o que o analista precisa para decidir.
        detalhe = rotulo_dado(achado.false_positives, quebrar_linha=True)
        detalhe.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO}; font-size: 12px;")
        layout.addWidget(detalhe)

    def mousePressEvent(self, event: object) -> None:  # noqa: N802
        self.clicado.emit(self._achado)
        super().mousePressEvent(event)  # type: ignore[arg-type]


class TelaPainel(QWidget):
    """T3 -- painel principal de resultado da analise."""

    nova_analise_solicitada = Signal()
    relatorio_solicitado = Signal(object)  # ResultadoAnalise

    def __init__(self, pacote: ResultadoAnalise) -> None:
        super().__init__()
        self._pacote = pacote

        layout_raiz = QVBoxLayout(self)
        layout_raiz.setContentsMargins(0, 0, 0, 0)
        layout_raiz.setSpacing(0)

        layout_raiz.addWidget(self._faixa_classificacao())
        layout_raiz.addWidget(self._painel_de_eixos())

        splitter = QSplitter()
        splitter.addWidget(self._coluna_esquerda())
        splitter.addWidget(self._coluna_direita())
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout_raiz.addWidget(splitter, stretch=1)

        layout_raiz.addWidget(self._rodape())

    # ------------------------------------------------------------------
    def _faixa_classificacao(self) -> QWidget:
        analise = self._pacote.analysis
        cor = _COR_FAIXA[analise.score.classificacao]
        faixa = QFrame()
        faixa.setStyleSheet(f"background-color: {cor}; color: white;")
        faixa.setFixedHeight(96)
        layout = QHBoxLayout(faixa)
        layout.setContentsMargins(24, 12, 24, 12)

        col_esq = QVBoxLayout()
        classificacao = QLabel(analise.score.titulo.upper())
        classificacao.setStyleSheet("font-size: 18px; font-weight: 700; color: white;")
        col_esq.addWidget(classificacao)
        identidade = analise.document
        info = rotulo_dado(
            f"{identidade.file_name}  ·  {identidade.size_bytes:,} bytes  ·  "
            f"SHA-256 {identidade.sha256}  ·  {identidade.analyzed_at:%d/%m/%Y %H:%M}"
        )
        info.setStyleSheet("color: white;")
        col_esq.addWidget(info)
        layout.addLayout(col_esq, stretch=1)

        col_dir = QVBoxLayout()
        cobertura_lbl = QLabel(f"Cobertura da análise {analise.coverage.percent}%")
        cobertura_lbl.setStyleSheet("color: white; font-weight: 600;")
        col_dir.addWidget(cobertura_lbl, alignment=Qt.AlignmentFlag.AlignRight)
        col_dir.addStretch()
        layout.addLayout(col_dir)

        return faixa

    def _painel_de_eixos(self) -> QWidget:
        """Os três eixos lado a lado (DEC-10).

        Exibidos separadamente de propósito: um documento pode ter integridade
        estrutural intacta e procedência inaceitável, e dizer só um número
        esconderia justamente isso.
        """
        quadro = QFrame()
        quadro.setObjectName("cartao")
        layout = QHBoxLayout(quadro)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(28)

        for resultado in self._pacote.analysis.score.eixos:
            coluna = QVBoxLayout()
            coluna.setSpacing(2)

            nome = QLabel(NOME_EIXO[resultado.eixo])
            nome.setStyleSheet(
                f"color: {colors.TEXTO_SECUNDARIO}; font-size: 11px; font-weight: 600;"
            )
            coluna.addWidget(nome)

            if resultado.avaliado and resultado.score is not None:
                cor = _COR_FAIXA[resultado.faixa]
                valor = rotulo_dado(str(resultado.score))
                valor.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {cor};")
                coluna.addWidget(valor)
                titulo = rotulo_dado(resultado.titulo, quebrar_linha=True)
                titulo.setStyleSheet(f"color: {cor}; font-size: 11px;")
                coluna.addWidget(titulo)
            else:
                valor = QLabel("—")
                valor.setStyleSheet(
                    f"font-size: 22px; font-weight: 700; color: {colors.TEXTO_TERCIARIO};"
                )
                coluna.addWidget(valor)
                titulo = QLabel("Não avaliado")
                titulo.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO}; font-size: 11px;")
                coluna.addWidget(titulo)

            if resultado.motivo_nao_avaliado:
                motivo = QLabel(resultado.motivo_nao_avaliado)
                motivo.setWordWrap(True)
                motivo.setMaximumWidth(280)
                motivo.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO}; font-size: 10px;")
                coluna.addWidget(motivo)

            coluna.addStretch()
            layout.addLayout(coluna)

        layout.addStretch()
        return quadro

    def _coluna_esquerda(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 16, 12, 16)

        layout.addWidget(self._tira_de_paginas())

        titulo = QLabel("Principais achados")
        titulo.setStyleSheet("font-size: 15px; font-weight: 600; margin-top: 12px;")
        layout.addWidget(titulo)

        area = QScrollArea()
        area.setWidgetResizable(True)
        conteudo = QWidget()
        lista = QVBoxLayout(conteudo)

        disparadas = [
            f for f in self._pacote.analysis.findings if f.status == StatusRegra.DISPARADA
        ]
        disparadas.sort(key=lambda f: f.penalty_applied)
        principais = disparadas[:5]
        for achado in principais:
            cartao = _CartaoAchado(achado)
            cartao.clicado.connect(self._abrir_detalhe)
            lista.addWidget(cartao)

        restantes = len(disparadas) - len(principais)
        if restantes > 0:
            rodape = QLabel(f"+ {restantes} achado(s) de menor severidade nos detalhes técnicos")
            rodape.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO};")
            lista.addWidget(rodape)
        if not disparadas:
            vazio = QLabel("Nenhuma anomalia técnica identificada nas verificações realizadas.")
            vazio.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")
            lista.addWidget(vazio)

        lista.addStretch()
        area.setWidget(conteudo)
        layout.addWidget(area, stretch=1)
        return widget

    def _tira_de_paginas(self) -> QWidget:
        lista = QListWidget()
        lista.setFlow(QListWidget.Flow.LeftToRight)
        lista.setFixedHeight(190)
        lista.setResizeMode(QListWidget.ResizeMode.Adjust)
        lista.setIconSize(QSize(100, 140))
        lista.setViewMode(QListWidget.ViewMode.IconMode)
        lista.setMovement(QListWidget.Movement.Static)
        lista.setWordWrap(True)
        paginas_com_achado = {
            p
            for f in self._pacote.analysis.findings
            if f.status == StatusRegra.DISPARADA
            for p in f.pages
        }
        for numero, caminho in sorted(self._pacote.page_renders.items()):
            item = QListWidgetItem()
            pix = QPixmap(str(caminho))
            if not pix.isNull():
                miniatura = pix.scaledToHeight(140, Qt.TransformationMode.SmoothTransformation)
                item.setIcon(QIcon(miniatura))
            marca = " ⚠" if numero in paginas_com_achado else ""
            item.setText(f"Pág. {numero}{marca}")
            lista.addItem(item)
        return lista

    def _coluna_direita(self) -> QWidget:
        widget = QWidget()
        widget.setFixedWidth(372)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 16, 24, 16)

        titulo = QLabel("Metadados")
        titulo.setStyleSheet("font-size: 15px; font-weight: 600;")
        layout.addWidget(titulo)

        mnd = self._pacote.analysis.mnd
        campos = [
            ("Criado em", mnd.metadata.dates.creation if mnd.metadata.dates else None),
            ("Modificado em", mnd.metadata.dates.modification if mnd.metadata.dates else None),
            ("Criado por", mnd.metadata.producers.creator if mnd.metadata.producers else None),
            ("Processado por", mnd.metadata.producers.producer if mnd.metadata.producers else None),
            ("Revisões", mnd.revisions.count),
            ("Páginas", mnd.structure.page_count),
            ("Versão do PDF", mnd.structure.pdf_version_header),
            (
                "Assinatura digital",
                "Presente" if mnd.signatures.count > 0 else "Não possui",
            ),
        ]
        for rotulo, valor in campos:
            linha = rotulo_dado(
                f"{rotulo}: {valor if valor not in (None, '') else '—'}", quebrar_linha=True
            )
            linha.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO}; padding: 3px 0;")
            layout.addWidget(linha)

        layout.addStretch()
        return widget

    def _rodape(self) -> QWidget:
        rodape = QFrame()
        rodape.setObjectName("rodape")
        rodape.setFixedHeight(70)
        # Escopo por objectName: sem isso a regra cascatearia para os botoes
        # filhos e apagaria o verde BASA do botao primario.
        rodape.setStyleSheet(
            f"QFrame#rodape {{ background-color: {colors.SUPERFICIE_CARTAO}; "
            f"border-top: 1px solid {colors.BORDA}; }}"
        )
        layout = QHBoxLayout(rodape)
        layout.setContentsMargins(24, 8, 24, 8)

        aviso = QLabel(
            "Esta análise é estrutural e de metadados: não avalia a veracidade do "
            "conteúdo do documento. A conclusão é do analista."
        )
        aviso.setWordWrap(True)
        aviso.setMaximumWidth(620)
        aviso.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO}; font-size: 11px;")
        layout.addWidget(aviso)
        layout.addStretch()

        botao_nova = QPushButton("Nova análise")
        botao_nova.clicked.connect(self.nova_analise_solicitada.emit)
        layout.addWidget(botao_nova)

        botao_relatorio = QPushButton("Gerar relatório")
        botao_relatorio.setObjectName("primario")
        botao_relatorio.clicked.connect(lambda: self.relatorio_solicitado.emit(self._pacote))
        layout.addWidget(botao_relatorio)

        return rodape

    def _abrir_detalhe(self, achado: Finding) -> None:
        dialogo = _DialogoAchado(achado, self)
        dialogo.exec()
