"""Listas de referência e taxonomia de produtores (spec 9.7; DEC-10, DEC-11).

A classificação é por **classe de ferramenta**, não por nome solto. Foi a
ausência dessa noção que deixou uma fatura feita no Canva passar como
"Integridade elevada" na homologação: `EDITORES_PDF` tinha Acrobat, Foxit e
Nitro, mas nenhuma ferramenta de design -- e o Canva não tinha onde ser
registrado.

`PRODUTORES_INSTITUCIONAIS` continua sendo a única lista configurável sem
recompilar (`config/produtores_institucionais.txt`). Como o domínio não faz
I/O, a leitura acontece na camada de aplicação, que injeta o conteúdo aqui.
"""

from __future__ import annotations

from metaforense.domain.model.document_type import ClasseProdutor

# ---------------------------------------------------------------------------
# Taxonomia de produtores por classe
# ---------------------------------------------------------------------------

SISTEMAS_EMISSORES: frozenset[str] = frozenset(
    {
        "iText",
        "iTextSharp",
        "JasperReports",
        "Jasper",
        "BIRT",
        "Apache FOP",
        "FOP",
        "Oracle BI Publisher",
        "Crystal Reports",
        "SAP",
        "ReportLab",
        "PDFlib",
        "wkhtmltopdf",
        "Prince",
        "PrinceXML",
        "DocRaptor",
        "JasperSoft",
        "Pentaho",
        "Docmosis",
        "Aspose",
        "TCPDF",
        "FPDF",
        "mPDF",
        "DomPDF",
        "PDFsharp",
        "MigraDoc",
    }
)

SUITES_OFFICE: frozenset[str] = frozenset(
    {
        "Microsoft Word",
        "Microsoft Excel",
        "Microsoft PowerPoint",
        "Microsoft® Word",
        "Microsoft® Excel",
        "Microsoft® PowerPoint",
        "LibreOffice",
        "OpenOffice",
        "Google Docs",
        "WPS Office",
        "Pages",
        "Numbers",
        "Keynote",
    }
)

DESIGN_GRAFICO: frozenset[str] = frozenset(
    {
        "Canva",
        "Adobe Photoshop",
        "Photoshop",
        "Adobe Illustrator",
        "Illustrator",
        "Adobe InDesign",
        "InDesign",
        "Figma",
        "CorelDRAW",
        "Corel",
        "Affinity Designer",
        "Affinity Publisher",
        "Affinity Photo",
        "GIMP",
        "Inkscape",
        "Pixelmator",
        "Sketch",
        "Krita",
        "Scribus",
        "Gravit",
        "VistaCreate",
        "Crello",
        "Visme",
        "Piktochart",
    }
)

EDITORES_PDF: frozenset[str] = frozenset(
    {
        "Adobe Acrobat",
        "Acrobat",
        "Foxit PhantomPDF",
        "Foxit PDF Editor",
        "Foxit",
        "Nitro Pro",
        "Nitro",
        "PDF-XChange Editor",
        "PDF-XChange",
        "Sejda",
        "iLovePDF",
        "Smallpdf",
        "PDFelement",
        "Master PDF Editor",
        "LibreOffice Draw",
        "PDF24",
        "PDFsam",
        "Able2Extract",
    }
)

IMPRESSORAS_VIRTUAIS: frozenset[str] = frozenset(
    {
        "Microsoft Print to PDF",
        "Microsoft: Print To PDF",
        "PDFCreator",
        "CutePDF",
        "doPDF",
        "Bullzip PDF Printer",
        "novaPDF",
        "Adobe PDF",
        "CUPS",
        "cups-pdf",
        "Quartz PDFContext",
        "Mac OS X",
        "PDF Printer",
        "Win2PDF",
    }
)

GERADORES_OCR: frozenset[str] = frozenset(
    {
        "ABBYY FineReader",
        "ABBYY",
        "Tesseract",
        "Adobe Acrobat OCR",
        "OmniPage",
        "Readiris",
        "ocrmypdf",
        "ScanSnap",
        "Kofax",
        "PaperPort",
    }
)

NAVEGADORES: frozenset[str] = frozenset(
    {
        "Skia/PDF",
        "Skia",
        "Chrome",
        "Chromium",
        "Safari",
        "WebKit",
        "Firefox",
        "Mozilla",
        "Edge",
    }
)

BIBLIOTECAS_GENERICAS: frozenset[str] = frozenset(
    {
        "pikepdf",
        "qpdf",
        "PyPDF",
        "PyPDF2",
        "PyPDF4",
        "pypdf",
        "Ghostscript",
        "GPL Ghostscript",
        "PDFtk",
        "Poppler",
        "cairo",
        "PyMuPDF",
        "MuPDF",
    }
)


_TAXONOMIA: tuple[tuple[ClasseProdutor, frozenset[str]], ...] = (
    # Ordem importa: a primeira família que casar decide. Design gráfico e
    # sistema emissor vêm antes das genéricas porque são os sinais de maior
    # valor para o eixo de procedência.
    (ClasseProdutor.DESIGN_GRAFICO, DESIGN_GRAFICO),
    (ClasseProdutor.SISTEMA_EMISSOR, SISTEMAS_EMISSORES),
    (ClasseProdutor.SCANNER_OCR, GERADORES_OCR),
    (ClasseProdutor.SUITE_ESCRITORIO, SUITES_OFFICE),
    (ClasseProdutor.EDITOR_PDF, EDITORES_PDF),
    (ClasseProdutor.IMPRESSORA_VIRTUAL, IMPRESSORAS_VIRTUAIS),
    (ClasseProdutor.NAVEGADOR, NAVEGADORES),
    (ClasseProdutor.BIBLIOTECA_GENERICA, BIBLIOTECAS_GENERICAS),
)


def _normalizar(nome: str) -> str:
    """Remove ruído comum de nomes de produtor para comparação."""
    return nome.strip().casefold().replace("®", "").replace("™", "").replace("  ", " ")


def classificar_produtor(nome: str | None) -> ClasseProdutor:
    """Classifica um nome de Producer/Creator na sua classe de ferramenta.

    A comparação tolera sufixo de versão ("Adobe Acrobat 24.2"), símbolo de
    marca registrada e diferença de caixa, porque é assim que os nomes
    aparecem no mundo real.
    """
    if not nome or not nome.strip():
        return ClasseProdutor.DESCONHECIDO

    alvo = _normalizar(nome)
    for classe, familia in _TAXONOMIA:
        for conhecido in familia:
            marca = _normalizar(conhecido)
            if alvo.startswith(marca) or marca in alvo:
                return classe
    return ClasseProdutor.DESCONHECIDO


def eh_producer_de_familia(producer: str | None, familia: frozenset[str]) -> bool:
    """Compara um producer contra uma família de nomes, tolerando versão e caixa."""
    if not producer:
        return False
    alvo = _normalizar(producer)
    return any(
        alvo.startswith(_normalizar(nome)) or _normalizar(nome) in alvo for nome in familia
    )


# ---------------------------------------------------------------------------
# Produtores institucionais (configurável em runtime -- mitigador MIT-02)
# ---------------------------------------------------------------------------

_produtores_institucionais: frozenset[str] = frozenset()


def definir_produtores_institucionais(produtores: frozenset[str]) -> None:
    """Injeta a lista de produtores institucionais lida de config/ (app layer)."""
    global _produtores_institucionais
    _produtores_institucionais = produtores


def produtores_institucionais() -> frozenset[str]:
    return _produtores_institucionais
