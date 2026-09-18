"""Clusters de regras correlacionadas (spec secao 8.3 e 10.2 etapa 1).

Dentro do cluster aplica-se a maior penalidade, nao a soma. As regras
absorvidas ficam com `penalty_applied = 0` e uma nota explicando o motivo
(spec: "absorvida pelo cluster X").
"""

from __future__ import annotations

from dataclasses import replace

from metaforense.domain.model.finding import Finding, StatusRegra

CLUSTERS: dict[str, tuple[str, ...]] = {
    "save-unico": ("META-001", "META-003", "META-013"),
    "edicao-pdf": ("META-005", "META-006", "PROC-003"),
    "revisao": ("STRU-001", "STRU-002", "STRU-005", "STRU-013"),
    "insercao-texto": ("FONT-001", "FONT-003"),
    "ocultacao": ("IMG-005", "IMG-008"),
}


def aplicar_clusters(findings: tuple[Finding, ...]) -> tuple[Finding, ...]:
    """Aplica a regra de cluster: dentro de cada cluster, so a maior penalidade conta."""
    por_cluster: dict[str, list[Finding]] = {}
    for f in findings:
        if f.cluster is not None and f.status == StatusRegra.DISPARADA and f.penalty_applied != 0:
            por_cluster.setdefault(f.cluster, []).append(f)

    vencedora_por_cluster: dict[str, str] = {}
    for cluster, membros in por_cluster.items():
        if len(membros) > 1:
            vencedora = max(membros, key=lambda f: abs(f.penalty_applied))
            vencedora_por_cluster[cluster] = vencedora.rule_id

    resultado: list[Finding] = []
    for f in findings:
        eh_perdedora = (
            f.cluster is not None
            and f.cluster in vencedora_por_cluster
            and f.status == StatusRegra.DISPARADA
            and f.rule_id != vencedora_por_cluster[f.cluster]
        )
        if eh_perdedora:
            resultado.append(
                replace(f, penalty_applied=0, nota_score=f'absorvida pelo cluster "{f.cluster}"')
            )
        else:
            resultado.append(f)
    return tuple(resultado)
