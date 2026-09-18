"""T1 -- Tela inicial (spec 4.3). Sem lista de analises recentes (sem persistencia)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from metaforense.infra.toolchain.health import check_all
from metaforense.ui.theme import colors

EXTENSOES_ACEITAS = (".pdf",)


class AreaDeSolturaArquivo(QFrame):
    """Area de drop central (spec 4.3): aceita arrastar-e-soltar um PDF."""

    arquivo_solto = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("cartao")
        self.setAcceptDrops(True)
        self.setMinimumSize(720, 296)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        titulo = QLabel("Arraste um PDF aqui")
        titulo.setStyleSheet(f"font-size: 18px; font-weight: 600; color: {colors.TEXTO_PRIMARIO};")
        subtitulo = QLabel("ou use o botão abaixo para selecionar o arquivo")
        subtitulo.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")
        layout.addWidget(titulo, alignment=titulo.alignment())
        layout.addWidget(subtitulo, alignment=subtitulo.alignment())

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
    """T1 -- selecao do documento a analisar."""

    arquivo_selecionado = Signal(str)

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

        botao = QPushButton("Selecionar arquivo")
        botao.setObjectName("primario")
        botao.setFixedWidth(220)
        botao.clicked.connect(self._abrir_dialogo)
        layout.addWidget(botao)

        cartoes = QHBoxLayout()
        for texto in ("Análise 100% local", "Original preservado", "Nada é armazenado"):
            rotulo = QLabel(texto)
            rotulo.setStyleSheet(
                f"background-color: {colors.SEVERIDADE_BAIXA_OK_FUNDO}; "
                f"color: {colors.SEVERIDADE_BAIXA_OK}; padding: 8px 14px; border-radius: 6px;"
            )
            cartoes.addWidget(rotulo)
        cartoes.addStretch()
        layout.addLayout(cartoes)

        layout.addStretch()

        self._rodape = QLabel()
        self._rodape.setStyleSheet(f"color: {colors.TEXTO_TERCIARIO};")
        layout.addWidget(self._rodape)
        self._atualizar_rodape()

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
        self.arquivo_selecionado.emit(caminho)
