"""Janela principal: T1 -> T2 -> T3 -> T7 -> purga -> T1 (spec 5.1).

O `Orchestrator` roda numa `QThread` dedicada -- a thread de interface nunca
faz I/O (invariante implicita da spec 6.3.5 e 9).
"""

from __future__ import annotations

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QDialog, QMainWindow, QMessageBox, QStackedWidget

from metaforense.app.config import carregar_configuracao
from metaforense.app.orchestrator import Orchestrator, ResultadoAnalise
from metaforense.app.reporting.json_report import gerar_relatorio_json
from metaforense.app.reporting.pdf_report import gerar_relatorio_pdf
from metaforense.domain.model.document_type import TipoDocumento
from metaforense.infra.intake.purge import varrer_orfaos
from metaforense.ui.screens.t1_inicio import TelaInicio
from metaforense.ui.screens.t2_processamento import TelaProcessamento
from metaforense.ui.screens.t3_painel import TelaPainel
from metaforense.ui.screens.t7_relatorio import DialogoRelatorio
from metaforense.ui.theme import colors
from metaforense.ui.theme.typography import FAMILIA_FONTE

FOLHA_DE_ESTILO = f"""
QWidget {{
    background-color: {colors.FUNDO_APP};
    color: {colors.TEXTO_PRIMARIO};
    font-family: {FAMILIA_FONTE};
    font-size: 13px;
}}
QMainWindow {{
    background-color: {colors.FUNDO_APP};
}}
QPushButton {{
    min-height: 38px;
    padding: 0 16px;
    border-radius: 6px;
    border: 1px solid {colors.BORDA};
    background-color: {colors.SUPERFICIE_CARTAO};
}}
QPushButton#primario {{
    background-color: {colors.VERDE_ESCURO};
    color: white;
    border: none;
    font-weight: 600;
}}
QPushButton#primario:hover {{
    background-color: #00543d;
}}
QPushButton:disabled {{
    color: {colors.TEXTO_TERCIARIO};
}}
QFrame#cartao {{
    background-color: {colors.SUPERFICIE_CARTAO};
    border: 1px solid {colors.BORDA};
    border-radius: 8px;
}}
"""


class JanelaPrincipal(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MetaForense")
        self.resize(1280, 860)
        self.setStyleSheet(FOLHA_DE_ESTILO)

        carregar_configuracao()
        varrer_orfaos()  # spec FA-06: limpa remanescentes de encerramento abrupto

        self._thread: QThread | None = None
        self._orchestrator: Orchestrator | None = None
        self._ultimo_resultado: ResultadoAnalise | None = None

        self._pilha = QStackedWidget()
        self.setCentralWidget(self._pilha)

        self._tela_inicio = TelaInicio()
        self._tela_inicio.arquivo_selecionado.connect(self._iniciar_analise)
        self._pilha.addWidget(self._tela_inicio)

        self._tela_processamento = TelaProcessamento()
        self._tela_processamento.cancelar_solicitado.connect(self._cancelar_analise)
        self._pilha.addWidget(self._tela_processamento)

        self._tela_painel: TelaPainel | None = None

        self._pilha.setCurrentWidget(self._tela_inicio)

    # ------------------------------------------------------------------
    def _iniciar_analise(
        self, caminho: str, tipo: TipoDocumento = TipoDocumento.NAO_DECLARADO
    ) -> None:
        self._tela_processamento.reiniciar(caminho)
        self._pilha.setCurrentWidget(self._tela_processamento)

        self._thread = QThread(self)
        self._orchestrator = Orchestrator()
        self._orchestrator.moveToThread(self._thread)

        self._orchestrator.analysis_started.connect(self._tela_processamento.ao_iniciar)
        self._orchestrator.step_changed.connect(self._tela_processamento.ao_mudar_etapa)
        self._orchestrator.analysis_finished.connect(self._ao_concluir)
        self._orchestrator.analysis_failed.connect(self._ao_falhar)

        orquestrador = self._orchestrator
        self._thread.started.connect(lambda: orquestrador.analisar(caminho, tipo))
        self._thread.start()

    def _cancelar_analise(self) -> None:
        if self._orchestrator is not None:
            self._orchestrator.cancelar()

    def _ao_concluir(self, pacote: ResultadoAnalise) -> None:
        self._ultimo_resultado = pacote
        self._encerrar_thread()

        self._tela_painel = TelaPainel(pacote)
        self._tela_painel.nova_analise_solicitada.connect(self._fechar_analise)
        self._tela_painel.relatorio_solicitado.connect(self._gerar_relatorio)
        self._pilha.addWidget(self._tela_painel)
        self._pilha.setCurrentWidget(self._tela_painel)

    def _gerar_relatorio(self, pacote: ResultadoAnalise) -> None:
        dialogo = DialogoRelatorio(pacote.analysis.document.file_name, self)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            if dialogo.formato == "json":
                gerar_relatorio_json(
                    pacote, dialogo.destino, observacoes_analista=dialogo.observacoes
                )
            else:
                gerar_relatorio_pdf(
                    pacote,
                    dialogo.destino,
                    observacoes_analista=dialogo.observacoes,
                    incluir_anexo_tecnico=dialogo.incluir_anexo_tecnico,
                )
        except OSError as exc:
            QMessageBox.warning(self, "Não foi possível gravar o relatório", str(exc))
            return

        # Spec 12.3: relatorio gerado -> purga imediata, sem confirmacao.
        if self._orchestrator is not None:
            self._orchestrator.purgar_apos_relatorio()
        QMessageBox.information(
            self,
            "Relatório gerado",
            f"Relatório salvo em:\n{dialogo.destino}\n\n"
            "Os dados temporários desta análise foram apagados.",
        )
        self._voltar_ao_inicio()

    def _fechar_analise(self) -> None:
        """Spec 12.3: usuario fecha a analise -> confirmacao, depois purga."""
        resposta = QMessageBox.question(
            self,
            "Fechar análise",
            "Fechar esta análise sem gerar relatório? Os dados serão apagados.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return
        if self._orchestrator is not None:
            self._orchestrator.purgar_apos_relatorio()
        self._voltar_ao_inicio()

    def _ao_falhar(self, motivo: str) -> None:
        self._encerrar_thread()
        QMessageBox.warning(self, "Não foi possível concluir a análise", motivo)
        self._pilha.setCurrentWidget(self._tela_inicio)

    def _encerrar_thread(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None

    def _voltar_ao_inicio(self) -> None:
        if self._tela_painel is not None:
            self._pilha.removeWidget(self._tela_painel)
            self._tela_painel.deleteLater()
            self._tela_painel = None
        self._ultimo_resultado = None
        self._pilha.setCurrentWidget(self._tela_inicio)

    def closeEvent(self, event: object) -> None:  # noqa: N802 -- override Qt
        if self._orchestrator is not None and self._ultimo_resultado is not None:
            self._orchestrator.purgar_apos_relatorio()
        super().closeEvent(event)  # type: ignore[arg-type]
