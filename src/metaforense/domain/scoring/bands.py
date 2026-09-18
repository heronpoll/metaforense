"""Faixas de classificacao e regras de sobreposicao (spec secao 10.5 e 10.6)."""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Finding, Severidade, StatusRegra
from metaforense.domain.model.score import FaixaClassificacao

_FAIXAS: tuple[tuple[int, int, FaixaClassificacao], ...] = (
    (85, 100, FaixaClassificacao.INTEGRIDADE_ELEVADA),
    (70, 84, FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES),
    (45, 69, FaixaClassificacao.INTEGRIDADE_MODERADA),
    (20, 44, FaixaClassificacao.INTEGRIDADE_REDUZIDA),
    (0, 19, FaixaClassificacao.INTEGRIDADE_CRITICA),
)


def faixa_do_score(score: int) -> FaixaClassificacao:
    for lo, hi, faixa in _FAIXAS:
        if lo <= score <= hi:
            return faixa
    return FaixaClassificacao.INTEGRIDADE_CRITICA


def tem_classe_a_critica(findings: tuple[Finding, ...]) -> bool:
    return any(
        f.status == StatusRegra.DISPARADA
        and f.evidence_class == ClasseEvidencia.A
        and f.severity == Severidade.CRITICA
        for f in findings
    )
