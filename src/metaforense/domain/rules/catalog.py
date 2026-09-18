"""Registro das 54 regras do catalogo (spec secao 9)."""

from __future__ import annotations

from metaforense.domain.rules import fonts, images, meta, processing, signatures, structure
from metaforense.domain.rules.spec import RuleSpec

CATALOGO: tuple[RuleSpec, ...] = (
    meta.TODAS + structure.TODAS + fonts.TODAS + images.TODAS + signatures.TODAS + processing.TODAS
)

assert len(CATALOGO) == 54, f"esperava 54 regras no catalogo, encontrei {len(CATALOGO)}"
assert len({r.id for r in CATALOGO}) == len(CATALOGO), "ids de regra duplicados no catalogo"
