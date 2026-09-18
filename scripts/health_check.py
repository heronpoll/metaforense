#!/usr/bin/env python
"""Verifica a disponibilidade das ferramentas forenses do nucleo do MetaForense.

Executa o comando de versao de cada uma das 6 ferramentas (spec secao 11.1) e
imprime um relatorio legivel. Devolve codigo de saida 0 quando as 6 estao
disponiveis, 1 caso contrario. Uso previsto: verificacao de ambiente (MVP 0)
e diagnostico manual -- nao reflete o comportamento da aplicacao em si, que
nunca bloqueia o uso por ferramenta ausente (spec 4.3).

Uso:
    python scripts/health_check.py
"""

from __future__ import annotations

from metaforense.infra.toolchain.health import ToolCheckResult, check_all


def _format_result(result: ToolCheckResult) -> str:
    if not result.available:
        return f"[INDISPONIVEL] {result.name:<16} {result.error}"

    aviso = ""
    if result.meets_minimum is False:
        aviso = f"  ATENCAO: versao abaixo do minimo exigido ({result.minimum_version})"

    origem = f" ({result.source})" if result.source else ""
    caminho = f"  {result.path}" if result.path else ""
    return f"[OK]           {result.name:<16} versao {result.version}{origem}{caminho}{aviso}"


def main() -> int:
    results = check_all()

    print("MetaForense - verificacao de ferramentas forenses\n")
    for result in results:
        print(_format_result(result))

    disponiveis = sum(1 for r in results if r.available)
    total = len(results)
    print(f"\nFerramentas de analise: {disponiveis} de {total} disponiveis")

    return 0 if disponiveis == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
