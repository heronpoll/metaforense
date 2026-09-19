"""Gera assets/metaforense.ico a partir da paleta BASA (spec secao 4.11).

O .ico fica versionado -- este script existe para que ele seja reproduzivel e
possa ser regerado se a marca mudar, nao para rodar a cada build.

    .venv\\Scripts\\python.exe scripts/gerar_icone.py

Desenha em 256x256 e reduz para cada tamanho embutido no .ico. O simbolo e uma
folha de documento sob uma lente: e o que a aplicacao faz, e sobrevive a
reducao para 16x16, onde qualquer detalhe menor vira borrao.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "assets" / "metaforense.ico"

VERDE_ESCURO = (0x00, 0x3C, 0x2D, 255)
VERDE_CLARO = (0x00, 0xE1, 0x2D, 255)
PAPEL = (0xFF, 0xFF, 0xFF, 255)
PAPEL_SOMBRA = (0xDD, 0xE2, 0xD8, 255)

LADO = 256
TAMANHOS = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def _desenhar() -> Image.Image:
    img = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Fundo: quadrado de cantos arredondados no verde escuro da marca.
    d.rounded_rectangle([0, 0, LADO - 1, LADO - 1], radius=52, fill=VERDE_ESCURO)

    # Folha de documento, deslocada para a esquerda para abrir espaco a lente.
    folha = [52, 46, 160, 196]
    d.rounded_rectangle(folha, radius=10, fill=PAPEL)
    # Linhas de texto -- so tres, e as duas de cima bem espacadas, para que
    # ainda se leia como "documento" depois da reducao.
    for topo in (78, 106, 134):
        d.rounded_rectangle([70, topo, 142, topo + 9], radius=4, fill=PAPEL_SOMBRA)

    # Lente sobre a folha, no verde claro da marca: contraste alto contra os
    # dois fundos (papel branco e verde escuro), entao o circulo nunca some.
    centro, raio = (162, 150), 54
    caixa = [centro[0] - raio, centro[1] - raio, centro[0] + raio, centro[1] + raio]
    d.ellipse(caixa, fill=VERDE_ESCURO, outline=VERDE_CLARO, width=16)
    d.line([196, 184, 226, 214], fill=VERDE_CLARO, width=20)

    return img


def main() -> int:
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    imagem = _desenhar()
    imagem.save(DESTINO, format="ICO", sizes=TAMANHOS)
    print(f"icone gerado: {DESTINO} ({DESTINO.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
