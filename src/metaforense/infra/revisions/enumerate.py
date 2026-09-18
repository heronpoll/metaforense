"""Extrator interno de revisoes -- enumeracao (spec 11.7.2).

Atualizacoes incrementais acrescentam ao fim do arquivo sem alterar o que ja
existe; um PDF truncado logo apos um `%%EOF` anterior e, por construcao, uma
revisao valida daquela versao. A validacao e feita tentando abrir o buffer
truncado com pikepdf -- se abrir e tiver arvore de paginas coerente, e uma
revisao real; se nao abrir, o `%%EOF` era falso (dentro de um stream) e o
candidato e descartado.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import pikepdf

_MARCADOR_EOF = b"%%EOF"


@dataclass(frozen=True)
class RevisaoBruta:
    """Uma revisao valida encontrada no arquivo, ainda em bytes brutos."""

    index: int  # 1-based, em ordem crescente de offset
    eof_offset: int  # offset logo apos o marcador %%EOF que fecha esta revisao
    dados: bytes  # buffer completo truncado nesse ponto -- um PDF valido e independente


def enumerar_revisoes(caminho: Path) -> list[RevisaoBruta]:
    """Enumera as revisoes validas de um PDF, varrendo `%%EOF` e validando por abertura."""
    dados_completos = caminho.read_bytes()

    offsets_candidatos: list[int] = []
    posicao = 0
    while True:
        pos = dados_completos.find(_MARCADOR_EOF, posicao)
        if pos == -1:
            break
        offsets_candidatos.append(pos + len(_MARCADOR_EOF))
        posicao = pos + len(_MARCADOR_EOF)

    revisoes_validas: list[tuple[int, bytes]] = []
    for offset in offsets_candidatos:
        truncado = dados_completos[:offset]
        try:
            with pikepdf.open(io.BytesIO(truncado)) as pdf:
                _ = len(pdf.pages)  # forca a validacao da arvore de paginas
        except (pikepdf.PdfError, OSError, RuntimeError):
            continue  # %%EOF falso (dentro de um stream) -- descartado por construcao
        revisoes_validas.append((offset, truncado))

    revisoes_validas.sort(key=lambda item: item[0])
    return [
        RevisaoBruta(index=i + 1, eof_offset=offset, dados=dados)
        for i, (offset, dados) in enumerate(revisoes_validas)
    ]
