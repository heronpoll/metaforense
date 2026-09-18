"""Vinculo entre achado e evidencia (spec 6.2 domain/evidence).

Estrutura simples de indexacao: a UI e o relatorio recebem `Finding.evidence_ref`
e usam este indice para encontrar o dado bruto correspondente, sem repetir a
logica de busca em cada tela.
"""

from __future__ import annotations

from dataclasses import dataclass

from metaforense.domain.model.finding import Evidence


@dataclass(frozen=True)
class EvidenceManager:
    """Indice imutavel de evidencias por id, construido uma vez por analise."""

    por_id: dict[str, Evidence]

    @classmethod
    def de_lista(cls, evidencias: tuple[Evidence, ...]) -> "EvidenceManager":
        return cls(por_id={e.id: e for e in evidencias})

    def buscar(self, evidence_ref: str | None) -> Evidence | None:
        if evidence_ref is None:
            return None
        return self.por_id.get(evidence_ref)
