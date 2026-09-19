"""T1 -- Tela inicial (spec 4.3). Sem lista de analises recentes (sem persistencia)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from metaforense.domain.model.document_type import NOME_TIPO, TipoDocumento
from metaforense.infra.toolchain.health import check_all
from metaforense.ui.theme import colors

_TEXTO_PLACEHOLDER = "— selecione o tipo —"

# `NAO_DECLARADO` saiu da lista de propósito: sem o tipo, 6 das 8 verificações
# de procedência ficam sem resposta e o eixo inteiro sai como não avaliado.
# Deixar o analista seguir sem declarar produzia um relatório que dizia
# "Procedência coerente, 100" sobre um documento feito em ferramenta de design.
_ORDEM_TIPOS = (
    TipoDocumento.FATURA_CONSUMO,
    TipoDocumento.EXTRATO_BANCARIO,
    TipoDocumento.CONTRACHEQUE,
    TipoDocumento.COMPROVANTE_PAGAMENTO,
    TipoDocumento.NOTA_FISCAL,
    TipoDocumento.CONTRATO,
    TipoDocumento.CERTIDAO_DECLARACAO,
    TipoDocumento.DOCUMENTO_IDENTIFICACAO,
    TipoDocumento.OUTRO,
)

EXTENSOES_ACEITAS = (".pdf",)


class AreaDeSolturaArquivo(QFrame):
    """Area de drop central (spec 4.3): aceita arrastar-e-soltar um PDF."""

    arquivo_solto = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("cartao")
        self.setAcceptDrops(False)
        self.setMinimumSize(720, 296)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._titulo = QLabel()
        self._subtitulo = QLabel()
        self._subtitulo.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")
        layout.addWidget(self._titulo, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._subtitulo, alignment=Qt.AlignmentFlag.AlignCenter)
        self.definir_habilitado(False)

    def definir_habilitado(self, habilitado: bool) -> None:
        """Só aceita arquivo depois que o tipo foi declarado (DEC-15).

        Bloquear o drop, e não apenas o botão, é o que impede que arrastar um
        PDF contorne a declaração obrigatória.
        """
        self.setAcceptDrops(habilitado)
        cor = colors.TEXTO_PRIMARIO if habilitado else colors.TEXTO_TERCIARIO
        self._titulo.setStyleSheet(f"font-size: 18px; font-weight: 600; color: {cor};")
        self._titulo.setText(
            "Arraste um PDF aqui" if habilitado else "Declare primeiro o tipo do documento"
        )
        self._subtitulo.setText(
            "ou use o botão abaixo para selecionar o arquivo"
            if habilitado
            else "o campo abaixo libera a seleção do arquivo"
        )

    def dragEnterEvent(self, event: object) -> None:  # noqa: N802
        mime = event.mimeData()  # type: ignore[attr-defined]
        if mime.hasUrls() and any(
            u.toLocalFile().lower().endswith(EXTENSOES_ACEITAS) for u in mime.urls()
        ):
            event.acceptProposedAction()  # type: ignore[attr-defined]

    def dropEvent(self, event: object) -> None:  # noqa: N802
        urls = event.mimeData().urls()  # type: ignore[attr-defined]
        for url in urls:
            caminho = url.toLocalFile()
            if caminho.lower().endswith(EXTENSOES_ACEITAS):
                self.arquivo_solto.emit(caminho)
                return


class TelaInicio(QWidget):
    """T1 -- selecao do documento a analisar e do tipo declarado."""

    arquivo_selecionado = Signal(str, object)  # caminho, TipoDocumento

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 40)
        layout.setSpacing(24)

        marca = QLabel("MetaForense")
        marca.setStyleSheet(f"font-size: 26px; font-weight: 700; color: {colors.VERDE_ESCURO};")
        layout.addWidget(marca)

        self._drop = AreaDeSolturaArquivo()
        self._drop.arquivo_solto.connect(self._selecionar)
        layout.addWidget(self._drop)

        self._botao_selecionar = QPushButton("Selecionar arquivo")
        self._botao_selecionar.setObjectName("primario")
        self._botao_selecionar.setFixedWidth(220)
        self._botao_selecionar.clicked.connect(self._abrir_dialogo)

        layout.addLayout(self._seletor_de_tipo())
        layout.addWidget(self._botao_selecionar)
        self._tipo_mudou()  # estado inicial: sem tipo declarado, seleção bloqueada

        cartoes = QHBoxLayout()
        for texto in ("Análise 100% local", "Original preservado", "Nada é armazenado"):
            selo = QLabel(texto)
            selo.setStyleSheet(
                f"background-color: {colors.SEVERIDADE_BAIXA_OK_FUNDO}; "
                f"color: {colors.SEVERIDADE_BAIXA_OK}; padding: 8px 14px; border-radius: 6px;"
            )
            cartoes.addWidget(selo)
        cartoes.addStretch()
        layout.addLayout(cartoes)

        layout.addStretch()

        self._rodape = QLabel()
        self._rodape.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO};")
        layout.addWidget(self._rodape)
        self._atualizar_rodape()

    def _seletor_de_tipo(self) -> QHBoxLayout:
        """Declaração do tipo -- habilita o eixo de Procedência (DEC-10, DEC-15).

        É obrigatória: enquanto o analista não escolher, não há como selecionar
        arquivo. O eixo de Procedência pergunta se a origem é compatível com o
        que o documento afirma ser, e essa pergunta não existe sem a segunda
        metade.
        """
        linha = QHBoxLayout()
        rotulo = QLabel("Este documento deveria ser:")
        rotulo.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")
        linha.addWidget(rotulo)

        self._combo_tipo = QComboBox()
        self._combo_tipo.setMinimumWidth(300)
        self._combo_tipo.setMinimumHeight(38)
        self._combo_tipo.addItem(_TEXTO_PLACEHOLDER, None)
        for tipo in _ORDEM_TIPOS:
            self._combo_tipo.addItem(NOME_TIPO[tipo], tipo)
        self._combo_tipo.currentIndexChanged.connect(self._tipo_mudou)
        linha.addWidget(self._combo_tipo)

        self._ajuda_tipo = QLabel()
        self._ajuda_tipo.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO}; font-size: 11px;")
        linha.addWidget(self._ajuda_tipo)
        linha.addStretch()
        return linha

    @property
    def tipo_declarado(self) -> TipoDocumento | None:
        """O tipo escolhido, ou `None` enquanto o analista não escolheu.

        `TipoDocumento` herda de `str`, e o Qt guarda o dado do item como
        QVariant: `currentData()` devolve a *string* `"fatura_consumo"`, não o
        membro do enum. Um `isinstance(dados, TipoDocumento)` seco falha aí e
        descarta em silêncio a escolha do analista -- foi assim que uma
        análise feita com o tipo declarado saiu no relatório como "Não
        declarado". Por isso a string é reconvertida.
        """
        dados = self._combo_tipo.currentData()
        if isinstance(dados, TipoDocumento):
            return dados
        if isinstance(dados, str):
            try:
                return TipoDocumento(dados)
            except ValueError:
                return None
        return None

    def _tipo_mudou(self) -> None:
        """Libera a seleção de arquivo apenas depois que o tipo foi declarado."""
        declarado = self.tipo_declarado is not None
        self._botao_selecionar.setEnabled(declarado)
        self._drop.definir_habilitado(declarado)
        self._ajuda_tipo.setText(
            "Permite verificar se a origem do arquivo é compatível."
            if declarado
            else "Escolha o tipo para liberar a seleção do arquivo."
        )

    def _atualizar_rodape(self) -> None:
        try:
            resultados = check_all()
            disponiveis = sum(1 for r in resultados if r.available)
            total = len(resultados)
            self._rodape.setText(f"Ferramentas de análise: {disponiveis} de {total} disponíveis")
        except OSError:
            self._rodape.setText("Ferramentas de análise: verificação indisponível")

    def _abrir_dialogo(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Selecionar documento PDF", str(Path.home()), "PDF (*.pdf)"
        )
        if caminho:
            self._selecionar(caminho)

    def _selecionar(self, caminho: str) -> None:
        tipo = self.tipo_declarado
        if tipo is None:
            return  # não deveria acontecer: sem tipo, botão e drop estão bloqueados
        self.arquivo_selecionado.emit(caminho, tipo)
