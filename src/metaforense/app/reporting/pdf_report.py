"""Geracao de relatorio PDF autossuficiente (spec secao 13).

Todas as evidencias visuais sao embutidas no proprio PDF -- o relatorio nao
referencia nada fora de si mesmo (spec 13.2), porque e o unico artefato que
sobrevive a purga (invariante 4).
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from metaforense.app.orchestrator import ResultadoAnalise
from metaforense.app.reporting.templates import (
    AVISO_LIMITACAO,
    CONCLUSAO_PADRAO,
    LIMITACOES_SCORE,
)
from metaforense.domain.model.document_type import NOME_TIPO
from metaforense.domain.model.finding import StatusRegra
from metaforense.domain.model.score import NOME_EIXO

_VERDE_ESCURO = rl_colors.HexColor("#003C2D")
_TEXTO_SECUNDARIO = rl_colors.HexColor("#4F5A4D")
_BORDA = rl_colors.HexColor("#DDE2D8")

Estilos = dict[str, ParagraphStyle]
Elementos = list[object]


def _estilos() -> Estilos:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "titulo", parent=base["Title"], textColor=_VERDE_ESCURO, fontSize=22
        ),
        "secao": ParagraphStyle(
            "secao", parent=base["Heading1"], textColor=_VERDE_ESCURO, spaceBefore=18
        ),
        "corpo": ParagraphStyle("corpo", parent=base["BodyText"], leading=16),
        "legenda": ParagraphStyle(
            "legenda", parent=base["BodyText"], textColor=_TEXTO_SECUNDARIO, fontSize=9
        ),
    }


def _secao_capa(elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise) -> None:
    analise = pacote.analysis
    identidade = analise.document
    elementos.append(Paragraph("MetaForense — Relatório de Análise Forense", estilos["titulo"]))
    elementos.append(Spacer(1, 12))
    dados_capa = [
        ["Documento", identidade.file_name],
        ["SHA-256", identidade.sha256],
        ["Data e hora da análise", f"{identidade.analyzed_at:%d/%m/%Y %H:%M:%S}"],
        ["Versão da aplicação", analise.app_version],
        ["Tipo declarado", NOME_TIPO[pacote.tipo_declarado]],
        ["Classificação", analise.score.titulo],
        ["Cobertura da análise", f"{analise.coverage.percent}%"],
    ]
    tabela_capa = Table(dados_capa, colWidths=[5 * cm, 11 * cm])
    tabela_capa.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 0), (0, -1), _VERDE_ESCURO),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, _BORDA),
            ]
        )
    )
    elementos.append(tabela_capa)
    elementos.append(Spacer(1, 16))

    # Os três eixos, lado a lado. A classificação da capa é a do pior deles;
    # esta tabela é o que impede que essa manchete esconda um eixo intacto ou
    # um eixo que não pôde ser avaliado (DEC-10).
    elementos.append(Paragraph("Eixos da análise", estilos["secao"]))
    linhas_eixos: list[list[object]] = [["Eixo", "Score", "Leitura"]]
    for resultado in analise.score.eixos:
        if resultado.avaliado and resultado.score is not None:
            # Num eixo parcial o score continua sendo a aritmetica das penalidades
            # -- nenhuma regra disparou, entao ele pode ser 100 -- mas a faixa fica
            # limitada. Sem dizer o que ficou em silencio, o par "100 / com
            # observacoes" parece contraditorio; o motivo e o que o resolve.
            leitura = resultado.titulo
            if resultado.parcial and resultado.motivo_nao_avaliado:
                leitura = f"{leitura}<br/><font size=8>{resultado.motivo_nao_avaliado}</font>"
            linhas_eixos.append(
                [
                    Paragraph(NOME_EIXO[resultado.eixo], estilos["corpo"]),
                    Paragraph(str(resultado.score), estilos["corpo"]),
                    Paragraph(leitura, estilos["corpo"]),
                ]
            )
        else:
            linhas_eixos.append(
                [
                    Paragraph(NOME_EIXO[resultado.eixo], estilos["corpo"]),
                    Paragraph("—", estilos["corpo"]),
                    Paragraph(
                        resultado.motivo_nao_avaliado or "Não avaliado", estilos["corpo"]
                    ),
                ]
            )
    tabela_eixos = Table(linhas_eixos, colWidths=[5 * cm, 2 * cm, 9 * cm])
    tabela_eixos.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 0), (-1, 0), _VERDE_ESCURO),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, _BORDA),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elementos.append(tabela_eixos)
    elementos.append(Spacer(1, 14))
    elementos.append(Paragraph(f"<i>{AVISO_LIMITACAO}</i>", estilos["legenda"]))
    elementos.append(PageBreak())


def _secao_metadados(elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise) -> None:
    mnd = pacote.analysis.mnd
    criador = mnd.metadata.producers.creator if mnd.metadata.producers else None
    processador = mnd.metadata.producers.producer if mnd.metadata.producers else None
    linhas_meta = [
        ["Criado em", str(mnd.metadata.dates.creation) if mnd.metadata.dates else "—"],
        ["Modificado em", str(mnd.metadata.dates.modification) if mnd.metadata.dates else "—"],
        ["Criado por", criador or "—"],
        ["Processado por", processador or "—"],
        ["Revisões", str(mnd.revisions.count)],
        ["Páginas", str(mnd.structure.page_count)],
        ["Versão do PDF", mnd.structure.pdf_version_header or "—"],
        ["Assinatura digital", "Presente" if mnd.signatures.count > 0 else "Não possui"],
    ]
    tabela_meta = Table(linhas_meta, colWidths=[5 * cm, 11 * cm])
    tabela_meta.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, _BORDA),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elementos.append(Paragraph("2. Metadados", estilos["secao"]))
    elementos.append(tabela_meta)


def _secao_achados(
    elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise
) -> list[object]:
    disparadas = [f for f in pacote.analysis.findings if f.status == StatusRegra.DISPARADA]
    disparadas.sort(key=lambda f: f.penalty_applied)
    elementos.append(PageBreak())
    elementos.append(Paragraph("3. Achados", estilos["secao"]))
    if not disparadas:
        elementos.append(Paragraph("Nenhuma anomalia técnica identificada.", estilos["corpo"]))
    for achado in disparadas:
        titulo = f"<b>{achado.rule_id}</b> — {achado.message_user}"
        elementos.append(Paragraph(titulo, estilos["corpo"]))
        # O relatório dizia o que foi encontrado e, na linha seguinte, quando
        # aquilo é normal -- de modo que ler a lista inteira não dizia nada
        # sobre o documento. O que entra aqui é a ponte entre as duas coisas:
        # por que o achado merece atenção. A ressalva de falso positivo
        # continua disponível na tela de detalhe de cada achado.
        if achado.por_que_importa:
            porque = f"<i>Por que isso é um achado:</i> {achado.por_que_importa}"
            elementos.append(Paragraph(porque, estilos["corpo"]))
        condicao = f"Condição técnica: {achado.message_detail}"
        elementos.append(Paragraph(condicao, estilos["legenda"]))
        impacto = f"Impacto no score: {achado.penalty_applied}"
        if achado.nota_score:
            impacto += f" ({achado.nota_score})"
        elementos.append(Paragraph(impacto, estilos["legenda"]))
        for pagina in achado.pages:
            caminho_render = pacote.page_renders.get(pagina)
            if caminho_render and caminho_render.is_file():
                elementos.append(Spacer(1, 4))
                elementos.append(Image(str(caminho_render), width=8 * cm, height=8 * cm * 1.414))
        elementos.append(Spacer(1, 10))
    return disparadas  # type: ignore[return-value]


def _secao_paginas_afetadas(
    elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise, disparadas: list[object]
) -> None:
    paginas_afetadas = sorted({p for f in disparadas for p in f.pages})  # type: ignore[attr-defined]
    if not paginas_afetadas:
        return
    elementos.append(PageBreak())
    elementos.append(Paragraph("4. Páginas afetadas", estilos["secao"]))
    for pagina in paginas_afetadas:
        caminho_render = pacote.page_renders.get(pagina)
        elementos.append(Paragraph(f"Página {pagina}", estilos["corpo"]))
        if caminho_render and caminho_render.is_file():
            elementos.append(Image(str(caminho_render), width=10 * cm, height=10 * cm * 1.414))
        elementos.append(Spacer(1, 10))


def _secao_limitacoes(elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise) -> None:
    analise = pacote.analysis
    elementos.append(PageBreak())
    elementos.append(Paragraph("5. Limitações", estilos["secao"]))
    elementos.append(Paragraph(AVISO_LIMITACAO, estilos["corpo"]))
    elementos.append(Spacer(1, 6))
    elementos.append(Paragraph(LIMITACOES_SCORE, estilos["corpo"]))
    elementos.append(Spacer(1, 6))
    nao_avaliadas = [f for f in analise.findings if f.status == StatusRegra.NAO_AVALIADA]
    dominios_indisponiveis = {
        nome: dominio.reason
        for nome, dominio in analise.coverage.domains.items()
        if not dominio.covered
    }
    if dominios_indisponiveis:
        elementos.append(Paragraph("Verificações não realizadas:", estilos["corpo"]))
        for nome, motivo in dominios_indisponiveis.items():
            texto = motivo or "motivo não registrado"
            elementos.append(Paragraph(f"• {nome}: {texto}", estilos["legenda"]))
    elif nao_avaliadas:
        texto = f"{len(nao_avaliadas)} regra(s) não avaliada(s) por ausência de dado."
        elementos.append(Paragraph(texto, estilos["corpo"]))


def _secao_observacoes(
    elementos: Elementos, estilos: Estilos, observacoes_analista: str
) -> None:
    elementos.append(PageBreak())
    elementos.append(Paragraph("6. Observações do analista", estilos["secao"]))
    aviso = (
        "<i>O conteúdo abaixo é uma manifestação humana do analista responsável pela "
        "revisão, não um texto gerado automaticamente pela aplicação.</i>"
    )
    elementos.append(Paragraph(aviso, estilos["legenda"]))
    elementos.append(Spacer(1, 6))
    elementos.append(
        Paragraph(observacoes_analista or "(nenhuma observação registrada)", estilos["corpo"])
    )


def _secao_anexo_tecnico(elementos: Elementos, estilos: Estilos, pacote: ResultadoAnalise) -> None:
    analise = pacote.analysis
    elementos.append(PageBreak())
    elementos.append(Paragraph("Anexo — Dados técnicos", estilos["secao"]))
    for tool in analise.tools:
        texto = f"{tool.tool}: {tool.status.value} ({tool.duration_ms} ms)"
        elementos.append(Paragraph(texto, estilos["legenda"]))
    elementos.append(Spacer(1, 8))
    elementos.append(Paragraph("Todas as regras avaliadas:", estilos["corpo"]))
    for f in sorted(analise.findings, key=lambda x: x.rule_id):
        texto = f"{f.rule_id} — {f.status.value} ({f.penalty_applied})"
        elementos.append(Paragraph(texto, estilos["legenda"]))


def gerar_relatorio_pdf(
    pacote: ResultadoAnalise,
    destino: Path,
    *,
    observacoes_analista: str = "",
    incluir_anexo_tecnico: bool = False,
) -> Path:
    """Gera o relatorio PDF e devolve o caminho escrito."""
    estilos = _estilos()
    doc = SimpleDocTemplate(
        str(destino),
        pagesize=A4,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )
    elementos: list[object] = []

    _secao_capa(elementos, estilos, pacote)

    elementos.append(Paragraph("1. Resumo", estilos["secao"]))
    texto_resumo = CONCLUSAO_PADRAO[pacote.analysis.score.classificacao]
    determinante = pacote.analysis.score.eixo_determinante
    if determinante is not None:
        texto_resumo = (
            f"<b>{NOME_EIXO[determinante]}</b> foi o eixo que determinou esta "
            f"classificação. {texto_resumo}"
        )
    elementos.append(Paragraph(texto_resumo, estilos["corpo"]))
    elementos.append(Spacer(1, 8))

    _secao_metadados(elementos, estilos, pacote)
    disparadas = _secao_achados(elementos, estilos, pacote)
    _secao_paginas_afetadas(elementos, estilos, pacote, disparadas)
    _secao_limitacoes(elementos, estilos, pacote)
    _secao_observacoes(elementos, estilos, observacoes_analista)

    if incluir_anexo_tecnico:
        _secao_anexo_tecnico(elementos, estilos, pacote)

    doc.build(elementos)
    return destino
