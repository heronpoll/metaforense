"""Ponto de entrada da aplicacao MetaForense.

Uso:
    python -m metaforense              abre a interface grafica
    python -m metaforense --health-check   verifica as ferramentas e sai (usado no build)
"""

from __future__ import annotations

import sys


def _health_check() -> int:
    from metaforense.infra.diagnostics.selftest import autoteste_motores
    from metaforense.infra.toolchain.health import check_all

    resultados = check_all()
    for r in resultados:
        estado = "OK" if r.available else "INDISPONIVEL"
        print(f"[{estado}] {r.name}: {r.version or r.error}")
    disponiveis = sum(1 for r in resultados if r.available)
    print(f"Ferramentas de analise: {disponiveis} de {len(resultados)} disponiveis")

    # A verificacao acima le a versao declarada das bibliotecas; esta exercita
    # cada motor de ponta a ponta. No executavel empacotado, a diferenca entre
    # as duas e o que separa "a biblioteca foi junto" de "ela funciona".
    motores = autoteste_motores()
    for m in motores:
        estado = "OK" if m.ok else "FALHOU"
        print(f"[{estado}] {m.name}: {m.detail} ({m.duration_ms} ms)")
    motores_ok = sum(1 for m in motores if m.ok)
    print(f"Motores internos: {motores_ok} de {len(motores)} operacionais")

    tudo_ok = disponiveis == len(resultados) and motores_ok == len(motores)
    return 0 if tudo_ok else 1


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
