"""Tipografia forense -- domínio `tipografia` (FONT_001).

Sinais tipográficos que não se veem a olho nu: corpos de fonte com variação
fracionária (marca de texto dimensionado à mão), colisão de prefixo de
subset entre programas de fonte divergentes, e estratégia inconsistente de
incorporação.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import pdfplumber
import pikepdf

from metaforense.domain.model.mnd import ColisaoSubsetTag, Tipografia
from metaforense.infra.forensics import _pdfobj as pdfobj

_RE_SUBSET = re.compile(r"^([A-Z]{6})\+(.+)$")

_CORPOS_CANONICOS = {
    6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 12.0,
    13.0, 14.0, 16.0, 18.0, 20.0, 24.0, 28.0, 32.0, 36.0, 48.0,
}


def _corpos_utilizados(caminho: Path) -> tuple[float, ...]:
    corpos: set[float] = set()
    try:
        with pdfplumber.open(caminho) as pdf:
            for pagina in pdf.pages:
                for caractere in pagina.chars:
                    tamanho = caractere.get("size")
                    if tamanho is not None:
                        corpos.add(round(float(tamanho), 2))
    except Exception:  # noqa: BLE001 -- pdfplumber levanta tipos variados
        return ()
    return tuple(sorted(corpos))


def _assinatura_do_programa(descritor: Any) -> str:
    """Resumo do programa de fonte, para comparar dois usos do mesmo prefixo."""
    if descritor is None:
        return "sem-descritor"
    partes: list[str] = []
    for chave in ("/FontFile", "/FontFile2", "/FontFile3"):
        arquivo = pdfobj.valor(descritor, chave)
        if arquivo is not None:
            try:
                partes.append(f"{chave}:{len(bytes(arquivo.read_raw_bytes()))}")
            except (pikepdf.PdfError, AttributeError, TypeError):
                partes.append(f"{chave}:presente")
    for chave in ("/Flags", "/ItalicAngle", "/StemV", "/CapHeight"):
        conteudo = pdfobj.valor(descritor, chave)
        if conteudo is not None:
            partes.append(f"{chave}={conteudo}")
    return "|".join(partes) if partes else "sem-programa"


def _colisoes_subset(caminho: Path) -> tuple[tuple[ColisaoSubsetTag, ...], tuple[str, ...]]:
    """Detecta FONT_001 e fontes sem ToUnicode."""
    por_tag: dict[str, list[tuple[str, str]]] = defaultdict(list)
    sem_tounicode: list[str] = []

    try:
        with pikepdf.open(caminho) as pdf:
            vistos: set[str] = set()
            for pagina in pdf.pages:
                recursos = pdfobj.valor(pagina.obj, "/Resources")
                if recursos is None:
                    continue
                fontes = pdfobj.valor(recursos, "/Font")
                if fontes is None:
                    continue
                for fonte in pdfobj.valores(fontes):
                    base = pdfobj.valor(fonte, "/BaseFont")
                    if base is None:
                        continue
                    nome = str(base).lstrip("/")
                    if nome in vistos:
                        continue
                    vistos.add(nome)

                    if not pdfobj.contem(fonte, "/ToUnicode"):
                        sem_tounicode.append(nome)

                    correspondencia = _RE_SUBSET.match(nome)
                    if correspondencia is None:
                        continue
                    tag = correspondencia.group(1)
                    descritor = pdfobj.valor(fonte, "/FontDescriptor")
                    if descritor is None:
                        descendentes = pdfobj.valor(fonte, "/DescendantFonts")
                        if descendentes is not None and len(descendentes) > 0:
                            descritor = pdfobj.valor(descendentes[0], "/FontDescriptor")
                    por_tag[tag].append((nome, _assinatura_do_programa(descritor)))
    except (pikepdf.PdfError, OSError, AttributeError, TypeError):
        return (), ()

    colisoes: list[ColisaoSubsetTag] = []
    for tag, usos in por_tag.items():
        assinaturas = {assinatura for _, assinatura in usos}
        if len(assinaturas) > 1:
            colisoes.append(
                ColisaoSubsetTag(
                    subset_tag=tag,
                    nomes=tuple(nome for nome, _ in usos),
                    motivo_divergencia=(
                        f"{len(assinaturas)} programas de fonte distintos sob o mesmo prefixo"
                    ),
                )
            )
    return tuple(colisoes), tuple(sem_tounicode)


def construir_tipografia(caminho: Path) -> Tipografia:
    """Monta o domínio `tipografia` do MND."""
    corpos = _corpos_utilizados(caminho)
    if not corpos:
        return Tipografia(
            available=False,
            unavailable_reason="não foi possível ler as métricas de texto do documento",
        )

    nao_canonicos = tuple(c for c in corpos if c not in _CORPOS_CANONICOS)
    colisoes, sem_tounicode = _colisoes_subset(caminho)

    return Tipografia(
        available=True,
        corpos_utilizados=corpos,
        corpos_nao_canonicos=nao_canonicos,
        colisoes_subset_tag=colisoes,
        fontes_sem_tounicode=sem_tounicode,
    )
