#!/usr/bin/env python
"""Gera o corpus sintetico de calibracao (spec secao 20.3.1).

Fabrica ~25 documentos PDF com defeitos estruturais conhecidos -- nenhum
documento real, nenhum dado de cliente, tudo a partir de texto inventado --
e grava, para cada um, um gabarito JSON declarando a manipulacao aplicada e
as regras do catalogo (spec secao 9) que se espera que disparem.

Saida:
    corpus/alterados/<arquivo>.pdf
    corpus/gabaritos/<arquivo>.json

Uso:
    python scripts/gerar_corpus.py [--limpar]

    --limpar  remove o conteudo atual de corpus/alterados/ e
              corpus/gabaritos/ antes de gerar (por padrao, arquivos
              existentes com o mesmo nome sao apenas sobrescritos).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus_lib.scenarios import TODOS_OS_CENARIOS, Cenario  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DIR_ALTERADOS = REPO_ROOT / "corpus" / "alterados"
DIR_GABARITOS = REPO_ROOT / "corpus" / "gabaritos"


def _limpar(diretorio: Path) -> None:
    for item in diretorio.glob("*"):
        if item.is_file():
            item.unlink()


def _gravar_gabarito(cenario: Cenario) -> Path:
    gabarito = dataclasses.asdict(cenario)
    gabarito["gerado_por"] = "scripts/gerar_corpus.py"
    gabarito["gerado_em"] = datetime.now(timezone.utc).isoformat()
    destino = DIR_GABARITOS / (Path(cenario.arquivo).stem + ".json")
    destino.write_text(json.dumps(gabarito, indent=2, ensure_ascii=False), encoding="utf-8")
    return destino


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limpar",
        action="store_true",
        help="remove o conteudo atual de corpus/alterados/ e corpus/gabaritos/ antes de gerar",
    )
    args = parser.parse_args()

    DIR_ALTERADOS.mkdir(parents=True, exist_ok=True)
    DIR_GABARITOS.mkdir(parents=True, exist_ok=True)

    if args.limpar:
        _limpar(DIR_ALTERADOS)
        _limpar(DIR_GABARITOS)

    falhas: list[str] = []
    print(f"Gerando {len(TODOS_OS_CENARIOS)} documentos do corpus sintetico...\n")
    for construir in TODOS_OS_CENARIOS:
        nome_funcao = construir.__name__
        try:
            cenario = construir(DIR_ALTERADOS)
        except Exception as exc:  # noqa: BLE001 - reportado ao usuario, nao engolido
            falhas.append(f"{nome_funcao}: {exc}")
            print(f"[FALHOU]  {nome_funcao}: {exc}")
            continue
        _gravar_gabarito(cenario)
        print(f"[OK]      {cenario.arquivo:<45} {', '.join(cenario.regras_esperadas)}")

    total = len(TODOS_OS_CENARIOS)
    ok = total - len(falhas)
    print(f"\n{ok} de {total} documentos gerados com sucesso.")
    if falhas:
        print(f"{len(falhas)} cenario(s) falharam:")
        for falha in falhas:
            print(f"  - {falha}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
