"""Cobertura da analise (spec secao 7.4 e 10.1).

Eixo independente do Score de Integridade: mede quanto do escopo pretendido
foi executado, nao o que foi encontrado. Cobertura abaixo do limiar forca
"Analise inconclusiva" (spec 10.6), independentemente do score.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PESOS_DOMINIO: dict[str, int] = {
    "metadata": 20,
    "structure": 25,
    "revisions": 15,
    "fonts": 15,
    "images": 15,
    "signatures": 10,
}

LIMIAR_INCONCLUSIVA = 60


@dataclass(frozen=True)
class CoberturaDominio:
    weight: int
    covered: bool
    reason: str | None = None


@dataclass(frozen=True)
class Coverage:
    percent: int
    domains: dict[str, CoberturaDominio] = field(default_factory=dict)
    inconclusive_threshold: int = LIMIAR_INCONCLUSIVA

    @property
    def is_inconclusive(self) -> bool:
        return self.percent < self.inconclusive_threshold


def calcular_cobertura(domains: dict[str, CoberturaDominio]) -> Coverage:
    """Calcula o percentual de cobertura a partir do estado de cada dominio (spec 7.4)."""
    total_peso = sum(PESOS_DOMINIO.values())
    peso_coberto = sum(
        PESOS_DOMINIO[nome] for nome, dominio in domains.items() if dominio.covered
    )
    percent = round((peso_coberto / total_peso) * 100) if total_peso else 0
    return Coverage(percent=percent, domains=domains)
