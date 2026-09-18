"""Area temporaria de trabalho (spec secao 16.2 e 12.2)."""

from __future__ import annotations

import os
import uuid
from pathlib import Path


def area_temporaria_base() -> Path:
    """`%LOCALAPPDATA%\\MetaForense\\tmp\\` -- unica pasta de trabalho da aplicacao."""
    local_appdata = os.environ.get("LOCALAPPDATA")
    base = Path(local_appdata) if local_appdata else Path.home() / "AppData" / "Local"
    return base / "MetaForense" / "tmp"


def area_diagnostico_base() -> Path:
    local_appdata = os.environ.get("LOCALAPPDATA")
    base = Path(local_appdata) if local_appdata else Path.home() / "AppData" / "Local"
    return base / "MetaForense" / "diagnostico"


def criar_diretorio_analise() -> Path:
    """Cria `tmp/<uuid-da-analise>/`, isolado, e devolve o caminho."""
    base = area_temporaria_base()
    base.mkdir(parents=True, exist_ok=True)
    diretorio = base / str(uuid.uuid4())
    diretorio.mkdir(parents=True, exist_ok=False)
    return diretorio
