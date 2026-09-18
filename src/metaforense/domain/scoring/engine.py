"""Motor de score: orquestra clusters, mitigadores, tetos, soma, faixa e sobreposicoes.

Segue exatamente as 6 etapas do algoritmo (spec 10.2). Devolve o `ScoreResult`
com a trilha rastreavel e a lista de achados ja ajustada (penalty_applied e
severity refletindo cluster/mitigadores/tetos) -- e essa lista ajustada que a
UI e o relatorio devem exibir, nao a lista bruta do motor de regras.
"""

from __future__ import annotations

from metaforense.domain.model.coverage import Coverage
from metaforense.domain.model.finding import Finding, StatusRegra
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.model.score import FaixaClassificacao, ScoreResult, ScoreStep
from metaforense.domain.scoring.bands import faixa_do_score, tem_classe_a_critica
from metaforense.domain.scoring.caps import aplicar_tetos, tetos_atingidos
from metaforense.domain.scoring.clusters import aplicar_clusters
from metaforense.domain.scoring.mitigators import aplicar_todos_mitigadores


def _trilha_inicial(findings: tuple[Finding, ...]) -> list[ScoreStep]:
    trail: list[ScoreStep] = []
    for f in findings:
        if f.status == StatusRegra.DISPARADA:
            trail.append(
                ScoreStep(
                    etapa="achado",
                    descricao=f"{f.rule_id} {f.name}",
                    rule_id=f.rule_id,
                    delta=f.penalty_applied,
                )
            )
    return trail


def calcular_score(
    findings: tuple[Finding, ...],
    coverage: Coverage,
    mnd: NormalizedDocumentModel,
    *,
    documento_abriu: bool = True,
) -> tuple[ScoreResult, tuple[Finding, ...]]:
    """Calcula o Score de Integridade a partir dos achados (spec 10.2)."""
    if not documento_abriu:
        return (
            ScoreResult(score=None, classificacao=FaixaClassificacao.INCONCLUSIVA, trail=()),
            findings,
        )

    # ETAPA 1 -- clusters
    ajustados = aplicar_clusters(findings)

    # ETAPA 2 -- mitigadores
    ajustados = aplicar_todos_mitigadores(ajustados, mnd)

    # ETAPA 3 -- tetos por categoria
    tetos_atingidos_map = tetos_atingidos(ajustados)
    ajustados = aplicar_tetos(ajustados)

    # ETAPA 4 -- soma
    soma_penalidades = sum(
        abs(f.penalty_applied) for f in ajustados if f.status == StatusRegra.DISPARADA
    )
    score = max(0, min(100, 100 - soma_penalidades))

    # ETAPA 5 -- faixa
    classificacao = faixa_do_score(score)

    # ETAPA 6 -- sobreposicoes (precedencia sobre a faixa numerica)
    if coverage.is_inconclusive:
        classificacao = FaixaClassificacao.INCONCLUSIVA
    elif tem_classe_a_critica(ajustados):
        classificacao = FaixaClassificacao.INTEGRIDADE_CRITICA

    trail = _trilha_inicial(ajustados)
    trail.append(ScoreStep(etapa="soma", descricao=f"Score final: {score}", delta=score - 100))
    trail.append(
        ScoreStep(etapa="classificacao", descricao=f"Classificação: {classificacao.value}")
    )

    resultado = ScoreResult(
        score=score,
        classificacao=classificacao,
        trail=tuple(trail),
        tetos_atingidos=tetos_atingidos_map,
    )
    return resultado, ajustados
