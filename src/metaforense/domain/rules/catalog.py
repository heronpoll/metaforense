"""Registro do catálogo de regras (spec secao 9, estendido por DEC-10/DEC-11).

54 regras originais da especificacao + 21 regras das familias novas
(procedencia, coerencia interna, geometria/oclusao e tipografia forense),
introduzidas apos a homologacao mostrar que o modelo de eixo unico nao
alcancava documento forjado na origem.
"""

from __future__ import annotations

import dataclasses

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
from metaforense.domain.rules.explicacoes import POR_QUE_IMPORTA
from metaforense.domain.rules.spec import RuleSpec


def _com_explicacao(regras: tuple[RuleSpec, ...]) -> tuple[RuleSpec, ...]:
    """Liga cada regra ao texto que explica por que ela é um achado.

    Os textos vivem em `explicacoes.py` porque são o que o analista lê: revisar
    a linguagem do relatório é ler aquele arquivo inteiro, não caçar a frase
    dentro de dez módulos de regra.
    """
    return tuple(
        dataclasses.replace(r, por_que_importa=POR_QUE_IMPORTA[r.id])
        if r.id in POR_QUE_IMPORTA
        else r
        for r in regras
    )


CATALOGO_ORIGINAL: tuple[RuleSpec, ...] = _com_explicacao(
    meta.TODAS + structure.TODAS + fonts.TODAS + images.TODAS + signatures.TODAS + processing.TODAS
)

CATALOGO_NOVO: tuple[RuleSpec, ...] = _com_explicacao(
    provenance.TODAS + content.TODAS + geometry.TODAS + typography.TODAS
)

CATALOGO: tuple[RuleSpec, ...] = CATALOGO_ORIGINAL + CATALOGO_NOVO

assert len(CATALOGO_ORIGINAL) == 54, (
    f"esperava 54 regras da spec original, encontrei {len(CATALOGO_ORIGINAL)}"
)
assert len({r.id for r in CATALOGO}) == len(CATALOGO), "ids de regra duplicados no catalogo"
