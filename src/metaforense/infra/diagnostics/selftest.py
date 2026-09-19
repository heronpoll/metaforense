"""Autoteste dos motores que rodam dentro do processo (spec 19.1, passo 7).

`toolchain.health` cobre as seis ferramentas da spec 11.1 -- tres binarios
externos e tres bibliotecas, estas ultimas apenas pela versao declarada no
metadado. Isso nao diz se elas *funcionam* no executavel empacotado, e e ai
que mora a falha tipica do PyInstaller: a biblioteca vai para o pacote, mas um
arquivo de dado de que ela depende fica de fora, e o defeito so aparece quando
o analista pede o relatorio.

Este modulo executa cada motor de ponta a ponta em memoria, sobre um PDF
minimo fabricado na hora -- nenhum documento do usuario, nenhum arquivo em
disco, nada que sobreviva a chamada.
"""

from __future__ import annotations

import io
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ResultadoAutoteste:
    """Resultado de exercitar um motor in-process."""

    name: str
    ok: bool
    detail: str
    duration_ms: int


def _cronometrar(nome: str, funcao: object) -> ResultadoAutoteste:
    inicio = time.monotonic()
    try:
        detalhe = funcao()  # type: ignore[operator]
        ok = True
    except Exception as exc:  # noqa: BLE001 -- o autoteste relata, nunca derruba
        detalhe = f"{type(exc).__name__}: {exc}"
        ok = False
    return ResultadoAutoteste(
        name=nome,
        ok=ok,
        detail=str(detalhe),
        duration_ms=int((time.monotonic() - inicio) * 1000),
    )


def _pdf_minimo() -> bytes:
    """Um PDF de uma pagina, gerado por pikepdf -- serve de insumo aos demais."""
    import pikepdf

    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(200, 200))
    buffer = io.BytesIO()
    pdf.save(buffer)
    return buffer.getvalue()


def _testar_pikepdf() -> str:
    dados = _pdf_minimo()
    import pikepdf

    with pikepdf.open(io.BytesIO(dados)) as pdf:
        return f"abriu PDF de {len(pdf.pages)} pagina, {len(dados)} bytes"


def _testar_reportlab() -> str:
    """Emite um PDF com a fonte que o relatorio usa.

    Helvetica e base-14 e nao precisa ser embutida, mas as *metricas* vem de
    dado do proprio ReportLab -- se esse dado nao for para o pacote, a emissao
    do relatorio quebra aqui e nao na frente do analista.
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=A4)
    canvas.setFont("Helvetica-Bold", 12)
    canvas.drawString(72, 720, "MetaForense — autoteste de emissão de relatório")
    canvas.setFont("Helvetica", 10)
    canvas.drawString(72, 700, "Acentuação: ção, ê, ü, ñ")
    canvas.showPage()
    canvas.save()
    tamanho = len(buffer.getvalue())
    if tamanho < 500:
        raise RuntimeError(f"PDF gerado curto demais ({tamanho} bytes)")
    return f"emitiu PDF de {tamanho} bytes com Helvetica"


def _testar_pypdfium2() -> str:
    """Rasteriza uma pagina -- depende do pdfium.dll nativo ir para o pacote."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(_pdf_minimo())
    try:
        bitmap = doc[0].render(scale=1.0)
        imagem = bitmap.to_pil()
        return f"renderizou pagina em {imagem.width}x{imagem.height}"
    finally:
        doc.close()


def _testar_pyhanko() -> str:
    """Le um PDF sem assinatura pelo leitor do pyHanko."""
    from pyhanko.pdf_utils.reader import PdfFileReader

    fluxo = io.BytesIO(_pdf_minimo())
    reader = PdfFileReader(fluxo)
    assinaturas = list(reader.embedded_signatures)
    return f"leu PDF sem assinatura ({len(assinaturas)} assinaturas)"


def autoteste_motores() -> list[ResultadoAutoteste]:
    """Exercita os motores in-process e devolve um resultado por motor."""
    return [
        _cronometrar("pikepdf (leitura/escrita)", _testar_pikepdf),
        _cronometrar("ReportLab (emissao de relatorio)", _testar_reportlab),
        _cronometrar("pypdfium2 (renderizacao)", _testar_pypdfium2),
        _cronometrar("pyHanko (leitura de assinatura)", _testar_pyhanko),
    ]
