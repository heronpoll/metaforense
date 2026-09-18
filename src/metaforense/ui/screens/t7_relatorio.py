"""T7 -- Geracao de relatorio (spec 4.9). Dialogo modal.

Apos a geracao, os dados da analise sao purgados (spec 12.3) -- o aviso
aparece no proprio dialogo, antes da confirmacao.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from metaforense.ui.theme import colors

FORMATOS = {"PDF (padrão)": "pdf", "JSON": "json"}


class DialogoRelatorio(QDialog):
    """Coleta formato, destino e observacoes do analista antes de gerar."""

    def __init__(self, nome_documento: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Gerar relatório")
        self.resize(560, 420)

        layout = QVBoxLayout(self)
        formulario = QFormLayout()

        self._combo_formato = QComboBox()
        self._combo_formato.addItems(list(FORMATOS.keys()))
        formulario.addRow("Formato:", self._combo_formato)

        self._checkbox_anexo = QCheckBox("Incluir anexo com dados técnicos")
        formulario.addRow("", self._checkbox_anexo)

        destino_linha = QHBoxLayout()
        sugestao = Path.home() / f"relatorio_{Path(nome_documento).stem}.pdf"
        self._campo_destino = QLineEdit(str(sugestao))
        botao_procurar = QPushButton("Escolher…")
        botao_procurar.clicked.connect(self._escolher_destino)
        destino_linha.addWidget(self._campo_destino)
        destino_linha.addWidget(botao_procurar)
        container_destino = QWidget()
        container_destino.setLayout(destino_linha)
        formulario.addRow("Destino:", container_destino)

        layout.addLayout(formulario)

        rotulo_obs = QLabel(
            "Observações do analista (manifestação humana, identificada no relatório):"
        )
        rotulo_obs.setWordWrap(True)
        layout.addWidget(rotulo_obs)
        self._campo_observacoes = QTextEdit()
        layout.addWidget(self._campo_observacoes)

        aviso = QLabel("Após a geração, os dados desta análise serão apagados.")
        aviso.setStyleSheet(
            f"background-color: {colors.SEVERIDADE_MEDIA_FUNDO}; "
            f"color: {colors.SEVERIDADE_MEDIA_TEXTO}; padding: 8px; border-radius: 4px;"
        )
        aviso.setWordWrap(True)
        layout.addWidget(aviso)

        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)

        self._combo_formato.currentTextChanged.connect(self._ajustar_extensao)

    def _ajustar_extensao(self, texto_formato: str) -> None:
        extensao = FORMATOS.get(texto_formato, "pdf")
        caminho = Path(self._campo_destino.text())
        self._campo_destino.setText(str(caminho.with_suffix(f".{extensao}")))

    def _escolher_destino(self) -> None:
        extensao = FORMATOS[self._combo_formato.currentText()]
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar relatório",
            self._campo_destino.text(),
            f"{extensao.upper()} (*.{extensao})",
        )
        if caminho:
            self._campo_destino.setText(caminho)

    # ------------------------------------------------------------------
    @property
    def formato(self) -> str:
        return FORMATOS[self._combo_formato.currentText()]

    @property
    def destino(self) -> Path:
        return Path(self._campo_destino.text())

    @property
    def observacoes(self) -> str:
        return self._campo_observacoes.toPlainText()

    @property
    def incluir_anexo_tecnico(self) -> bool:
        return self._checkbox_anexo.isChecked()
