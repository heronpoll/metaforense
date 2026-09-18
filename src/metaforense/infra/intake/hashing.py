"""Calculo de hash de arquivo (spec 12.1)."""

from __future__ import annotations

import hashlib
from pathlib import Path

_TAMANHO_BLOCO = 1024 * 1024  # 1 MiB


def calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(_TAMANHO_BLOCO), b""):
            h.update(bloco)
    return h.hexdigest()


def calcular_sha1(caminho: Path) -> str:
    h = hashlib.sha1()  # noqa: S324 -- exigido pela spec junto ao SHA-256, nao para seguranca
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(_TAMANHO_BLOCO), b""):
            h.update(bloco)
    return h.hexdigest()
