"""Resultado e trilha do Score de Integridade (spec secoes 7, 10.2, 10.7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class FaixaClassificacao(str, Enum):
    """Faixas de classificacao (spec 10.5). INCONCLUSIVA vem so por sobreposicao (10.6)."""

    INTEGRIDADE_ELEVADA = "integridade_elevada"
    INTEGRIDADE_ELEVADA_COM_OBSERVACOES = "integridade_elevada_com_observacoes"
    INTEGRIDADE_MODERADA = "integridade_moderada"
    INTEGRIDADE_REDUZIDA = "integridade_reduzida"
    INTEGRIDADE_CRITICA = "integridade_critica"
    INCONCLUSIVA = "inconclusiva"


TEXTO_FAIXA: dict[FaixaClassificacao, str] = {
    FaixaClassificacao.INTEGRIDADE_ELEVADA: "Integridade elevada",
    FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES: "Integridade elevada com observações",
    FaixaClassificacao.INTEGRIDADE_MODERADA: "Integridade moderada — atenção",
    FaixaClassificacao.INTEGRIDADE_REDUZIDA: "Integridade reduzida — anomalias relevantes",
    FaixaClassificacao.INTEGRIDADE_CRITICA: "Integridade crítica",
    FaixaClassificacao.INCONCLUSIVA: "Análise inconclusiva",
}


@dataclass(frozen=True)
class ScoreStep:
    """Um passo da trilha rastreavel do score (spec 10.7)."""

    etapa: str
    descricao: str
    rule_id: str | None = None
    delta: int = 0


@dataclass(frozen=True)
class ScoreResult:
    """Resultado do motor de score, com a trilha completa (spec 10.2)."""

    score: int | None
    classificacao: FaixaClassificacao
    trail: tuple[ScoreStep, ...] = field(default_factory=tuple)
    tetos_atingidos: dict[str, bool] = field(default_factory=dict)
