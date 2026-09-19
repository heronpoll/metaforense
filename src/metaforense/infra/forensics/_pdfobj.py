"""Acesso tolerante a dicionários do pikepdf.

`pikepdf.Object` resolve chaves por `__getattr__`, o que faz o verificador de
tipos enxergar `.get` como um `Object` (não como método) e recusar a chamada.
Estes auxiliares concentram esse acesso num ponto só, tipado como `Any`, em
vez de espalhar `type: ignore` pelo código de análise.
"""

from __future__ import annotations

from typing import Any


def valor(objeto: Any, chave: str, padrao: Any = None) -> Any:
    """Lê uma chave de um dicionário PDF, devolvendo `padrao` se não existir."""
    try:
        return objeto.get(chave, padrao)
    except (AttributeError, TypeError, KeyError):
        return padrao


def valores(objeto: Any) -> list[Any]:
    """Lista os valores de um dicionário PDF; vazio se não for dicionário."""
    try:
        return list(objeto.values())
    except (AttributeError, TypeError):
        return []


def chaves(objeto: Any) -> list[str]:
    """Lista as chaves de um dicionário PDF como texto; vazio se não for dicionário."""
    try:
        return [str(k) for k in objeto.keys()]
    except (AttributeError, TypeError):
        return []


def contem(objeto: Any, chave: str) -> bool:
    try:
        return chave in objeto
    except (AttributeError, TypeError):
        return False
