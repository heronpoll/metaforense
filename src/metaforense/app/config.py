"""Configuracoes e perfis de analise (spec app/config.py, secao 9.7).

Unico ponto da aplicacao que le `config/produtores_institucionais.txt` e
injeta o conteudo no dominio (que nao faz I/O) via
`reference_lists.definir_produtores_institucionais`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from metaforense.domain.rules import reference_lists as ref
from metaforense.infra.toolchain.discovery import app_root


@dataclass(frozen=True)
class Configuracao:
    modo_diagnostico: bool = False
    secure_delete: bool = False
    timeout_por_ferramenta_segundos: float = 60.0
    timeout_global_segundos: float = 300.0


def _ler_produtores_institucionais(caminho: Path) -> frozenset[str]:
    if not caminho.is_file():
        return frozenset()
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    return frozenset(
        linha.strip() for linha in linhas if linha.strip() and not linha.strip().startswith("#")
    )


def carregar_configuracao(root: Path | None = None) -> Configuracao:
    """Carrega a configuracao e injeta a lista de produtores institucionais no dominio.

    Deve ser chamada uma vez, na inicializacao da aplicacao, antes de
    qualquer analise.
    """
    base = root if root is not None else app_root()
    produtores = _ler_produtores_institucionais(base / "config" / "produtores_institucionais.txt")
    ref.definir_produtores_institucionais(produtores)
    return Configuracao()
