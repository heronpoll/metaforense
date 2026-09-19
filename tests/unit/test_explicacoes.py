"""Toda regra do catálogo precisa explicar por que é um achado.

O relatório da homologação listava os achados e, para cada um, dizia *quando
aquilo é normal* -- nunca por que merecia atenção. Ler a lista inteira não
dizia nada sobre o documento. Estes testes garantem que nenhuma regra volte a
chegar ao relatório sem essa explicação, e que ela respeite a invariante 8.
"""

from __future__ import annotations

import pytest

from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.explicacoes import POR_QUE_IMPORTA

# Invariante 8: a conclusão sobre o documento é do analista humano.
_PALAVRAS_PROIBIDAS = (
    "falso",
    "falsa",
    "verdadeir",
    "fraudulent",
    "fraude",
    "autentic",
    "autêntic",
    "adulterad",
)

_TAMANHO_MINIMO = 80
"""Abaixo disso o texto é rótulo, não explicação."""


@pytest.mark.parametrize("regra", CATALOGO, ids=lambda r: r.id)
def test_toda_regra_explica_por_que_e_um_achado(regra) -> None:  # type: ignore[no-untyped-def]
    assert regra.por_que_importa, f"{regra.id} chegaria ao relatório sem explicação"
    assert len(regra.por_que_importa) >= _TAMANHO_MINIMO, (
        f"{regra.id}: explicação curta demais para ser útil ao analista"
    )


@pytest.mark.parametrize("regra", CATALOGO, ids=lambda r: r.id)
def test_explicacao_respeita_a_invariante_8(regra) -> None:  # type: ignore[no-untyped-def]
    baixo = regra.por_que_importa.lower()
    encontradas = [p for p in _PALAVRAS_PROIBIDAS if p in baixo]
    assert not encontradas, (
        f"{regra.id} usa termo de conclusão proibido pela invariante 8: {encontradas}"
    )


def test_nao_ha_texto_orfao() -> None:
    """Texto sobrando aponta regra renomeada ou removida sem limpar a explicação."""
    ids = {r.id for r in CATALOGO}
    orfaos = sorted(set(POR_QUE_IMPORTA) - ids)
    assert not orfaos, f"explicações sem regra correspondente: {orfaos}"


def test_explicacao_chega_ao_achado_em_qualquer_status() -> None:
    """O texto precisa sobreviver da regra até o Finding, que é o que o relatório lê.

    Vale tanto para a regra que dispara quanto para a que fica sem dado: o
    engine monta o `Finding` por dois caminhos distintos, e esquecer o campo
    em um deles deixaria metade do relatório sem explicação.
    """
    from metaforense.domain.model.mnd import (
        Fonts,
        Images,
        Metadata,
        NormalizedDocumentModel,
        Processing,
        Revisions,
        Signatures,
        Structure,
        Text,
    )
    from metaforense.domain.rules.engine import avaliar_catalogo

    indisponivel = NormalizedDocumentModel(
        metadata=Metadata(available=False, unavailable_reason="sem dado"),
        structure=Structure(available=False, unavailable_reason="sem dado"),
        revisions=Revisions(available=False, unavailable_reason="sem dado"),
        fonts=Fonts(available=False, unavailable_reason="sem dado"),
        images=Images(available=False, unavailable_reason="sem dado"),
        text=Text(available=False, unavailable_reason="sem dado"),
        signatures=Signatures(available=False, unavailable_reason="sem dado"),
        processing=Processing(available=False, unavailable_reason="sem dado"),
    )
    findings, _ = avaliar_catalogo(CATALOGO, indisponivel)

    por_id = {r.id: r.por_que_importa for r in CATALOGO}
    sem_texto = [f.rule_id for f in findings if f.por_que_importa != por_id[f.rule_id]]
    assert not sem_texto, f"achados que perderam a explicação no caminho: {sem_texto}"
