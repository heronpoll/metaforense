"""Roda a analise completa de um documento pelo console, sem abrir a interface.

Serve a homologacao e calibracao: mostra os tres eixos, os achados e a
cobertura de um PDF real sem depender da UI, e opcionalmente emite os
relatorios PDF e JSON.

    .venv\\Scripts\\python.exe scripts/analisar.py "corpus_local/fatura.pdf"
    .venv\\Scripts\\python.exe scripts/analisar.py doc.pdf --tipo fatura_consumo
    .venv\\Scripts\\python.exe scripts/analisar.py doc.pdf --pdf saida.pdf

As mesmas invariantes valem aqui: o original e aberto somente leitura, os
executores so veem a copia e tudo e purgado ao final.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from metaforense.app.config import carregar_configuracao
from metaforense.app.orchestrator import Orchestrator, ResultadoAnalise
from metaforense.app.reporting.json_report import gerar_relatorio_json
from metaforense.app.reporting.pdf_report import gerar_relatorio_pdf
from metaforense.domain.model.document_type import NOME_TIPO, TipoDocumento
from metaforense.domain.model.finding import StatusRegra
from metaforense.domain.model.score import NOME_EIXO

LARGURA = 74


def _titulo(texto: str) -> str:
    return f"\n{texto}\n{'-' * min(len(texto), LARGURA)}"


def _imprimir_eixos(pacote: ResultadoAnalise) -> None:
    score = pacote.analysis.score
    print(_titulo(f"VEREDITO: {score.titulo.upper()}"))
    for eixo in score.eixos:
        nome = NOME_EIXO[eixo.eixo]
        if not eixo.avaliado:
            valor = "--"
            faixa = eixo.motivo_nao_avaliado or "nao avaliado"
        else:
            valor = str(eixo.score)
            faixa = eixo.titulo
            if eixo.parcial:
                faixa += f" (parcial: {eixo.regras_nao_avaliadas} regra(s) sem dado)"
        marca = "<<" if eixo.eixo == score.eixo_determinante else "  "
        print(f"{marca} {nome:<26} {valor:>4}   {faixa}")


def _imprimir_achados(pacote: ResultadoAnalise) -> None:
    disparados = [f for f in pacote.analysis.findings if f.status is StatusRegra.DISPARADA]
    nao_avaliadas = [f for f in pacote.analysis.findings if f.status is StatusRegra.NAO_AVALIADA]

    print(_titulo(f"Achados disparados ({len(disparados)})"))
    if not disparados:
        print("  nenhum")
    for achado in sorted(disparados, key=lambda f: f.penalty_applied):
        paginas = f" p.{','.join(str(p) for p in achado.pages)}" if achado.pages else ""
        print(f"  {achado.rule_id:<10} {achado.penalty_applied:>4}  {achado.name}{paginas}")
        print(f"             {achado.message_user}")

    cobertura = pacote.analysis.coverage
    print(_titulo("Cobertura"))
    print(f"  dominios de dado disponiveis: {cobertura.percent}%")
    print(f"  regras sem o dado de que dependem (NAO_AVALIADA): {len(nao_avaliadas)}")
    if cobertura.is_inconclusive:
        print("  ATENCAO: abaixo do limiar -- analise inconclusiva")


def _tipos_disponiveis() -> list[str]:
    return [t.value for t in TipoDocumento]


def _saida_em_utf8() -> None:
    """O console do Windows abre em cp850/cp1252 e os acentos saem trocados.

    Reconfigura stdout/stderr para UTF-8 com `errors="replace"`, para que um
    terminal que nao aceite UTF-8 degrade em vez de derrubar o processo.
    """
    for fluxo in (sys.stdout, sys.stderr):
        if isinstance(fluxo, io.TextIOWrapper):
            fluxo.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _saida_em_utf8()
    parser = argparse.ArgumentParser(
        description="Analisa um PDF pelo console e mostra os tres eixos.",
    )
    parser.add_argument("caminho", help="PDF a analisar")
    parser.add_argument(
        "--tipo",
        choices=_tipos_disponiveis(),
        default=TipoDocumento.NAO_DECLARADO.value,
        help="tipo declarado pelo analista (habilita o eixo de procedencia)",
    )
    parser.add_argument("--pdf", type=Path, help="tambem emite o relatorio PDF neste caminho")
    parser.add_argument("--json", type=Path, help="tambem emite o relatorio JSON neste caminho")
    args = parser.parse_args(argv)

    caminho = Path(args.caminho)
    if not caminho.is_file():
        print(f"arquivo nao encontrado: {caminho}", file=sys.stderr)
        return 2

    tipo = TipoDocumento(args.tipo)
    # A interface faz isso na abertura; sem a mesma chamada aqui, as regras de
    # procedencia rodariam com a lista de produtores institucionais vazia e o
    # console daria um resultado diferente do da aplicacao.
    carregar_configuracao()
    orquestrador = Orchestrator()
    pacotes: list[ResultadoAnalise] = []
    erros: list[str] = []
    orquestrador.analysis_finished.connect(pacotes.append)
    orquestrador.analysis_failed.connect(erros.append)

    print(f"Documento      {caminho.name}")
    print(f"Tipo declarado {NOME_TIPO[tipo]}")
    orquestrador.analisar(str(caminho.resolve()), tipo)

    if erros or not pacotes:
        print(erros[0] if erros else "analise nao concluiu", file=sys.stderr)
        return 1

    pacote = pacotes[0]
    try:
        _imprimir_eixos(pacote)
        _imprimir_achados(pacote)
        if args.pdf:
            print(f"\nrelatorio PDF   {gerar_relatorio_pdf(pacote, args.pdf)}")
        if args.json:
            print(f"relatorio JSON  {gerar_relatorio_json(pacote, args.json)}")
    finally:
        orquestrador.purgar_apos_relatorio()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
