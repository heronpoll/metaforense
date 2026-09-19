"""Achado e evidencia (spec secoes 7.5, 7.6, 8.2).

`Finding` e o resultado de avaliar uma `RuleSpec` contra o MND. `Evidence` e
o vinculo entre o achado e o dado bruto que o originou -- toda evidencia tem
que ser rastreavel ate um dado do MND (principio 3 da spec, secao 3).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severidade(str, Enum):
    INFORMATIVA = "informativa"
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class ClasseEvidencia(str, Enum):
    A = "A"  # alteracao verificavel
    B = "B"  # inconsistencia interna
    C = "C"  # caracteristica tecnica


class StatusRegra(str, Enum):
    DISPARADA = "DISPARADA"
    NAO_DISPARADA = "NAO_DISPARADA"
    NAO_AVALIADA = "NAO_AVALIADA"


class TipoEvidencia(str, Enum):
    REVISION_COMPARISON = "revision_comparison"
    PAGE_HIGHLIGHT = "page_highlight"
    METADATA_DIFF = "metadata_diff"
    FONT_TABLE = "font_table"
    IMAGE_OVERLAY = "image_overlay"
    SIGNATURE_REPORT = "signature_report"
    RAW_TEXT = "raw_text"


@dataclass(frozen=True)
class Evidence:
    """Vinculo entre um achado e o dado bruto que o originou (spec 7.6)."""

    id: str
    kind: TipoEvidencia
    pages: tuple[int, ...] = ()
    renders: dict[str, str] = field(default_factory=dict)
    highlight_regions: tuple[tuple[float, float, float, float], ...] = ()
    raw: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Finding:
    """Resultado de avaliar uma regra do catalogo contra o MND (spec 7.5)."""

    rule_id: str
    name: str
    category: str
    severity: Severidade
    evidence_class: ClasseEvidencia
    status: StatusRegra
    penalty_raw: int
    penalty_applied: int
    cluster: str | None
    pages: tuple[int, ...]
    message_user: str
    message_detail: str
    false_positives: str
    por_que_importa: str = ""
    """Por que isto e um achado -- o que ele levanta sobre o documento.

    Vem da regra que o produziu; e o texto que o relatorio apresenta ao
    analista junto do achado.
    """

    evidence_ref: str | None = None
    nota_score: str | None = None
    """Anotacao da trilha de score (ex.: "absorvida pelo cluster X") -- spec 8.3."""
