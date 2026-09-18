"""Auxiliares puros compartilhados pelos modulos de regra."""

from __future__ import annotations

from datetime import datetime


def segundos_entre(a: datetime | None, b: datetime | None) -> float | None:
    """Diferenca em segundos (a - b), ou None se qualquer lado estiver ausente."""
    if a is None or b is None:
        return None
    return (a - b).total_seconds()


BBox = tuple[float, float, float, float]


def area_sobreposicao(a: BBox, b: BBox) -> float:
    """Area de intersecao entre dois retangulos [x0, y0, x1, y1]."""
    x0 = max(a[0], b[0])
    y0 = max(a[1], b[1])
    x1 = min(a[2], b[2])
    y1 = min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return (x1 - x0) * (y1 - y0)


def area(bbox: BBox) -> float:
    return max(0.0, bbox[2] - bbox[0]) * max(0.0, bbox[3] - bbox[1])


def fracao_sobreposta(menor: BBox, maior: BBox) -> float:
    """Fracao da area de `menor` que esta coberta por `maior` (0.0 a 1.0)."""
    area_menor = area(menor)
    if area_menor <= 0:
        return 0.0
    return area_sobreposicao(menor, maior) / area_menor
