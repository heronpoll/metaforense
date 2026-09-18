"""Rotulos com texto selecionavel.

QLabel, por padrao, nao permite selecionar nem copiar o texto. Num programa
de analise forense isso atrapalha o trabalho: o analista precisa copiar
hash, nome de produtor, data ou trecho de achado para pesquisar ou colar no
parecer. Todo rotulo que carrega dado -- nao rotulo decorativo -- deve usar
`rotulo_dado`.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

_FLAGS_SELECIONAVEL = (
    Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
)


def rotulo_dado(texto: str = "", *, quebrar_linha: bool = False) -> QLabel:
    """QLabel cujo texto pode ser selecionado e copiado (Ctrl+C)."""
    rotulo = QLabel(texto)
    rotulo.setTextInteractionFlags(_FLAGS_SELECIONAVEL)
    rotulo.setCursor(Qt.CursorShape.IBeamCursor)
    if quebrar_linha:
        rotulo.setWordWrap(True)
    return rotulo


def tornar_selecionavel(rotulo: QLabel) -> QLabel:
    """Habilita selecao/copia num QLabel ja existente."""
    rotulo.setTextInteractionFlags(_FLAGS_SELECIONAVEL)
    rotulo.setCursor(Qt.CursorShape.IBeamCursor)
    return rotulo
