"""Motor de regras: resolve `requires`, avalia `condition`, produz Finding + Evidence.

Contrato de execucao (spec 8.1): se qualquer dominio de `requires` esta
indisponivel no MND, a regra retorna NAO_AVALIADA sem executar `condition`.
Isso e o que alimenta o eixo de cobertura sem codigo especial por regra
(invariante 6: dado ausente nunca vira aprovacao).
"""

from __future__ import annotations

from metaforense.domain.model.coverage import PESOS_DOMINIO, CoberturaDominio, Coverage
from metaforense.domain.model.document_type import TipoDocumento
from metaforense.domain.model.finding import Evidence, Finding, StatusRegra
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import RuleSpec


def _dominio_disponivel(mnd: NormalizedDocumentModel, nome_dominio: str) -> bool:
    dominio = getattr(mnd, nome_dominio, None)
    if dominio is None:
        return False
    return bool(getattr(dominio, "available", False))


def _mensagem_com_paginas(mensagem: str, paginas: tuple[int, ...]) -> str:
    """Substitui o marcador {pagina} pela(s) pagina(s) concretas do achado.

    Sem paginas identificadas, remove o marcador em vez de deixar "{pagina}"
    visivel ao analista (spec 4.10: nada de jargao ou marcador na T3/T4).
    """
    if "{pagina}" not in mensagem:
        return mensagem
    if not paginas:
        return mensagem.replace("Página {pagina} ", "A página ").replace("{pagina}", "afetada")
    if len(paginas) == 1:
        return mensagem.replace("{pagina}", str(paginas[0]))
    lista = ", ".join(str(p) for p in paginas[:-1]) + f" e {paginas[-1]}"
    return mensagem.replace("Página {pagina}", f"Páginas {lista}").replace("{pagina}", lista)


def _finding_sem_disparo(
    rule: RuleSpec, status: StatusRegra
) -> Finding:
    return Finding(
        rule_id=rule.id,
        name=rule.name,
        category=rule.category,
        severity=rule.severity,
        evidence_class=rule.evidence_class,
        status=status,
        penalty_raw=0,
        penalty_applied=0,
        cluster=rule.cluster,
        pages=(),
        message_user=rule.message_user,
        message_detail=rule.message_technical,
        false_positives=rule.false_positives,
        por_que_importa=rule.por_que_importa,
        evidence_ref=None,
    )


def avaliar_regra(rule: RuleSpec, mnd: NormalizedDocumentModel) -> tuple[Finding, Evidence | None]:
    """Avalia uma unica regra contra o MND, devolvendo o achado e, se disparou, a evidencia."""
    requisitos_ausentes = [d for d in rule.requires if not _dominio_disponivel(mnd, d)]

    if requisitos_ausentes:
        return _finding_sem_disparo(rule, StatusRegra.NAO_AVALIADA), None

    if rule.requer_tipo_declarado and mnd.tipo_declarado == TipoDocumento.NAO_DECLARADO:
        return _finding_sem_disparo(rule, StatusRegra.NAO_AVALIADA), None

    if rule.requer_capacidade is not None:
        dominio_nome, atributo = rule.requer_capacidade
        dominio = getattr(mnd, dominio_nome, None)
        if dominio is None or not getattr(dominio, atributo, False):
            return _finding_sem_disparo(rule, StatusRegra.NAO_AVALIADA), None

    if not rule.condition(mnd):
        return _finding_sem_disparo(rule, StatusRegra.NAO_DISPARADA), None

    severidade, penalidade = (
        rule.severidade_dinamica(mnd)
        if rule.severidade_dinamica is not None
        else (rule.severity, rule.penalty)
    )

    spec_evidencia = rule.evidence(mnd)
    evidence_ref = f"ev-{rule.id}"
    evidence = Evidence(
        id=evidence_ref,
        kind=spec_evidencia.kind,
        pages=spec_evidencia.pages,
        highlight_regions=spec_evidencia.highlight_regions,
        raw=spec_evidencia.raw,
    )
    finding = Finding(
        rule_id=rule.id,
        name=rule.name,
        category=rule.category,
        severity=severidade,
        evidence_class=rule.evidence_class,
        status=StatusRegra.DISPARADA,
        penalty_raw=penalidade,
        penalty_applied=penalidade,
        cluster=rule.cluster,
        pages=spec_evidencia.pages,
        message_user=_mensagem_com_paginas(rule.message_user, spec_evidencia.pages),
        message_detail=rule.message_technical,
        false_positives=rule.false_positives,
        por_que_importa=rule.por_que_importa,
        evidence_ref=evidence_ref,
    )
    return finding, evidence


def avaliar_catalogo(
    rules: tuple[RuleSpec, ...], mnd: NormalizedDocumentModel
) -> tuple[tuple[Finding, ...], tuple[Evidence, ...]]:
    """Avalia todas as regras do catalogo contra o MND."""
    findings: list[Finding] = []
    evidencias: list[Evidence] = []
    for rule in rules:
        finding, evidencia = avaliar_regra(rule, mnd)
        findings.append(finding)
        if evidencia is not None:
            evidencias.append(evidencia)
    return tuple(findings), tuple(evidencias)


def calcular_cobertura(mnd: NormalizedDocumentModel) -> Coverage:
    """Calcula a Cobertura da Analise a partir da disponibilidade de cada dominio do MND.

    Criterio por dominio e a propria disponibilidade que o normalizador
    (infra, com I/O) ja resolveu ao montar o MND (spec 7.4).
    """
    domains: dict[str, CoberturaDominio] = {}
    for nome in PESOS_DOMINIO:
        dominio = getattr(mnd, nome)
        domains[nome] = CoberturaDominio(
            weight=PESOS_DOMINIO[nome],
            covered=bool(dominio.available),
            reason=dominio.unavailable_reason if not dominio.available else None,
        )
    total_peso = sum(PESOS_DOMINIO.values())
    peso_coberto = sum(d.weight for d in domains.values() if d.covered)
    percent = round((peso_coberto / total_peso) * 100) if total_peso else 0
    return Coverage(percent=percent, domains=domains)
