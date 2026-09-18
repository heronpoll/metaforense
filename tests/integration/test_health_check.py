"""Teste de integracao do health check contra as ferramentas reais embarcadas.

Diferente de tests/unit/test_toolchain_discovery.py, este teste depende do
conteudo real de tools/ no repositorio (spec 16.1) -- ExifTool, qpdf e
Poppler precisam estar instalados conforme SETUP_GUIDE.md, e as bibliotecas
Python do MVP 0 precisam estar no ambiente (pyproject.toml).
"""

from __future__ import annotations

from metaforense.infra.toolchain.health import check_all

ESPERADAS = {"ExifTool", "qpdf", "Poppler utils", "pikepdf", "pyHanko", "pypdfium2"}


def test_seis_ferramentas_verificadas() -> None:
    results = check_all()
    assert {r.name for r in results} == ESPERADAS


def test_todas_disponiveis_no_ambiente_de_desenvolvimento() -> None:
    """Criterio de aceite do MVP 0: health_check.py reporta 6/6 com versoes."""
    results = check_all()
    indisponiveis = [r for r in results if not r.available]
    assert not indisponiveis, f"Ferramentas indisponiveis: {indisponiveis}"


def test_todas_atendem_a_versao_minima() -> None:
    results = check_all()
    abaixo_do_minimo = [r for r in results if r.meets_minimum is False]
    assert not abaixo_do_minimo, f"Versoes abaixo do minimo: {abaixo_do_minimo}"


def test_ferramenta_ausente_nao_derruba_a_verificacao(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Uma raiz sem tools/ nem config/ nao deve lancar excecao -- so reporta indisponibilidade."""
    results = check_all(root=tmp_path)
    assert len(results) == len(ESPERADAS)
    binarios = [r for r in results if r.source != "biblioteca_python"]
    assert all(not r.available for r in binarios)
