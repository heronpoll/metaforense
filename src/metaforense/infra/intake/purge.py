"""Purga garantida (spec secao 12.2, 12.3; invariante 4: nada e persistido)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from metaforense.infra.intake.paths import area_temporaria_base


def purgar(diretorio: Path, *, secure_delete: bool = False) -> None:
    """Remove o diretorio de trabalho de uma analise. Idempotente -- nunca levanta se ja sumiu."""
    if not diretorio.exists():
        return
    if secure_delete:
        _sobrescrever_arquivos(diretorio)
    shutil.rmtree(diretorio, ignore_errors=True)


def _sobrescrever_arquivos(diretorio: Path) -> None:
    for caminho in diretorio.rglob("*"):
        if not caminho.is_file():
            continue
        try:
            tamanho = caminho.stat().st_size
            with open(caminho, "r+b") as f:
                f.write(b"\x00" * tamanho)
                f.flush()
                os.fsync(f.fileno())
        except OSError:
            continue


def varrer_orfaos() -> int:
    """Remove diretorios de analise remanescentes de um encerramento abrupto (spec FA-06).

    Chamado na inicializacao da aplicacao, antes de qualquer nova analise.
    """
    base = area_temporaria_base()
    if not base.is_dir():
        return 0
    removidos = 0
    for item in base.iterdir():
        if item.is_dir():
            shutil.rmtree(item, ignore_errors=True)
            removidos += 1
    return removidos
