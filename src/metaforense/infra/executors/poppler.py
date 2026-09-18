"""Adaptadores Poppler utils (spec 11.2).

`pdffonts` roda sem `-loc`: a flag nao existe na versao instalada
(DECISOES.md DEC-03). A renderizacao de paginas usa pypdfium2
(infra/rendering/), nao `pdftoppm` -- e o que a propria spec 11.1 pede.
"""

from __future__ import annotations

from metaforense.domain.model.identity import WorkingPath
from metaforense.infra.executors.base import ToolResult, executar


def rodar_pdfinfo(working_path: WorkingPath) -> ToolResult:
    """`pdfinfo -meta -struct <copia>` -> metadados e estrutura resumida."""
    return executar(
        tool="pdfinfo",
        folder="poppler",
        exe_name="pdfinfo.exe",
        config_key="poppler",
        argv_tail=("-meta", "-struct"),
        working_path=working_path,
    )


def rodar_pdffonts(working_path: WorkingPath) -> ToolResult:
    """`pdffonts <copia>` -> tabela de fontes."""
    return executar(
        tool="pdffonts",
        folder="poppler",
        exe_name="pdffonts.exe",
        config_key="poppler",
        argv_tail=(),
        working_path=working_path,
    )


def rodar_pdfimages(working_path: WorkingPath) -> ToolResult:
    """`pdfimages -list <copia>` -> inventario de imagens com DPI."""
    return executar(
        tool="pdfimages",
        folder="poppler",
        exe_name="pdfimages.exe",
        config_key="poppler",
        argv_tail=("-list",),
        working_path=working_path,
    )


def rodar_pdftotext(working_path: WorkingPath) -> ToolResult:
    """`pdftotext -bbox-layout <copia> -` -> texto com coordenadas."""
    return executar(
        tool="pdftotext",
        folder="poppler",
        exe_name="pdftotext.exe",
        config_key="poppler",
        argv_tail=("-bbox-layout",),
        working_path=working_path,
        argv_after=("-",),
    )
