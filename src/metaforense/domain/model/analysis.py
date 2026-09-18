"""Estrutura raiz do resultado de uma analise (spec secao 7.1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from metaforense.domain.model.coverage import Coverage
from metaforense.domain.model.finding import Finding
from metaforense.domain.model.identity import DocumentIdentity
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.model.score import ScoreResult


class ToolStatus(str, Enum):
    OK = "OK"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    UNSUPPORTED = "UNSUPPORTED"


@dataclass(frozen=True)
class ToolRun:
    """Registro de execucao de uma ferramenta, para exibicao em T6 (spec 6.3.1)."""

    tool: str
    version: str | None
    status: ToolStatus
    duration_ms: int
    detail: str | None = None


@dataclass(frozen=True)
class Annotation:
    """Anotacao do analista -- unico lugar onde termos como 'falso'/'autêntico' podem aparecer."""

    finding_rule_id: str | None
    texto: str
    marcado_falso_positivo: bool = False


@dataclass(frozen=True)
class AnalysisResult:
    """Resultado completo de uma analise (spec 7.1) -- o que a UI e o relatorio consomem."""

    document: DocumentIdentity
    mnd: NormalizedDocumentModel
    coverage: Coverage
    findings: tuple[Finding, ...]
    score: ScoreResult
    tools: tuple[ToolRun, ...]
    annotations: tuple[Annotation, ...] = field(default_factory=tuple)
    generated_at: datetime = field(default_factory=datetime.now)
    app_version: str = "0.1.0"
