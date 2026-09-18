"""Listas de referencia usadas pelas regras (spec secao 9.7).

`PRODUTORES_INSTITUCIONAIS` e a unica lista configuravel sem recompilar a
aplicacao (spec: "config/produtores_institucionais.txt"). Como o dominio
nao faz I/O, a leitura do arquivo acontece na camada de aplicacao
(app/config.py), que injeta o conteudo aqui via `definir_produtores_institucionais`
antes de qualquer avaliacao de regras.
"""

from __future__ import annotations

SUITES_OFFICE: frozenset[str] = frozenset(
    {
        "Microsoft Word",
        "Microsoft Excel",
        "Microsoft PowerPoint",
        "LibreOffice",
        "OpenOffice",
        "Google Docs",
        "WPS Office",
        "Pages",
    }
)

EDITORES_PDF: frozenset[str] = frozenset(
    {
        "Adobe Acrobat",
        "Foxit PhantomPDF",
        "Foxit PDF Editor",
        "Nitro Pro",
        "PDF-XChange Editor",
        "Sejda",
        "iLovePDF",
        "Smallpdf",
        "PDFelement",
        "Master PDF Editor",
        "LibreOffice Draw",
    }
)

IMPRESSORAS_VIRTUAIS: frozenset[str] = frozenset(
    {
        "Microsoft Print to PDF",
        "PDFCreator",
        "CutePDF",
        "doPDF",
        "Bullzip PDF Printer",
        "novaPDF",
        "Adobe PDF",
    }
)

GERADORES_OCR: frozenset[str] = frozenset(
    {
        "ABBYY FineReader",
        "Tesseract",
        "Adobe Acrobat OCR",
        "OmniPage",
        "Readiris",
        "ocrmypdf",
    }
)

_produtores_institucionais: frozenset[str] = frozenset()


def definir_produtores_institucionais(produtores: frozenset[str]) -> None:
    """Injeta a lista de produtores institucionais lida de config/ (app layer)."""
    global _produtores_institucionais
    _produtores_institucionais = produtores


def produtores_institucionais() -> frozenset[str]:
    return _produtores_institucionais


def eh_producer_de_familia(producer: str | None, familia: frozenset[str]) -> bool:
    """Compara producer contra uma familia de nomes, tolerando sufixos de versao.

    Ex.: "Adobe Acrobat 24.2" pertence a familia EDITORES_PDF ("Adobe Acrobat").
    """
    if not producer:
        return False
    return any(producer.startswith(nome) for nome in familia)
