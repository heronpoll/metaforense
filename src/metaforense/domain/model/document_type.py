"""Tipo de documento declarado e perfil esperado de produção (DEC-10, DEC-11).

O analista declara na T1 o que o documento **deveria** ser. Isso destrava o
eixo de Procedência: sem saber o que o documento afirma ser, não há como
julgar se a origem dele é plausível.

`NAO_DECLARADO` mantém a ferramenta funcionando como antes -- o eixo de
procedência apenas fica mais fraco, nunca errado (invariante 6: ausência de
dado nunca vira aprovação).

Fundamento na literatura: ORIGIN_001 do Catálogo Consolidado de Indicadores
Forenses -- "se o documento alega ser uma certidão do Portal Gov.br, ele deve
possuir as exatas assinaturas técnicas daquele emissor".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ClasseProdutor(str, Enum):
    """Classe da ferramenta que produziu o PDF.

    Classificar por *classe* -- e não por nome solto -- é o que permite dizer
    "ferramenta de design produzindo fatura de telecom" sem precisar manter
    uma lista infinita de nomes.
    """

    SISTEMA_EMISSOR = "sistema_emissor"
    """Motor de relatório/faturamento: iText, JasperReports, BIRT, FOP,
    Oracle BI, Crystal Reports, SAP, ReportLab, PDFlib, wkhtmltopdf, Prince."""

    SUITE_ESCRITORIO = "suite_escritorio"
    """Word, Excel, PowerPoint, LibreOffice, Google Docs, WPS, Pages."""

    DESIGN_GRAFICO = "design_grafico"
    """Canva, Photoshop, Illustrator, InDesign, Figma, CorelDRAW, Affinity,
    GIMP, Inkscape, Pixelmator. Nenhuma tem papel legítimo na emissão de
    documento transacional."""

    EDITOR_PDF = "editor_pdf"
    """Acrobat, Foxit, Nitro, PDF-XChange, Sejda, iLovePDF, Smallpdf,
    PDFelement, Master PDF Editor."""

    IMPRESSORA_VIRTUAL = "impressora_virtual"
    """Microsoft Print to PDF, PDFCreator, CutePDF, doPDF, Bullzip, novaPDF,
    CUPS, Quartz PDFContext."""

    SCANNER_OCR = "scanner_ocr"
    """ABBYY, Tesseract, ocrmypdf, OmniPage, Readiris, firmware de
    multifuncional."""

    NAVEGADOR = "navegador"
    """Chrome/Skia, Safari/WebKit, Firefox -- "imprimir página" do navegador."""

    BIBLIOTECA_GENERICA = "biblioteca_generica"
    """Biblioteca de propósito geral (pikepdf, PyPDF, Ghostscript) -- comum em
    reprocessamento automatizado, não diz muito sozinha."""

    DESCONHECIDO = "desconhecido"
    """Producer ausente, vazio ou não reconhecido."""


class TipoDocumento(str, Enum):
    """O que o analista declara que o documento deveria ser."""

    NAO_DECLARADO = "nao_declarado"
    FATURA_CONSUMO = "fatura_consumo"
    EXTRATO_BANCARIO = "extrato_bancario"
    CONTRACHEQUE = "contracheque"
    COMPROVANTE_PAGAMENTO = "comprovante_pagamento"
    NOTA_FISCAL = "nota_fiscal"
    CONTRATO = "contrato"
    CERTIDAO_DECLARACAO = "certidao_declaracao"
    DOCUMENTO_IDENTIFICACAO = "documento_identificacao"
    OUTRO = "outro"


NOME_TIPO: dict[TipoDocumento, str] = {
    TipoDocumento.NAO_DECLARADO: "Não declarado",
    TipoDocumento.FATURA_CONSUMO: "Fatura ou conta de consumo",
    TipoDocumento.EXTRATO_BANCARIO: "Extrato bancário",
    TipoDocumento.CONTRACHEQUE: "Contracheque ou holerite",
    TipoDocumento.COMPROVANTE_PAGAMENTO: "Comprovante de pagamento",
    TipoDocumento.NOTA_FISCAL: "Nota fiscal",
    TipoDocumento.CONTRATO: "Contrato",
    TipoDocumento.CERTIDAO_DECLARACAO: "Certidão ou declaração",
    TipoDocumento.DOCUMENTO_IDENTIFICACAO: "Documento de identificação",
    TipoDocumento.OUTRO: "Outro",
}


@dataclass(frozen=True)
class PerfilTipoDocumento:
    """O que se espera da produção de um documento deste tipo (ORIGIN_001)."""

    tipo: TipoDocumento
    emitido_por_sistema: bool
    """Documento transacional, emitido por sistema. Para estes, produção por
    ferramenta de design ou suite de escritório é incoerente por natureza."""

    classes_incompativeis: frozenset[ClasseProdutor] = field(default_factory=frozenset)
    """Classes de produtor que desqualificam a procedência deste tipo."""

    classes_que_pedem_atencao: frozenset[ClasseProdutor] = field(default_factory=frozenset)
    """Classes plausíveis mas que merecem registro (ex.: editor de PDF sobre
    documento de sistema pode ser só otimização -- ou não)."""

    espera_fechamento_aritmetico: bool = False
    """Documento com valores monetários que devem reconciliar entre si."""

    espera_linha_digitavel: bool = False
    """Documento que normalmente traz boleto/código de barras com dígito
    verificador conferível."""

    espera_marcacao_estrutural: bool = False
    """Documento que normalmente carrega /StructTreeRoot (PROCESS_001)."""


_DESIGN_E_ESCRITORIO = frozenset(
    {ClasseProdutor.DESIGN_GRAFICO, ClasseProdutor.SUITE_ESCRITORIO}
)


PERFIS: dict[TipoDocumento, PerfilTipoDocumento] = {
    TipoDocumento.FATURA_CONSUMO: PerfilTipoDocumento(
        tipo=TipoDocumento.FATURA_CONSUMO,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
        espera_fechamento_aritmetico=True,
        espera_linha_digitavel=True,
        espera_marcacao_estrutural=False,
    ),
    TipoDocumento.EXTRATO_BANCARIO: PerfilTipoDocumento(
        tipo=TipoDocumento.EXTRATO_BANCARIO,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
        espera_fechamento_aritmetico=True,
    ),
    TipoDocumento.CONTRACHEQUE: PerfilTipoDocumento(
        tipo=TipoDocumento.CONTRACHEQUE,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
        espera_fechamento_aritmetico=True,
    ),
    TipoDocumento.COMPROVANTE_PAGAMENTO: PerfilTipoDocumento(
        tipo=TipoDocumento.COMPROVANTE_PAGAMENTO,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
        espera_linha_digitavel=True,
    ),
    TipoDocumento.NOTA_FISCAL: PerfilTipoDocumento(
        tipo=TipoDocumento.NOTA_FISCAL,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
        espera_fechamento_aritmetico=True,
    ),
    TipoDocumento.CERTIDAO_DECLARACAO: PerfilTipoDocumento(
        tipo=TipoDocumento.CERTIDAO_DECLARACAO,
        emitido_por_sistema=True,
        classes_incompativeis=frozenset({ClasseProdutor.DESIGN_GRAFICO}),
        classes_que_pedem_atencao=frozenset(
            {ClasseProdutor.EDITOR_PDF, ClasseProdutor.SUITE_ESCRITORIO}
        ),
    ),
    TipoDocumento.DOCUMENTO_IDENTIFICACAO: PerfilTipoDocumento(
        tipo=TipoDocumento.DOCUMENTO_IDENTIFICACAO,
        emitido_por_sistema=True,
        classes_incompativeis=_DESIGN_E_ESCRITORIO,
        classes_que_pedem_atencao=frozenset({ClasseProdutor.EDITOR_PDF}),
    ),
    TipoDocumento.CONTRATO: PerfilTipoDocumento(
        tipo=TipoDocumento.CONTRATO,
        emitido_por_sistema=False,
        classes_incompativeis=frozenset({ClasseProdutor.DESIGN_GRAFICO}),
        espera_marcacao_estrutural=True,
    ),
    TipoDocumento.OUTRO: PerfilTipoDocumento(
        tipo=TipoDocumento.OUTRO,
        emitido_por_sistema=False,
    ),
    TipoDocumento.NAO_DECLARADO: PerfilTipoDocumento(
        tipo=TipoDocumento.NAO_DECLARADO,
        emitido_por_sistema=False,
    ),
}


def perfil_de(tipo: TipoDocumento) -> PerfilTipoDocumento:
    return PERFIS.get(tipo, PERFIS[TipoDocumento.NAO_DECLARADO])
