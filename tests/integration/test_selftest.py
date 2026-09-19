"""Autoteste dos motores in-process (spec 19.1, passo 7).

Estes testes rodam no ambiente de desenvolvimento, onde tudo esta instalado e
obviamente funciona. O valor deles nao esta aqui: esta em garantir que o
autoteste continue exercitando os motores de verdade, para que, quando rodar
dentro do executavel empacotado, uma biblioteca que foi para o pacote sem seus
arquivos de dado seja pega no build e nao na mesa do analista.
"""

from __future__ import annotations

from metaforense.infra.diagnostics.selftest import ResultadoAutoteste, autoteste_motores


def _por_nome(resultados: list[ResultadoAutoteste], prefixo: str) -> ResultadoAutoteste:
    return next(r for r in resultados if r.name.startswith(prefixo))


def test_todos_os_motores_respondem() -> None:
    resultados = autoteste_motores()
    falhas = [f"{r.name}: {r.detail}" for r in resultados if not r.ok]
    assert not falhas, "motores com falha: " + "; ".join(falhas)


def test_cobre_os_quatro_motores_in_process() -> None:
    """Se um motor for acrescentado a aplicacao, ele precisa entrar aqui tambem."""
    nomes = {r.name.split(" ")[0] for r in autoteste_motores()}
    assert nomes == {"pikepdf", "ReportLab", "pypdfium2", "pyHanko"}


def test_reportlab_emite_pdf_de_tamanho_plausivel() -> None:
    """O detalhe precisa provar emissao, nao so ausencia de excecao."""
    resultado = _por_nome(autoteste_motores(), "ReportLab")
    assert resultado.ok
    assert "emitiu PDF" in resultado.detail


def test_pypdfium2_rasteriza_de_fato() -> None:
    resultado = _por_nome(autoteste_motores(), "pypdfium2")
    assert resultado.ok
    assert "renderizou pagina em" in resultado.detail


def test_autoteste_relata_falha_em_vez_de_levantar(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Um motor quebrado vira resultado `ok=False`, nunca excecao que derruba o processo."""
    import metaforense.infra.diagnostics.selftest as st

    def _explode() -> str:
        raise RuntimeError("pdfium.dll ausente")

    monkeypatch.setattr(st, "_testar_pypdfium2", _explode)
    resultados = st.autoteste_motores()
    quebrado = _por_nome(resultados, "pypdfium2")
    assert not quebrado.ok
    assert "pdfium.dll ausente" in quebrado.detail
