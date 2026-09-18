"""T2 -- Processamento (spec 4.4). Progresso por etapa concluida, nunca percentual estimado."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from metaforense.domain.model.identity import DocumentIdentity
from metaforense.ui.theme import colors
from metaforense.ui.widgets.rotulos import rotulo_dado

NOMES_ETAPA = {
    "ingestao": "Ingestão e verificação de integridade",
    "ferramentas": "Execução das ferramentas forenses",
    "regras": "Avaliação das regras",
    "score": "Cálculo do score de integridade",
    "renderizacao": "Renderização das páginas",
}

TEXTO_ESTADO = {
    "aguardando": "Aguardando",
    "concluida": "Concluída",
    "falhou": "Falhou",
}


class TelaProcessamento(QWidget):
    """T2 -- lista de etapas com estado individual."""

    cancelar_solicitado = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 40)
        layout.setSpacing(16)

        self._titulo = QLabel()
        self._titulo.setStyleSheet("font-size: 20px; font-weight: 600;")
        layout.addWidget(self._titulo)

        self._sha = rotulo_dado()
        self._sha.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")
        layout.addWidget(self._sha)

        self._linhas_etapa: dict[str, QLabel] = {}
        for chave, nome in NOMES_ETAPA.items():
            rotulo = QLabel(f"○  {nome} — Aguardando")
            rotulo.setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO}; padding: 4px 0;")
            self._linhas_etapa[chave] = rotulo
            layout.addWidget(rotulo)

        layout.addStretch()

        botoes = QHBoxLayout()
        botoes.addStretch()
        self._botao_cancelar = QPushButton("Cancelar")
        self._botao_cancelar.clicked.connect(self.cancelar_solicitado.emit)
        botoes.addWidget(self._botao_cancelar)
        layout.addLayout(botoes)

    def reiniciar(self, caminho: str) -> None:
        nome = caminho.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
        self._titulo.setText(f"Analisando {nome}")
        self._sha.setText("Calculando identificação do arquivo…")
        for chave, nome_etapa in NOMES_ETAPA.items():
            self._linhas_etapa[chave].setText(f"○  {nome_etapa} — Aguardando")
            self._linhas_etapa[chave].setStyleSheet(f"color: {colors.TEXTO_SECUNDARIO};")

    def ao_iniciar(self, identidade: DocumentIdentity) -> None:
        self._sha.setText(
            f"{identidade.file_name}  ·  {identidade.size_bytes:,} bytes  ·  "
            f"SHA-256 {identidade.sha256}"
        )

    def ao_mudar_etapa(self, etapa: str, status: str) -> None:
        rotulo = self._linhas_etapa.get(etapa)
        if rotulo is None:
            return
        marca = {"concluida": "●", "falhou": "✕"}.get(status, "○")
        if status == "concluida":
            cor = colors.SEVERIDADE_BAIXA_OK
        elif status == "aguardando":
            cor = colors.TEXTO_SECUNDARIO
        else:
            cor = colors.SEVERIDADE_CRITICA_ALTA
        nome_etapa = NOMES_ETAPA.get(etapa, etapa)
        estado = TEXTO_ESTADO.get(status, status)
        rotulo.setText(f"{marca}  {nome_etapa} — {estado}")
        rotulo.setStyleSheet(f"color: {cor};")
