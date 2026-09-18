"""Mitigadores (spec secao 10.4 e 10.2 etapa 2).

Nao existem pontos positivos somando acima de 100 -- fatores favoraveis
reduzem penalidades especificas, nunca somam. Cada mitigador precisa do MND
(nao so dos findings) porque depende de sinais geometricos/de historico que
nao estao no Finding (ex.: `repeats_across_pages`, `xmp_history`).
"""

from __future__ import annotations

from dataclasses import replace

from metaforense.domain.model.finding import Finding, Severidade, StatusRegra
from metaforense.domain.model.mnd import NormalizedDocumentModel


def _achado(findings: tuple[Finding, ...], rule_id: str) -> Finding | None:
    return next((f for f in findings if f.rule_id == rule_id), None)


def aplicar_mit01(findings: tuple[Finding, ...]) -> tuple[Finding, ...]:
    """MIT-01: SIG-002 ativa neutraliza penalidades do cluster 'revisao'."""
    sig002 = _achado(findings, "SIG-002")
    if sig002 is None or sig002.status != StatusRegra.DISPARADA:
        return findings
    resultado: list[Finding] = []
    for f in findings:
        if f.cluster == "revisao" and f.status == StatusRegra.DISPARADA and f.penalty_applied != 0:
            resultado.append(
                replace(f, penalty_applied=0, nota_score="neutralizada por MIT-01 (SIG-002 ativa)")
            )
        else:
            resultado.append(f)
    return tuple(resultado)


def aplicar_mit02(
    findings: tuple[Finding, ...], mnd: NormalizedDocumentModel
) -> tuple[Finding, ...]:
    """MIT-02: Producer institucional converte PROC-003 de Media para Informativa."""
    if not mnd.processing.producer_institucional:
        return findings
    resultado: list[Finding] = []
    for f in findings:
        if f.rule_id == "PROC-003" and f.status == StatusRegra.DISPARADA:
            resultado.append(
                replace(
                    f,
                    severity=Severidade.INFORMATIVA,
                    penalty_applied=0,
                    nota_score="rebaixada para Informativa por MIT-02 (producer institucional)",
                )
            )
        else:
            resultado.append(f)
    return tuple(resultado)


def aplicar_mit03(
    findings: tuple[Finding, ...], mnd: NormalizedDocumentModel
) -> tuple[Finding, ...]:
    """MIT-03: IMG-005 com imagem repetida em todas as paginas rebaixa Alta -> Baixa."""
    indices = mnd.images.overlaps_text
    if not indices:
        return findings
    itens = mnd.images.items
    todas_repetem = all(
        itens[i].repeats_across_pages for i in indices if 0 <= i < len(itens)
    )
    if not todas_repetem:
        return findings
    resultado: list[Finding] = []
    for f in findings:
        if f.rule_id == "IMG-005" and f.status == StatusRegra.DISPARADA:
            resultado.append(
                replace(
                    f,
                    severity=Severidade.BAIXA,
                    penalty_applied=-5,
                    nota_score="rebaixada para Baixa por MIT-03 (padrão de marca d'água)",
                )
            )
        else:
            resultado.append(f)
    return tuple(resultado)


def aplicar_mit04(
    findings: tuple[Finding, ...], mnd: NormalizedDocumentModel
) -> tuple[Finding, ...]:
    """MIT-04: FONT-003 com multiplos Producers no historico XMP rebaixa Media -> Baixa."""
    softwares = {e.software for e in mnd.metadata.xmp_history if e.software}
    if len(softwares) < 2:
        return findings
    resultado: list[Finding] = []
    for f in findings:
        if f.rule_id == "FONT-003" and f.status == StatusRegra.DISPARADA:
            resultado.append(
                replace(
                    f,
                    severity=Severidade.BAIXA,
                    penalty_applied=-5,
                    nota_score="rebaixada para Baixa por MIT-04 (padrão de merge no histórico XMP)",
                )
            )
        else:
            resultado.append(f)
    return tuple(resultado)


def aplicar_todos_mitigadores(
    findings: tuple[Finding, ...], mnd: NormalizedDocumentModel
) -> tuple[Finding, ...]:
    findings = aplicar_mit01(findings)
    findings = aplicar_mit02(findings, mnd)
    findings = aplicar_mit03(findings, mnd)
    findings = aplicar_mit04(findings, mnd)
    return findings
