"""Contrato executor -> parser (spec 6.3.1). Um executor nunca levanta excecao para cima."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass

from metaforense.domain.model.analysis import ToolStatus
from metaforense.domain.model.identity import WorkingPath
from metaforense.infra.toolchain.discovery import resolve_executable
from metaforense.infra.toolchain.process import run_tool_command

TIMEOUT_PADRAO_SEGUNDOS = 60.0


@dataclass(frozen=True)
class ToolResult:
    """Resultado bruto da execucao de uma ferramenta externa (spec 6.3.1)."""

    tool: str
    version: str
    argv: tuple[str, ...]
    status: ToolStatus
    stdout: str
    stderr: str
    returncode: int | None
    duration_ms: int


def executar(
    *,
    tool: str,
    folder: str,
    exe_name: str,
    config_key: str,
    argv_tail: tuple[str, ...],
    working_path: WorkingPath,
    timeout: float = TIMEOUT_PADRAO_SEGUNDOS,
    argv_after: tuple[str, ...] = (),
) -> ToolResult:
    """Executa uma ferramenta externa sobre a copia de trabalho.

    Assinatura aceita apenas `WorkingPath` (invariante 3) -- imposto por
    tipo e verificado por mypy --strict. `argv_after` acrescenta argumentos
    depois do caminho do arquivo (ex.: o "-" de saida do pdftotext).
    """
    start = time.monotonic()
    resolved = resolve_executable(folder=folder, exe_name=exe_name, config_key=config_key)
    if resolved is None:
        return ToolResult(
            tool=tool,
            version="",
            argv=(),
            status=ToolStatus.NOT_AVAILABLE,
            stdout="",
            stderr="",
            returncode=None,
            duration_ms=int((time.monotonic() - start) * 1000),
        )

    argv = (str(resolved.executable), *argv_tail, str(working_path), *argv_after)
    try:
        result = run_tool_command(list(argv), timeout=timeout)
    except subprocess.TimeoutExpired:
        return ToolResult(
            tool=tool,
            version="",
            argv=argv,
            status=ToolStatus.TIMEOUT,
            stdout="",
            stderr="",
            returncode=None,
            duration_ms=int((time.monotonic() - start) * 1000),
        )
    except OSError as exc:
        return ToolResult(
            tool=tool,
            version="",
            argv=argv,
            status=ToolStatus.FAILED,
            stdout="",
            stderr=str(exc),
            returncode=None,
            duration_ms=int((time.monotonic() - start) * 1000),
        )

    duration_ms = int((time.monotonic() - start) * 1000)
    status = ToolStatus.OK if result.returncode == 0 else ToolStatus.FAILED
    return ToolResult(
        tool=tool,
        version="",
        argv=argv,
        status=status,
        stdout=result.stdout,
        stderr=result.stderr,
        returncode=result.returncode,
        duration_ms=duration_ms,
    )
