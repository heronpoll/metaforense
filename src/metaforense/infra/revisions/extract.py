"""Extrator interno de revisoes -- comparacao de conteudo (spec 11.7.3)."""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass
from datetime import datetime

import pikepdf

from metaforense.infra.revisions.enumerate import RevisaoBruta

_ESPACOS = re.compile(rb"\s+")


@dataclass(frozen=True)
class PaginaRevisao:
    numero: int  # 1-based
    content_hash: str


@dataclass(frozen=True)
class RevisaoProcessada:
    index: int
    eof_offset: int
    producer: str | None
    date: datetime | None
    page_count: int
    paginas: tuple[PaginaRevisao, ...]


def _normalizar_content_stream(dados: bytes) -> bytes:
    """Reduz falso positivo por recompressao sem mudanca de conteudo (spec 11.7.3)."""
    return _ESPACOS.sub(b" ", dados).strip()


def _hash_pagina(page: pikepdf.Page) -> str:
    try:
        page.contents_coalesce()
        contents = page.obj.get("/Contents")
        dados = bytes(contents.read_bytes()) if contents is not None else b""
    except (pikepdf.PdfError, AttributeError):
        dados = b""
    return hashlib.sha256(_normalizar_content_stream(dados)).hexdigest()


def processar_revisao(bruta: RevisaoBruta) -> RevisaoProcessada:
    """Abre a revisao bruta e calcula o hash normalizado do conteudo de cada pagina."""
    with pikepdf.open(io.BytesIO(bruta.dados)) as pdf:
        producer = None
        if pdf.docinfo is not None and "/Producer" in pdf.docinfo:
            producer = str(pdf.docinfo["/Producer"])

        paginas = tuple(
            PaginaRevisao(numero=i, content_hash=_hash_pagina(page))
            for i, page in enumerate(pdf.pages, start=1)
        )

    return RevisaoProcessada(
        index=bruta.index,
        eof_offset=bruta.eof_offset,
        producer=producer,
        date=None,
        page_count=len(paginas),
        paginas=paginas,
    )


def revisoes_logicas(brutas: list[RevisaoBruta]) -> tuple[RevisaoProcessada, ...]:
    """Processa e deduplica revisoes brutas por conteudo (DECISOES.md DEC-07).

    A varredura literal de `%%EOF` (spec 11.7.2) conta arquivos hibridos
    (xref classico + `/XRefStm`, comuns em exportacoes do Word/Acrobat) como
    tendo mais de uma revisao, mesmo sendo um unico salvamento logico -- os
    dois pontos de truncagem abrem com o EXATO MESMO conteudo de pagina.
    Revisoes consecutivas cujo conjunto de hashes de pagina e identico sao
    colapsadas em uma so, o que e a fonte de verdade tanto para
    `revisions.count`/`content_divergence` quanto para `structure.eof_count`.
    """
    processadas = [processar_revisao(b) for b in brutas]
    logicas: list[RevisaoProcessada] = []
    for revisao in processadas:
        hashes_atual = tuple(p.content_hash for p in revisao.paginas)
        if logicas:
            hashes_anterior = tuple(p.content_hash for p in logicas[-1].paginas)
            if hashes_atual == hashes_anterior:
                continue  # mesmo conteudo -- artefato de estrutura (hibrida), nao revisao real
        logicas.append(revisao)

    return tuple(
        RevisaoProcessada(
            index=i + 1,
            eof_offset=r.eof_offset,
            producer=r.producer,
            date=r.date,
            page_count=r.page_count,
            paginas=r.paginas,
        )
        for i, r in enumerate(logicas)
    )


def calcular_divergencias(
    revisoes: tuple[RevisaoProcessada, ...],
) -> tuple[tuple[int, int, tuple[int, ...]], ...]:
    """Compara revisoes consecutivas; devolve (de, para, paginas_divergentes) por par."""
    resultado: list[tuple[int, int, tuple[int, ...]]] = []
    for anterior, atual in zip(revisoes, revisoes[1:], strict=False):
        hashes_anterior = {p.numero: p.content_hash for p in anterior.paginas}
        divergentes = tuple(
            p.numero for p in atual.paginas if hashes_anterior.get(p.numero) != p.content_hash
        )
        if divergentes:
            resultado.append((anterior.index, atual.index, divergentes))
    return tuple(resultado)


def paginas_criadas_apos_revisao_1(
    revisoes: tuple[RevisaoProcessada, ...],
) -> dict[int, int]:
    """Numero da pagina -> indice da primeira revisao em que ela aparece (para STRU-013)."""
    primeira_aparicao: dict[int, int] = {}
    for revisao in revisoes:
        for pagina in revisao.paginas:
            if pagina.numero not in primeira_aparicao:
                primeira_aparicao[pagina.numero] = revisao.index
    return primeira_aparicao
