"""Gera THIRD_PARTY_LICENSES.txt para a distribuicao (spec secao 19.1, passo 5).

Percorre o fecho de dependencias de runtime da aplicacao (nao as de
desenvolvimento) pelos metadados instalados, e para cada uma registra nome,
versao, licenca e o texto integral da licenca quando o pacote o distribui.
Acrescenta uma secao escrita a mao para as ferramentas forenses embarcadas em
`tools/`, que nao sao pacotes Python e por isso nao tem metadado nenhum.

    .venv\\Scripts\\python.exe scripts/gerar_licencas.py

O arquivo NAO e versionado: ele e gerado no build e copiado para
`dist/MetaForense/`. Regerar a cada build e o que mantem as versoes exatas do
que foi de fato distribuido.
"""

from __future__ import annotations

import importlib.metadata as md
from pathlib import Path

from packaging.requirements import Requirement

RAIZ = Path(__file__).resolve().parents[1]
DISTRIBUICAO_RAIZ = "metaforense"

CABECALHO = """\
MetaForense — Licencas de terceiros
===================================

Este arquivo lista os componentes de terceiros distribuidos junto com a
aplicacao, suas versoes exatas e suas licencas.

Aviso sobre a LGPL (Qt / PySide6)
---------------------------------
A aplicacao e distribuida em modo --onedir justamente para atender a LGPL v3
na pratica: as bibliotecas do Qt ficam como arquivos separados dentro da pasta
da aplicacao e podem ser substituidas por versoes proprias do usuario, sem
recompilar o MetaForense. Nenhum codigo do Qt foi modificado.

Ferramentas externas
--------------------
As ferramentas forenses em tools/ sao programas independentes, executados como
subprocessos. Elas nao sao vinculadas ao codigo da aplicacao nem compartilham
seu espaco de enderecamento; sao distribuidas sem modificacao, cada uma sob a
sua propria licenca, listada na secao correspondente.
"""

FERRAMENTAS_EMBARCADAS = (
    (
        "ExifTool",
        "Perl Artistic License / GNU GPL v1 ou posterior (a escolha do usuario)",
        "https://exiftool.org/",
        "Phil Harvey. Executado como subprocesso para leitura de metadados.",
    ),
    (
        "qpdf",
        "Apache License 2.0",
        "https://qpdf.sourceforge.io/",
        "Jay Berkenbilt. Executado como subprocesso para inspecao estrutural do PDF.",
    ),
    (
        "Poppler (pdffonts, pdfimages, pdftotext)",
        "GNU General Public License v2.0 ou posterior",
        "https://poppler.freedesktop.org/",
        (
            "Distribuido sem modificacao e executado como subprocesso — programas "
            "separados, nao vinculados ao codigo da aplicacao."
        ),
    ),
)

_SEPARADOR = "=" * 78
_LIMITE_TEXTO_LICENCA = 40_000
"""Corta textos absurdamente longos (pypdfium2 embute o aviso do Chromium
inteiro). O arquivo precisa continuar legivel para quem vai conferi-lo."""


def _nome_normalizado(nome: str) -> str:
    return nome.lower().replace("_", "-").replace(".", "-")


def _dependencias_de_runtime(raiz: str) -> list[md.Distribution]:
    """Fecho de dependencias de runtime, em ordem alfabetica e sem repeticao.

    Requisitos marcados para um extra (`extra == "dev"`) ficam de fora: eles
    nao vao para a distribuicao. Um requisito opcional que nao esteja
    instalado tambem e ignorado, em vez de derrubar o build.
    """
    raiz_chave = _nome_normalizado(raiz)
    encontradas: dict[str, md.Distribution] = {}
    processados: set[str] = set()
    fila = [raiz]
    while fila:
        atual = fila.pop()
        chave = _nome_normalizado(atual)
        if chave in processados:
            continue
        processados.add(chave)
        try:
            dist = md.distribution(atual)
        except md.PackageNotFoundError:
            continue
        if chave != raiz_chave:
            encontradas[chave] = dist
        for bruto in dist.requires or []:
            req = Requirement(bruto)
            if req.marker is not None and not req.marker.evaluate({"extra": ""}):
                continue
            fila.append(req.name)
    return sorted(encontradas.values(), key=lambda d: _nome_normalizado(d.metadata["Name"]))


