"""Relatorio JSON para integracao e reprocessamento (spec 13.1).

Serializa o resultado inteiro -- identidade, cobertura, achados, score e
trilha. Nao inclui texto de documento (invariante 7): o MND so guarda hash e
geometria de texto, e e isso que sai aqui.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from metaforense.app.orchestrator import ResultadoAnalise


def _serializar(valor: Any) -> Any:
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, Path):
        return str(valor)
    if dataclasses.is_dataclass(valor) and not isinstance(valor, type):
        return {k: _serializar(v) for k, v in dataclasses.asdict(valor).items()}
    if isinstance(valor, dict):
        return {str(k): _serializar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializar(v) for v in valor]
    return valor


def gerar_relatorio_json(
    pacote: ResultadoAnalise, destino: Path, *, observacoes_analista: str = ""
) -> Path:
    """Gera o relatorio JSON e devolve o caminho escrito."""
    analise = pacote.analysis
    documento = {
        "document": _serializar(analise.document),
        "coverage": _serializar(analise.coverage),
        "score": _serializar(analise.score),
        "findings": _serializar(analise.findings),
        "tools": _serializar(analise.tools),
        "mnd": _serializar(analise.mnd),
        "observacoes_analista": observacoes_analista,
        "generated_at": analise.generated_at.isoformat(),
        "app_version": analise.app_version,
    }
    destino.write_text(
        json.dumps(documento, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return destino
