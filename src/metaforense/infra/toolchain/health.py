"""Health check das ferramentas forenses do nucleo (spec secoes 4.3 e 11.6).

Executa o comando de versao de cada uma das 6 ferramentas listadas na secao
11.1 da especificacao (ExifTool, qpdf, Poppler utils, pikepdf, pyHanko,
pypdfium2), com timeout de 5s para as que sao binarios externos, e relata
disponibilidade, versao, caminho e origem da resolucao. Nenhuma ausencia
bloqueia o uso da aplicacao -- este modulo so informa o estado.
"""

from __future__ import annotations

import importlib.metadata
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from metaforense.infra.toolchain.discovery import ResolvedTool, resolve_executable
from metaforense.infra.toolchain.process import run_tool_command

TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True)
class ToolCheckResult:
    """Resultado da verificacao de disponibilidade de uma ferramenta forense."""

    name: str
    available: bool
    version: str | None
    minimum_version: str
    meets_minimum: bool | None
    path: str | None
    source: str | None
    error: str | None
    duration_ms: int


def _version_tuple(version: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts) if parts else (0,)


def _meets_minimum(version: str | None, minimum: str) -> bool | None:
    if version is None:
        return None
    return _version_tuple(version) >= _version_tuple(minimum)


def _check_binary(
    *,
    name: str,
    folder: str,
    exe_name: str,
    config_key: str,
    version_argv_tail: list[str],
    version_regex: str,
    minimum_version: str,
    root: Path | None = None,
) -> ToolCheckResult:
    start = time.monotonic()
    resolved: ResolvedTool | None = resolve_executable(
        folder=folder, exe_name=exe_name, config_key=config_key, root=root
    )
    if resolved is None:
        return ToolCheckResult(
            name=name,
            available=False,
            version=None,
            minimum_version=minimum_version,
            meets_minimum=None,
            path=None,
            source=None,
            error=f"{exe_name} nao encontrado (embarcado, config/tools.json ou PATH)",
            duration_ms=int((time.monotonic() - start) * 1000),
        )

    argv = [str(resolved.executable), *version_argv_tail]
    try:
        result = run_tool_command(argv, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return ToolCheckResult(
            name=name,
            available=False,
            version=None,
            minimum_version=minimum_version,
            meets_minimum=None,
            path=str(resolved.executable),
            source=resolved.source,
            error=f"TIMEOUT ao executar {exe_name} apos {TIMEOUT_SECONDS:.0f}s",
            duration_ms=int((time.monotonic() - start) * 1000),
        )
    except OSError as exc:
        return ToolCheckResult(
            name=name,
            available=False,
            version=None,
            minimum_version=minimum_version,
            meets_minimum=None,
            path=str(resolved.executable),
            source=resolved.source,
            error=f"Falha ao executar {exe_name}: {exc}",
            duration_ms=int((time.monotonic() - start) * 1000),
        )

    duration_ms = int((time.monotonic() - start) * 1000)
    output = f"{result.stdout}\n{result.stderr}"
    match = re.search(version_regex, output)
    version = match.group(1) if match else None
    if version is None:
        return ToolCheckResult(
            name=name,
            available=False,
            version=None,
            minimum_version=minimum_version,
            meets_minimum=None,
            path=str(resolved.executable),
            source=resolved.source,
            error="Nao foi possivel interpretar a versao na saida do comando",
            duration_ms=duration_ms,
        )

    return ToolCheckResult(
        name=name,
        available=True,
        version=version,
        minimum_version=minimum_version,
        meets_minimum=_meets_minimum(version, minimum_version),
        path=str(resolved.executable),
        source=resolved.source,
        error=None,
        duration_ms=duration_ms,
    )


def _check_python_library(*, name: str, dist_name: str, minimum_version: str) -> ToolCheckResult:
    start = time.monotonic()
    try:
        version = importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        return ToolCheckResult(
            name=name,
            available=False,
            version=None,
            minimum_version=minimum_version,
            meets_minimum=None,
            path=None,
            source=None,
            error=f"Biblioteca Python '{dist_name}' nao esta instalada no ambiente",
            duration_ms=int((time.monotonic() - start) * 1000),
        )
    return ToolCheckResult(
        name=name,
        available=True,
        version=version,
        minimum_version=minimum_version,
        meets_minimum=_meets_minimum(version, minimum_version),
        path=None,
        source="biblioteca_python",
        error=None,
        duration_ms=int((time.monotonic() - start) * 1000),
    )


def check_all(root: Path | None = None) -> list[ToolCheckResult]:
    """Executa a verificacao das 6 ferramentas do nucleo (spec 11.1).

    `root` permite apontar para um diretorio de aplicacao alternativo (usado
    em testes); por padrao usa a raiz detectada automaticamente.
    """
    return [
        _check_binary(
            name="ExifTool",
            folder="exiftool",
            exe_name="exiftool.exe",
            config_key="exiftool",
            version_argv_tail=["-ver"],
            version_regex=r"(\d+\.\d+)",
            minimum_version="13.07",
            root=root,
        ),
        _check_binary(
            name="qpdf",
            folder="qpdf",
            exe_name="qpdf.exe",
            config_key="qpdf",
            version_argv_tail=["--version"],
            version_regex=r"qpdf version (\d+\.\d+\.\d+)",
            minimum_version="12.0.0",
            root=root,
        ),
        _check_binary(
            name="Poppler utils",
            folder="poppler",
            exe_name="pdfinfo.exe",
            config_key="poppler",
            version_argv_tail=["-v"],
            version_regex=r"pdfinfo version (\d+\.\d+\.\d+)",
            minimum_version="24.08.0",
            root=root,
        ),
        _check_python_library(name="pikepdf", dist_name="pikepdf", minimum_version="10.13"),
        _check_python_library(name="pyHanko", dist_name="pyHanko", minimum_version="0.36"),
        _check_python_library(name="pypdfium2", dist_name="pypdfium2", minimum_version="4.30"),
    ]
