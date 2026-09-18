"""Renderizacao de paginas com pypdfium2 (spec 11.1) -- para evidencias visuais.

So opera sobre `WorkingPath` (invariante 3). As imagens vao para o mesmo
diretorio de trabalho da analise e sao purgadas junto com ele.
"""

from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium

from metaforense.domain.model.identity import WorkingPath

DPI_PADRAO = 150


def renderizar_pagina(
    working_path: WorkingPath, numero_pagina: int, destino: Path, *, dpi: int = DPI_PADRAO
) -> Path | None:
    """Renderiza uma pagina (1-based) para PNG em `destino`. `None` se falhar."""
    try:
        doc = pdfium.PdfDocument(str(working_path))
        try:
            if not (1 <= numero_pagina <= len(doc)):
                return None
            pagina = doc[numero_pagina - 1]
            bitmap = pagina.render(scale=dpi / 72)
            imagem = bitmap.to_pil()
            destino.parent.mkdir(parents=True, exist_ok=True)
            imagem.save(destino)
            return destino
        finally:
            doc.close()
    except (pdfium.PdfiumError, OSError):
        return None


def renderizar_todas_as_paginas(
    working_path: WorkingPath, destino_dir: Path, *, dpi: int = DPI_PADRAO
) -> dict[int, Path]:
    """Renderiza todas as paginas do documento; devolve numero -> caminho do PNG."""
    resultado: dict[int, Path] = {}
    try:
        doc = pdfium.PdfDocument(str(working_path))
        try:
            destino_dir.mkdir(parents=True, exist_ok=True)
            for i in range(len(doc)):
                caminho = destino_dir / f"pagina_{i + 1}.png"
                bitmap = doc[i].render(scale=dpi / 72)
                doc[i].close()
                imagem = bitmap.to_pil()
                imagem.save(caminho)
                resultado[i + 1] = caminho
        finally:
            doc.close()
    except (pdfium.PdfiumError, OSError):
        pass
    return resultado
