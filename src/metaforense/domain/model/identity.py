"""Identidade do documento e tipos de caminho (spec secao 7.2 e 6.3.2).

`OriginalPath` e `WorkingPath` sao tipos distintos por construcao -- nenhuma
relacao de subtipo entre eles -- para que `mypy --strict` rejeite qualquer
executor que aceite `OriginalPath`, impondo por tipo a invariante 3: nenhum
executor recebe o caminho do arquivo original.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


class OriginalPath(str):
    """Caminho do arquivo do usuario. Nunca passado a um executor."""

    __slots__ = ()


class WorkingPath(str):
    """Caminho da copia de trabalho isolada. Unico caminho aceito por executores."""

    __slots__ = ()


@dataclass(frozen=True)
class DocumentIdentity:
    """Identificacao do documento analisado (spec 7.2)."""

    file_name: str
    size_bytes: int
    sha256: str
    sha1: str
    ntfs_created: datetime | None
    ntfs_modified: datetime | None
    analyzed_at: datetime
    integrity_confirmed: bool
