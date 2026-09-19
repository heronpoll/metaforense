"""Motor de score em três eixos (spec 10.2, reformulado por DEC-10).

Mantém as seis etapas do algoritmo original -- clusters, mitigadores, tetos,
soma, faixa, sobreposições -- mas as aplica **por eixo**, e a classificação
final passa a ser a do pior eixo avaliado, nunca uma média.

Devolve também a lista de achados já ajustada (penalty_applied e severity
refletindo cluster/mitigadores/tetos); é essa lista que a UI e o relatório
devem exibir, não a lista bruta do motor de regras.
"""

from __future__ import annotations

from dataclasses import replace

from metaforense.domain.model.coverage import Coverage
from metaforense.domain.model.finding import (
    ClasseEvidencia,
    Finding,
    Severidade,
    StatusRegra,
)
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.model.score import (
    EixoAnalise,
    FaixaClassificacao,
    ResultadoEixo,
    ScoreResult,
    ScoreStep,
)
from metaforense.domain.scoring.axes import calcular_eixo, eixo_da_categoria, pior_eixo
from metaforense.domain.scoring.caps import aplicar_tetos, tetos_atingidos
from metaforense.domain.scoring.clusters import aplicar_clusters
from metaforense.domain.scoring.mitigators import aplicar_todos_mitigadores

_EIXOS = (EixoAnalise.INTEGRIDADE, EixoAnalise.PROCEDENCIA, EixoAnalise.COERENCIA)


def _trilha(findings: tuple[Finding, ...]) -> list[ScoreStep]:
    passos: list[ScoreStep] = []
    for f in findings:
        if f.status == StatusRegra.DISPARADA:
            passos.append(
                ScoreStep(
                    etapa="achado",
                    descricao=f"{f.rule_id} {f.name}",
                    rule_id=f.rule_id,
                    delta=f.penalty_applied,
                    eixo=eixo_da_categoria(f.category),
                )
            )
    return passos


def _tem_classe_a_critica_no_eixo(
    findings: tuple[Finding, ...], eixo: EixoAnalise
) -> bool:
    return any(
        f.status == StatusRegra.DISPARADA
        and f.evidence_class == ClasseEvidencia.A
        and f.severity == Severidade.CRITICA
        and eixo_da_categoria(f.category) == eixo
        for f in findings
    )


def calcular_score(
    findings: tuple[Finding, ...],
    coverage: Coverage,
    mnd: NormalizedDocumentModel,
    *,
    documento_abriu: bool = True,
) -> tuple[ScoreResult, tuple[Finding, ...]]:
    """Calcula o resultado da análise nos três eixos (spec 10.2, DEC-10)."""
    if not documento_abriu:
        return (
            ScoreResult(
                score=None,
                classificacao=FaixaClassificacao.INCONCLUSIVA,
                eixo_determinante=None,
            ),
            findings,
        )

    # ETAPA 1 -- clusters
    ajustados = aplicar_clusters(findings)

    # ETAPA 2 -- mitigadores
    ajustados = aplicar_todos_mitigadores(ajustados, mnd)

    # ETAPA 3 -- tetos por categoria
    tetos_map = tetos_atingidos(ajustados)
    ajustados = aplicar_tetos(ajustados)

    # ETAPA 4 e 5 -- soma e faixa, por eixo
    eixos = tuple(calcular_eixo(eixo, ajustados) for eixo in _EIXOS)

    # ETAPA 6 -- sobreposições
    # Classe A de severidade crítica rebaixa o próprio eixo para crítico.
    eixos_ajustados: list[ResultadoEixo] = []
    for eixo_resultado in eixos:
        if eixo_resultado.avaliado and _tem_classe_a_critica_no_eixo(
            ajustados, eixo_resultado.eixo
        ):
            eixo_resultado = replace(
                eixo_resultado, faixa=FaixaClassificacao.INTEGRIDADE_CRITICA
            )
        eixos_ajustados.append(eixo_resultado)
    eixos = tuple(eixos_ajustados)

    determinante = pior_eixo(eixos)

    if coverage.is_inconclusive:
        classificacao = FaixaClassificacao.INCONCLUSIVA
        eixo_determinante = None
    elif determinante is None:
        classificacao = FaixaClassificacao.INCONCLUSIVA
        eixo_determinante = None
    else:
        classificacao = determinante.faixa
        eixo_determinante = determinante.eixo

    integridade = next(e for e in eixos if e.eixo == EixoAnalise.INTEGRIDADE)

    passos = _trilha(ajustados)
    passos.append(
        ScoreStep(
            etapa="classificacao",
            descricao=(
                f"Classificação pelo pior eixo avaliado: "
                f"{eixo_determinante.value if eixo_determinante else 'nenhum'}"
            ),
        )
    )

    resultado = ScoreResult(
        score=integridade.score,
        classificacao=classificacao,
        eixos=eixos,
        eixo_determinante=eixo_determinante,
        trail=tuple(passos),
        tetos_atingidos=tetos_map,
    )
    return resultado, ajustados
