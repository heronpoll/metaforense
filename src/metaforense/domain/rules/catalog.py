"""Registro do catálogo de regras (spec secao 9, estendido por DEC-10/DEC-11).

54 regras originais da especificacao + 21 regras das familias novas
(procedencia, coerencia interna, geometria/oclusao e tipografia forense),
introduzidas apos a homologacao mostrar que o modelo de eixo unico nao
alcancava documento forjado na origem.
"""

from __future__ import annotations

from metaforense.domain.rules import (
    content,
    fonts,
    geometry,
    images,
    meta,
    processing,
    provenance,
    signatures,
    structure,
    typography,
)
from metaforense.domain.rules.spec import RuleSpec

CATALOGO_ORIGINAL: tuple[RuleSpec, ...] = (
    meta.TODAS + structure.TODAS + fonts.TODAS + images.TODAS + signatures.TODAS + processing.TODAS
)

CATALOGO_NOVO: tuple[RuleSpec, ...] = (
    provenance.TODAS + content.TODAS + geometry.TODAS + typography.TODAS
)

CATALOGO: tuple[RuleSpec, ...] = CATALOGO_ORIGINAL + CATALOGO_NOVO

assert len(CATALOGO_ORIGINAL) == 54, (
    f"esperava 54 regras da spec original, encontrei {len(CATALOGO_ORIGINAL)}"
)
assert len({r.id for r in CATALOGO}) == len(CATALOGO), "ids de regra duplicados no catalogo"
