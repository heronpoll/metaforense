"""test_no_network (spec 20.2, invariante 1) -- obrigatorio a partir do MVP 1.

`socket.socket` e monkeypatched para levantar excecao; a ingestao de um
documento do corpus precisa concluir sem tentar abrir nenhum socket.

Nota: cobre a camada de intake, que ja existe. Quando o orquestrador
(app/orchestrator.py) estiver pronto, este teste deve ser estendido para
rodar a analise completa (ingestao + executores + regras + score) sob o
mesmo monkeypatch -- e o que garante a invariante fim a fim.
"""

from __future__ import annotations

import socket
from pathlib import Path

import pytest

from metaforense.domain.model.identity import OriginalPath
from metaforense.infra.intake.ingest import ingerir
from metaforense.infra.intake.purge import purgar

REPO_ROOT = Path(__file__).resolve().parents[2]
ARQUIVO_TESTE = REPO_ROOT / "corpus" / "alterados" / "stru_revisao_pagina2_alterada.pdf"


class _SocketProibidoError(Exception):
    pass


def _socket_proibido(*args: object, **kwargs: object) -> None:
    raise _SocketProibidoError("tentativa de abrir socket durante a analise")


def test_no_network_na_ingestao(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "socket", _socket_proibido)
    resultado = ingerir(OriginalPath(str(ARQUIVO_TESTE)))
    try:
        assert Path(str(resultado.working_path)).is_file()
    finally:
        purgar(resultado.working_dir)
