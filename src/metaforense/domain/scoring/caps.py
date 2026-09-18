"""Tetos por categoria (spec secao 10.3 e 10.2 etapa 3).

Nota de implementacao (DECISOES.md DEC-06): a tabela da spec lista
"Revisões (conta dentro de Estrutura) | 45" como linha separada de
"Estrutura | 40", mas o exemplo de trilha rastreavel (spec 10.7) mostra a
penalidade de STRU-002 (regra do cluster "revisao") contabilizada dentro do
proprio teto de estrutura (40), nao de um teto de 45 a parte. Implementado
com um unico teto de categoria "structure" = 40, cobrindo tambem as regras
do cluster "revisao" -- e o que o exemplo demonstra.
"""

from __future__ import annotations

from dataclasses import replace

from metaforense.domain.model.finding import Finding, StatusRegra

TETOS: dict[str, int | None] = {
    "metadata": 30,
    "structure": 40,
    "fonts": 25,
    "images": 30,
    "processing": 15,
    "signatures": None,  # sem teto -- ruptura de integridade criptografica e decisiva
}


def aplicar_tetos(findings: tuple[Finding, ...]) -> tuple[Finding, ...]:
    """Aplica o teto de cada categoria proporcionalmente as regras que a compoem."""
    por_categoria: dict[str, list[Finding]] = {}
    for f in findings:
        if f.status == StatusRegra.DISPARADA and f.penalty_applied != 0:
            por_categoria.setdefault(f.category, []).append(f)

    fator_por_categoria: dict[str, float] = {}
    for categoria, membros in por_categoria.items():
        teto = TETOS.get(categoria)
        if teto is None:
            continue
        soma = sum(abs(f.penalty_applied) for f in membros)
        if soma > teto:
            fator_por_categoria[categoria] = teto / soma

    resultado: list[Finding] = []
    for f in findings:
        fator = fator_por_categoria.get(f.category)
        if fator is not None and f.status == StatusRegra.DISPARADA and f.penalty_applied != 0:
            novo_valor = -round(abs(f.penalty_applied) * fator)
            nota = f"teto de {f.category} aplicado (fator {fator:.2f})"
            resultado.append(replace(f, penalty_applied=novo_valor, nota_score=nota))
        else:
            resultado.append(f)
    return tuple(resultado)


def tetos_atingidos(findings: tuple[Finding, ...]) -> dict[str, bool]:
    """Para a trilha: quais categorias atingiram o teto (soma bruta, pos-cluster, > teto)."""
    somas: dict[str, int] = {}
    for f in findings:
        absorvida_por_cluster = f.nota_score is not None and "cluster" in f.nota_score
        if f.status == StatusRegra.DISPARADA and not absorvida_por_cluster:
            somas[f.category] = somas.get(f.category, 0) + abs(f.penalty_raw)
    return {
        categoria: (teto is not None and somas.get(categoria, 0) > teto)
        for categoria, teto in TETOS.items()
    }
