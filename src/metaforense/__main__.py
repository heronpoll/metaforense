"""Ponto de entrada da aplicacao MetaForense.

Uso:
    python -m metaforense              abre a interface grafica
    python -m metaforense --health-check   verifica as ferramentas e sai (usado no build)
"""

from __future__ import annotations

import sys


def _health_check() -> int:
    from metaforense.infra.toolchain.health import check_all

    resultados = check_all()
    for r in resultados:
        estado = "OK" if r.available else "INDISPONIVEL"
        print(f"[{estado}] {r.name}: {r.version or r.error}")
    disponiveis = sum(1 for r in resultados if r.available)
    print(f"Ferramentas de analise: {disponiveis} de {len(resultados)} disponiveis")
    return 0 if disponiveis == len(resultados) else 1


def main() -> int:
    if "--health-check" in sys.argv:
        return _health_check()

    from PySide6.QtWidgets import QApplication

    from metaforense.ui.main_window import JanelaPrincipal

    app = QApplication(sys.argv)
    app.setApplicationName("MetaForense")
    janela = JanelaPrincipal()
    janela.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
