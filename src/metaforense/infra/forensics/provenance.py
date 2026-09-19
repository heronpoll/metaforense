"""Impressão digital de produção do arquivo -- domínio `producao` (DEC-10).

A classe *declarada* vem do metadado; a classe *inferida* vem da estrutura
interna. A divergência entre as duas é o indicador XVAL_001 do catálogo
forense, e tem valor justamente porque metadado se apaga em segundos e
estrutura, não.

A inferência estrutural é deliberadamente conservadora: só afirma uma classe
quando há combinação forte de sinais, e devolve `DESCONHECIDO` no resto. Um
palpite errado aqui produziria acusação falsa -- preferimos o silêncio.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pikepdf

from metaforense.domain.model.document_type import ClasseProdutor
from metaforense.domain.model.mnd import Producao
from metaforense.domain.rules.reference_lists import classificar_produtor
from metaforense.infra.forensics import _pdfobj as pdfobj

_OPERADORES_TEXTO_SHOW = {b"Tj", b"TJ", b"'", b'"'}
_OPERADORES_POSICIONAMENTO = {b"Tm", b"Td", b"TD"}


def _tem_marcacao_estrutural(pdf: pikepdf.Pdf) -> bool:
    return "/StructTreeRoot" in pdf.Root


def _detectar_transparencia(pdf: pikepdf.Pdf) -> tuple[bool, bool]:
    """Devolve (usa_transparencia, usa_blend_modes).

    Grupo de transparência e blend mode são marca de ferramenta de design;
    sistema emissor de fatura praticamente nunca emite nenhum dos dois.
    """
    usa_transparencia = False
    usa_blend = False
    try:
        for pagina in pdf.pages:
            grupo = pdfobj.valor(pagina.obj, "/Group")
            if grupo is not None and str(pdfobj.valor(grupo, "/S", "")) == "/Transparency":
                usa_transparencia = True

            recursos = pdfobj.valor(pagina.obj, "/Resources")
            if recursos is None:
                continue
            estados = pdfobj.valor(recursos, "/ExtGState")
            if estados is None:
                continue
            for estado in pdfobj.valores(estados):
                mascara = pdfobj.valor(estado, "/SMask")
                if mascara is not None and str(mascara) != "/None":
                    usa_transparencia = True
                modo = pdfobj.valor(estado, "/BM")
                if modo is not None and str(modo) not in ("/Normal", "/Compatible"):
                    usa_blend = True
    except (pikepdf.PdfError, AttributeError, TypeError):
        pass
    return usa_transparencia, usa_blend


def _analisar_content_streams(
    pdf: pikepdf.Pdf,
) -> tuple[tuple[str, ...], bool, tuple[str, ...]]:
    """Devolve (operadores_frequentes, texto_posicionado_por_glifo, nomes_recursos).

    "Posicionado por glifo" é medido pela razão entre operadores de
    posicionamento e operadores de exibição de texto: quando cada fragmento
    exibido vem precedido do seu próprio reposicionamento absoluto, o texto
    foi montado peça por peça em vez de fluído pelo gerador.
    """
    contagem: Counter[str] = Counter()
    posicionamentos = 0
    exibicoes = 0
    nomes_recursos: set[str] = set()

    try:
        for pagina in pdf.pages:
            recursos = pdfobj.valor(pagina.obj, "/Resources")
            if recursos is not None:
                for grupo in ("/Font", "/XObject", "/ExtGState"):
                    dicionario = pdfobj.valor(recursos, grupo)
                    if dicionario is not None:
                        nomes_recursos.update(pdfobj.chaves(dicionario))

            for instrucao in pikepdf.parse_content_stream(pagina):
                operador = bytes(instrucao.operator)
                contagem[operador.decode("latin-1")] += 1
                if operador in _OPERADORES_POSICIONAMENTO:
                    posicionamentos += 1
                elif operador in _OPERADORES_TEXTO_SHOW:
                    exibicoes += 1
    except (pikepdf.PdfError, AttributeError, TypeError, ValueError):
        pass

    # Razão >= 0.8 significa praticamente um reposicionamento por fragmento.
    por_glifo = exibicoes > 20 and posicionamentos >= exibicoes * 0.8

    frequentes = tuple(op for op, _ in contagem.most_common(12))
    return frequentes, por_glifo, tuple(sorted(nomes_recursos)[:20])


def _estilo_xref(caminho: Path) -> str | None:
    try:
        dados = caminho.read_bytes()
    except OSError:
        return None
    tem_tabela = b"\nxref" in dados or dados.startswith(b"xref")
    tem_stream = b"/XRef" in dados
    if tem_tabela and tem_stream:
        return "hibrido"
    if tem_stream:
        return "stream"
    if tem_tabela:
        return "tabela_classica"
    return None


def _inferir_classe_pela_estrutura(
    *,
    tem_marcacao: bool,
    usa_transparencia: bool,
    usa_blend: bool,
    por_glifo: bool,
    nomes_recursos: tuple[str, ...],
) -> ClasseProdutor:
    """Infere a classe do gerador só pela estrutura, sem olhar o metadado.

    Conservadora por desenho: devolve DESCONHECIDO sempre que os sinais não
    formam um conjunto forte.
    """
    # Ferramenta de design: monta a página como arte -- texto posicionado peça
    # a peça, transparência presente e nenhuma marcação estrutural.
    if por_glifo and (usa_transparencia or usa_blend) and not tem_marcacao:
        return ClasseProdutor.DESIGN_GRAFICO

    # Suíte de escritório e geradores corporativos produzem documento marcado
    # e texto fluído, sem recursos de composição gráfica.
    if tem_marcacao and not por_glifo and not usa_blend:
        return ClasseProdutor.SUITE_ESCRITORIO

    # Nomes de recurso em série curta (/F1, /Im1) sem transparência e com
    # texto fluído são a assinatura típica de motor de relatório.
    curtos = [n for n in nomes_recursos if len(n) <= 4]
    if (
        not usa_transparencia
        and not por_glifo
        and not tem_marcacao
        and len(curtos) >= max(1, len(nomes_recursos) // 2)
    ):
        return ClasseProdutor.SISTEMA_EMISSOR

    return ClasseProdutor.DESCONHECIDO


def construir_producao(
    caminho: Path,
    *,
    creator: str | None,
    producer: str | None,
    tem_xmp_history: bool,
) -> Producao:
    """Monta o domínio `producao` do MND."""
    try:
        with pikepdf.open(caminho) as pdf:
            tem_marcacao = _tem_marcacao_estrutural(pdf)
            usa_transparencia, usa_blend = _detectar_transparencia(pdf)
            frequentes, por_glifo, nomes_recursos = _analisar_content_streams(pdf)
    except (pikepdf.PdfError, OSError) as exc:
        return Producao(
            available=False, unavailable_reason=f"não foi possível ler a estrutura: {exc}"
        )

    inferida = _inferir_classe_pela_estrutura(
        tem_marcacao=tem_marcacao,
        usa_transparencia=usa_transparencia,
        usa_blend=usa_blend,
        por_glifo=por_glifo,
        nomes_recursos=nomes_recursos,
    )

    return Producao(
        available=True,
        classe_creator=classificar_produtor(creator),
        classe_producer=classificar_produtor(producer),
        classe_inferida_pela_estrutura=inferida,
        tem_marcacao_estrutural=tem_marcacao,
        tem_xmp_history=tem_xmp_history,
        usa_transparencia=usa_transparencia,
        usa_blend_modes=usa_blend,
        texto_posicionado_por_glifo=por_glifo,
        estilo_xref=_estilo_xref(caminho),
        padrao_nomes_recursos=nomes_recursos,
        operadores_frequentes=frequentes,
    )