def _licenca_declarada(dist: md.Distribution) -> str:
    meta = dist.metadata
    expressao = meta.get("License-Expression")
    if expressao:
        return str(expressao).strip()
    classificadores = [
        c.split("::")[-1].strip()
        for c in (meta.get_all("Classifier") or [])
        if str(c).startswith("License ::")
    ]
    if classificadores:
        return ", ".join(classificadores)
    declarada = (meta.get("License") or "").strip()
    if declarada and "\n" not in declarada:
        return declarada
    return "ver texto da licenca abaixo" if declarada else "nao declarada"


def _textos_de_licenca(dist: md.Distribution) -> list[tuple[str, str]]:
    """Textos de licenca que o pacote distribui, como (nome do arquivo, conteudo)."""
    alvos = []
    for arquivo in dist.files or []:
        nome = Path(str(arquivo)).name.upper()
        if not (nome.startswith("LICENSE") or nome.startswith("COPYING")):
            continue
        if Path(nome).suffix.lower() in {".py", ".pyc"}:
            continue
        alvos.append(arquivo)

    textos: list[tuple[str, str]] = []
    for arquivo in sorted(alvos, key=lambda a: str(a))[:4]:
        # PackagePath.read_text nao aceita `errors`, entao a leitura vai pelo
        # caminho concreto: licencas com acento em latin-1 sao comuns e nao
        # podem derrubar o build.
        try:
            concreto = Path(str(arquivo.locate()))
            conteudo = concreto.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError):
            continue
        conteudo = conteudo.strip()
        if not conteudo:
            continue
        if len(conteudo) > _LIMITE_TEXTO_LICENCA:
            conteudo = (
                conteudo[:_LIMITE_TEXTO_LICENCA]
                + f"\n\n[texto truncado — original completo em {arquivo} no pacote instalado]"
            )
        textos.append((str(arquivo), conteudo))
    return textos


def _secao_pacote(dist: md.Distribution) -> str:
    nome = dist.metadata["Name"]
    linhas = [_SEPARADOR, f"{nome} {dist.version}", _SEPARADOR, ""]
    linhas.append(f"Licenca: {_licenca_declarada(dist)}")
    url = dist.metadata.get("Home-page") or ""
    if not url:
        for projeto in dist.metadata.get_all("Project-URL") or []:
            if "," in str(projeto):
                url = str(projeto).split(",", 1)[1].strip()
                break
    if url:
        linhas.append(f"Origem:  {url}")
    linhas.append("")

    textos = _textos_de_licenca(dist)
    if not textos:
        linhas.append(
            "Este pacote nao distribui o texto da licenca junto com os metadados; "
            "consulte a origem acima."
        )
        linhas.append("")
    for caminho, conteudo in textos:
        linhas.append(f"--- {caminho} ---")
        linhas.append(conteudo)
        linhas.append("")
    return "\n".join(linhas)


def _secao_ferramentas() -> str:
    linhas = [_SEPARADOR, "Ferramentas forenses embarcadas (tools/)", _SEPARADOR, ""]
    for nome, licenca, url, nota in FERRAMENTAS_EMBARCADAS:
        linhas.extend([nome, f"  Licenca: {licenca}", f"  Origem:  {url}", f"  {nota}", ""])
    linhas.append(
        "O texto integral de cada uma acompanha a propria ferramenta, dentro da\n"
        "sua subpasta em tools/."
    )
    linhas.append("")
    return "\n".join(linhas)


def gerar(destino: Path) -> Path:
    """Escreve o THIRD_PARTY_LICENSES.txt em `destino` e devolve o caminho."""
    distribuicoes = _dependencias_de_runtime(DISTRIBUICAO_RAIZ)
    partes = [CABECALHO, "", _secao_ferramentas()]
    partes.extend(_secao_pacote(d) for d in distribuicoes)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(partes), encoding="utf-8")
    return destino


def main() -> int:
    destino = gerar(RAIZ / "build" / "THIRD_PARTY_LICENSES.txt")
    distribuicoes = _dependencias_de_runtime(DISTRIBUICAO_RAIZ)
    print(f"{destino} ({destino.stat().st_size} bytes, {len(distribuicoes)} pacotes)")
    for d in distribuicoes:
        print(f"  {d.metadata['Name']:<24} {d.version:<14} {_licenca_declarada(d)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
