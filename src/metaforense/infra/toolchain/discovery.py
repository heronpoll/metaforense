"""Descoberta do caminho de ferramentas forenses externas (spec secao 11.6).

Ordem de resolucao, para cada ferramenta:

1. `tools/<ferramenta>/` dentro do diretorio da aplicacao (modo empacotado ou
   desenvolvimento, buscado recursivamente para tolerar o layout de cada
   distribuicao de terceiro, ex.: `tools/qpdf/bin/qpdf.exe`);
2. caminho definido em `config/tools.json`;
3. `PATH` do sistema.

Nenhuma ausencia bloqueia o uso da aplicacao -- este modulo apenas informa o
que encontrou; a decisao de como reagir e de quem chama.
"""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ResolvedTool:
    """Caminho de um executavel de ferramenta forense e a origem da resolucao."""

    executable: Path
    source: str  # "embarcado" | "config" | "path"


def app_root() -> Path:
    """Diretorio raiz da aplicacao: onde `tools/` e `config/` residem.

    Em modo empacotado (PyInstaller `--onedir`), e o diretorio do executavel.
    Em modo de desenvolvimento, e a raiz do repositorio, calculada a partir
    deste arquivo (`src/metaforense/infra/toolchain/discovery.py`).
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[4]


def _search_embedded(tools_root: Path, folder: str, exe_name: str) -> Path | None:
    base = tools_root / folder
    if not base.is_dir():
        return None
    matches = sorted(base.rglob(exe_name))
    return matches[0] if matches else None


def _read_config_override(config_path: Path, key: str) -> Path | None:
    if not config_path.is_file():
        return None
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    value = data.get(key)
    if not value:
        return None
    candidate = Path(value)
    return candidate if candidate.is_file() else None


def resolve_executable(
    *, folder: str, exe_name: str, config_key: str, root: Path | None = None
) -> ResolvedTool | None:
    """Resolve o caminho de um executavel de ferramenta forense.

    `folder` e o nome da subpasta em `tools/` (ex.: "exiftool", "qpdf", "poppler").
    `exe_name` e o nome de arquivo procurado (ex.: "qpdf.exe").
    `config_key` e a chave correspondente em `config/tools.json`.
    Devolve `None` quando a ferramenta nao foi encontrada em nenhuma das tres origens.
    """
    base = root if root is not None else app_root()

    embedded = _search_embedded(base / "tools", folder, exe_name)
    if embedded is not None:
        return ResolvedTool(executable=embedded, source="embarcado")

    config_override = _read_config_override(base / "config" / "tools.json", config_key)
    if config_override is not None:
        return ResolvedTool(executable=config_override, source="config")

    on_path = shutil.which(exe_name)
    if on_path is not None:
        return ResolvedTool(executable=Path(on_path), source="path")

    return None
