"""Execucao de subprocessos de ferramentas forenses externas.

Modulo minimo e compartilhado por `health.py` (verificacao de versao na
inicializacao) e pelos executores de ferramenta (MVP 2). Garante que nenhum
subprocesso abra janela de console no Windows (spec secao 9).
"""

from __future__ import annotations

import subprocess
import sys


def run_tool_command(
    argv: list[str], *, timeout: float, cwd: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Executa um comando de ferramenta externa sem abrir janela de console.

    Nao levanta excecao para retorno de processo diferente de zero -- isso e
    responsabilidade do chamador interpretar. Levanta `subprocess.TimeoutExpired`
    se o tempo limite for excedido e `OSError` se o processo nao puder ser iniciado.
    """
    creation_flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    return subprocess.run(
        argv,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        cwd=cwd,
        creationflags=creation_flags,
    )
