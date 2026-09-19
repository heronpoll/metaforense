"""Orquestrador: pipeline completo, sinais Qt, purga (spec 6.3.5, 5.1).

Roda inteiramente fora da thread de interface -- todo metodo pesado aqui e
chamado de uma worker thread (QThread) pela camada de apresentacao, nunca
diretamente do thread principal do Qt.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from metaforense.domain.evidence.manager import EvidenceManager
from metaforense.domain.model.analysis import AnalysisResult
from metaforense.domain.model.document_type import TipoDocumento
from metaforense.domain.model.identity import OriginalPath
from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.engine import avaliar_catalogo, calcular_cobertura
from metaforense.domain.scoring.engine import calcular_score
from metaforense.infra.intake.ingest import ErroDeIntegridade, confirmar_inalteracao, ingerir
from metaforense.infra.intake.purge import purgar
from metaforense.infra.normalizer.build_mnd import construir_mnd
from metaforense.infra.rendering.pages import renderizar_todas_as_paginas

ETAPAS = ("ingestao", "ferramentas", "regras", "score", "renderizacao")


@dataclass(frozen=True)
class ResultadoAnalise:
    """Pacote completo devolvido ao final de uma analise -- o que a UI consome."""

    analysis: AnalysisResult
    evidence_manager: EvidenceManager
    page_renders: dict[int, Path]
    working_dir: Path
    original_path: str
    tipo_declarado: TipoDocumento = TipoDocumento.NAO_DECLARADO


class Orchestrator(QObject):
    """Coordena ingestao -> normalizacao -> regras -> score -> renderizacao.

    Sinais emitidos de worker thread (spec 6.3.5):
    analysis_started(DocumentIdentity), step_changed(str, str),
    analysis_finished(ResultadoAnalise), analysis_failed(str), purge_completed().
    """

    analysis_started = Signal(object)
    step_changed = Signal(str, str)
    analysis_finished = Signal(object)
    analysis_failed = Signal(str)
    purge_completed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._cancelado = False
        self._working_dir: Path | None = None

    def cancelar(self) -> None:
        self._cancelado = True

    def analisar(
        self,
        caminho_original: str,
        tipo_declarado: TipoDocumento = TipoDocumento.NAO_DECLARADO,
    ) -> None:
        """Executa o pipeline completo. Chamar de dentro de uma worker thread.

        `tipo_declarado` e o que o analista informou na T1; habilita o eixo
        de Procedencia (DEC-10).
        """
        self._cancelado = False
        try:
            resultado_ingestao = ingerir(OriginalPath(caminho_original))
        except (FileNotFoundError, ErroDeIntegridade, OSError) as exc:
            self.analysis_failed.emit(f"Falha na ingestão: {exc}")
            return

        self._working_dir = resultado_ingestao.working_dir
        self.analysis_started.emit(resultado_ingestao.identity)
        self.step_changed.emit("ingestao", "concluida")

        if self._cancelado:
            self._purgar_e_notificar()
            return

        try:
            mnd, tool_runs = construir_mnd(
                resultado_ingestao.working_path, tipo_declarado=tipo_declarado
            )
        except Exception as exc:  # noqa: BLE001 -- nunca derruba a aplicacao (spec 15.2)
            self.step_changed.emit("ferramentas", "falhou")
            self.analysis_failed.emit(f"Erro inesperado ao processar o documento: {exc}")
            self._purgar_e_notificar()
            return
        self.step_changed.emit("ferramentas", "concluida")

        if self._cancelado:
            self._purgar_e_notificar()
            return

        findings, evidencias = avaliar_catalogo(CATALOGO, mnd)
        coverage = calcular_cobertura(mnd)
        self.step_changed.emit("regras", "concluida")

        score, findings_ajustados = calcular_score(findings, coverage, mnd)
        self.step_changed.emit("score", "concluida")

        if self._cancelado:
            self._purgar_e_notificar()
            return

        page_renders = renderizar_todas_as_paginas(
            resultado_ingestao.working_path, resultado_ingestao.working_dir / "paginas"
        )
        self.step_changed.emit("renderizacao", "concluida")

        integridade_confirmada = confirmar_inalteracao(
            OriginalPath(caminho_original), resultado_ingestao.identity.sha256
        )
        identidade_final = dataclasses.replace(
            resultado_ingestao.identity, integrity_confirmed=integridade_confirmada
        )

        analysis_result = AnalysisResult(
            document=identidade_final,
            mnd=mnd,
            coverage=coverage,
            findings=findings_ajustados,
            score=score,
            tools=tool_runs,
        )

        pacote = ResultadoAnalise(
            analysis=analysis_result,
            evidence_manager=EvidenceManager.de_lista(evidencias),
            page_renders=page_renders,
            working_dir=resultado_ingestao.working_dir,
            original_path=caminho_original,
            tipo_declarado=tipo_declarado,
        )
        self.analysis_finished.emit(pacote)

    def purgar_apos_relatorio(self) -> None:
        """Gatilho de purga apos a emissao do relatorio (spec 12.3) -- sem confirmacao."""
        self._purgar_e_notificar()

    def _purgar_e_notificar(self) -> None:
        if self._working_dir is not None:
            purgar(self._working_dir)
            self._working_dir = None
        self.purge_completed.emit()
