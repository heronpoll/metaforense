"""Oclusão e geometria -- domínio `geometria` (TEXT_001).

Detecta conteúdo desenhado por cima de texto preexistente. É a forma mais
comum de adulteração amadora, e deixa o original intacto no arquivo: quem
cobre um valor com outro texto, com um retângulo opaco ou com uma imagem
não remove o que estava embaixo -- apenas o esconde da vista.

No documento da homologação isso aparece como a palavra "Cliente" do
formulário original coberta pelo texto "Identificação para debito", ambos
ocupando as mesmas coordenadas. A extração de texto devolve os dois
intercalados; a comparação de caixas delimitadoras os separa e recupera o
que estava por baixo.

**O que esta análise mede e o que não mede.** Texto sobre texto é medido: a
sobreposição de caixas de duas palavras distintas é inequívoca. Cobertura por
forma opaca (a variante clássica de TEXT_001) **não** é medida, porque exige
saber a ordem de desenho -- e sem ela um realce de texto comum é idêntico a
um remendo. Ver `Geometria.oclusao_por_forma_avaliavel`: a regra GEO-002 sai
como NAO_AVALIADA, não como ausente.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pdfplumber

from metaforense.domain.model.mnd import Geometria, Oclusao, TextoForaDaCaixa

BBox = tuple[float, float, float, float]

_FRACAO_MINIMA_SOBREPOSICAO = 0.45
"""Abaixo disso é encosto de caixas, não cobertura."""

_TRANSBORDO_MINIMO_PT = 2.0
"""Transbordo menor que isso é folga de renderização, não texto fora da caixa."""


def _area(bbox: BBox) -> float:
    return max(0.0, bbox[2] - bbox[0]) * max(0.0, bbox[3] - bbox[1])


def _fracao_coberta(alvo: BBox, cobertura: BBox) -> float:
    x0 = max(alvo[0], cobertura[0])
    y0 = max(alvo[1], cobertura[1])
    x1 = min(alvo[2], cobertura[2])
    y1 = min(alvo[3], cobertura[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    area_alvo = _area(alvo)
    if area_alvo <= 0:
        return 0.0
    return ((x1 - x0) * (y1 - y0)) / area_alvo


def _bbox_palavra(palavra: dict[str, Any]) -> BBox:
    return (
        float(palavra["x0"]),
        float(palavra["top"]),
        float(palavra["x1"]),
        float(palavra["bottom"]),
    )


def _bbox_forma(forma: dict[str, Any]) -> BBox:
    return (
        float(forma["x0"]),
        float(forma["top"]),
        float(forma["x1"]),
        float(forma["bottom"]),
    )


def _detectar_texto_sobre_texto(
    palavras: list[dict[str, Any]], numero_pagina: int
) -> list[Oclusao]:
    """Palavras distintas ocupando as mesmas coordenadas.

    A ordem no fluxo de conteúdo define quem está por baixo: o que foi
    desenhado antes fica coberto pelo que veio depois.
    """
    achados: list[Oclusao] = []
    total = len(palavras)
    for i in range(total):
        baixo = palavras[i]
        bbox_baixo = _bbox_palavra(baixo)
        for j in range(i + 1, total):
            cima = palavras[j]
            bbox_cima = _bbox_palavra(cima)

            if bbox_cima[0] > bbox_baixo[2] or bbox_cima[2] < bbox_baixo[0]:
                continue

            fracao = _fracao_coberta(bbox_baixo, bbox_cima)
            if fracao < _FRACAO_MINIMA_SOBREPOSICAO:
                continue
            if baixo.get("text", "").strip() == cima.get("text", "").strip():
                continue

            achados.append(
                Oclusao(
                    pagina=numero_pagina,
                    tipo="texto_sobre_texto",
                    texto_ocultado=str(baixo.get("text", "")).strip(),
                    texto_sobreposto=str(cima.get("text", "")).strip(),
                    bbox=bbox_baixo,
                    fracao_coberta=fracao,
                )
            )
            break
    return achados


def _detectar_texto_fora_da_caixa(
    palavras: list[dict[str, Any]], formas: list[dict[str, Any]], numero_pagina: int
) -> list[TextoForaDaCaixa]:
    """Texto que começa dentro de um campo e termina fora dele."""
    achados: list[TextoForaDaCaixa] = []
    caixas = [
        _bbox_forma(f)
        for f in formas
        if abs(float(f.get("x1", 0)) - float(f.get("x0", 0))) > 20
        and abs(float(f.get("bottom", 0)) - float(f.get("top", 0))) > 8
    ]
    for palavra in palavras:
        bbox_texto = _bbox_palavra(palavra)
        for caixa in caixas:
            comeca_dentro = caixa[0] <= bbox_texto[0] <= caixa[2] and (
                caixa[1] <= bbox_texto[1] <= caixa[3]
            )
            if not comeca_dentro:
                continue
            transbordo = bbox_texto[2] - caixa[2]
            if transbordo > _TRANSBORDO_MINIMO_PT:
                achados.append(
                    TextoForaDaCaixa(
                        pagina=numero_pagina,
                        texto=str(palavra.get("text", "")).strip(),
                        bbox_texto=bbox_texto,
                        bbox_caixa=caixa,
                        transbordo_pt=transbordo,
                    )
                )
            break
    return achados


def construir_geometria(caminho: Path) -> Geometria:
    """Monta o domínio `geometria` do MND."""
    oclusoes: list[Oclusao] = []
    fora_da_caixa: list[TextoForaDaCaixa] = []

    try:
        with pdfplumber.open(caminho) as pdf:
            for numero, pagina in enumerate(pdf.pages, start=1):
                palavras = pagina.extract_words(use_text_flow=True, keep_blank_chars=False)
                formas = list(pagina.rects) + list(pagina.curves)

                oclusoes.extend(_detectar_texto_sobre_texto(palavras, numero))
                fora_da_caixa.extend(
                    _detectar_texto_fora_da_caixa(palavras, formas, numero)
                )
    except Exception as exc:  # noqa: BLE001 -- pdfplumber levanta tipos variados
        return Geometria(available=False, unavailable_reason=f"análise geométrica falhou: {exc}")

    return Geometria(
        available=True,
        oclusoes=tuple(oclusoes[:50]),
        texto_fora_da_caixa=tuple(fora_da_caixa[:50]),
        # Enquanto a ordem de desenho não for extraída, a cobertura por forma
        # opaca não é medida -- ver Geometria.oclusao_por_forma_avaliavel.
        oclusao_por_forma_avaliavel=False,
    )
