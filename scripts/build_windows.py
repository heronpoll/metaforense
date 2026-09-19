"""Build do executavel Windows (spec secao 19).

    .venv\\Scripts\\python.exe scripts/build_windows.py

Passos, na ordem da spec 19.1:

1. limpeza de build/ e dist/
2. pyinstaller --onedir --windowed
3. copia de tools/ para dist/MetaForense/tools/
4. copia de config/ para dist/MetaForense/config/
5. geracao e copia de THIRD_PARTY_LICENSES.txt
6. assinatura de codigo, se houver certificado configurado
7. teste de fumaca: roda o binario com --health-check e confere retorno 0

e, por fim, o ZIP de distribuicao (spec 19.4).

`--onedir` e obrigatorio e nao ha opcao para mudar isso: e o que mantem os
DLLs do Qt substituiveis, atendendo a LGPL v3 na pratica, e o que permite que
as ferramentas embarcadas sejam executaveis a partir do disco (spec 19.2).
"""

from __future__ import annotations

import argparse
import io
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gerar_licencas import gerar as gerar_licencas  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
BUILD = RAIZ / "build"
DIST = RAIZ / "dist"
APP = DIST / "MetaForense"
EXECUTAVEL = APP / "MetaForense.exe"

NOME_APP = "MetaForense"
ENTRADA = RAIZ / "src" / "metaforense" / "__main__.py"
ICONE = RAIZ / "assets" / "metaforense.ico"

METADADOS_NECESSARIOS = ("pikepdf", "pyHanko", "pypdfium2")
"""Distribuicoes cujo `.dist-info` precisa ir para o pacote.

O health check le a versao dessas tres por `importlib.metadata.version()`, e o
PyInstaller nao copia metadado de pacote por conta propria: sem isto, as tres
aparecem como "nao instalada" na aplicacao empacotada — que foi exatamente
como o teste de fumaca falhou da primeira vez."""

VAR_CERTIFICADO = "METAFORENSE_SIGN_CERT"
"""Subject name do certificado de assinatura de codigo. Sem ele, o passo 6 e
pulado -- distribuicao interna sem certificado e um cenario previsto
(spec 19.3)."""

TIMESTAMP_URL = "http://timestamp.digicert.com"
TIMEOUT_SMOKE_SEGUNDOS = 120


class ErroDeBuild(RuntimeError):
    """Falha que impede a geracao de uma distribuicao confiavel."""


def _passo(numero: int, titulo: str) -> None:
    print(f"\n[{numero}] {titulo}")


def _rodar(comando: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        comando,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


# ---------------------------------------------------------------- passo 1


def limpar() -> None:
    for alvo in (BUILD, DIST):
        if alvo.exists():
            shutil.rmtree(alvo)
            print(f"    removido {alvo.relative_to(RAIZ)}/")
    BUILD.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- passo 2


def _pyinstaller() -> list[str]:
    """Invoca o PyInstaller pelo interpretador atual.

    Chamar `pyinstaller.exe` direto pegaria o do PATH, que pode ser de outro
    ambiente; `-m PyInstaller` garante o do `.venv` que esta rodando o build.
    """
    return [sys.executable, "-m", "PyInstaller"]


def compilar() -> None:
    if not ENTRADA.is_file():
        raise ErroDeBuild(f"ponto de entrada nao encontrado: {ENTRADA}")
    if not ICONE.is_file():
        raise ErroDeBuild(
            f"icone nao encontrado: {ICONE} — rode scripts/gerar_icone.py antes do build"
        )

    comando = [
        *_pyinstaller(),
        "--onedir",  # spec 19.2 — obrigatorio, nunca --onefile
        "--windowed",
        "--noconfirm",
        "--clean",
        "--name",
        NOME_APP,
        "--icon",
        str(ICONE),
        *[arg for dist in METADADOS_NECESSARIOS for arg in ("--copy-metadata", dist)],
        "--distpath",
        str(DIST),
        "--workpath",
        str(BUILD / "pyinstaller"),
        "--specpath",
        str(BUILD),
        str(ENTRADA),
    ]
    print(f"    {' '.join(comando[2:6])} ... {ENTRADA.name}")
    inicio = time.monotonic()
    resultado = _rodar(comando, cwd=RAIZ)
    duracao = time.monotonic() - inicio
    if resultado.returncode != 0:
        cauda = "\n".join((resultado.stdout + resultado.stderr).splitlines()[-25:])
        raise ErroDeBuild(f"pyinstaller falhou (codigo {resultado.returncode}):\n{cauda}")
    if not EXECUTAVEL.is_file():
        raise ErroDeBuild(f"pyinstaller terminou sem erro, mas {EXECUTAVEL} nao existe")
    print(f"    {EXECUTAVEL.relative_to(RAIZ)} gerado em {duracao:.0f}s")


# ------------------------------------------------------------- passos 3 e 4


def _copiar_pasta(origem: Path, destino: Path, *, obrigatoria: bool) -> None:
    if not origem.is_dir():
        if obrigatoria:
            raise ErroDeBuild(f"pasta obrigatoria ausente: {origem}")
        print(f"    AVISO: {origem.relative_to(RAIZ)}/ nao existe — nada copiado")
        return
    shutil.copytree(origem, destino, dirs_exist_ok=True)
    arquivos = sum(1 for _ in destino.rglob("*") if _.is_file())
    tamanho = sum(f.stat().st_size for f in destino.rglob("*") if f.is_file())
    print(f"    {destino.relative_to(RAIZ)}/ — {arquivos} arquivos, {tamanho / 1e6:.1f} MB")


def copiar_ferramentas() -> None:
    _copiar_pasta(RAIZ / "tools", APP / "tools", obrigatoria=True)
    exiftool = list((APP / "tools").rglob("exiftool*.exe"))
    # A distribuicao Windows do ExifTool vem como `exiftool(-k).exe`, que abre
    # uma janela interativa e trava a automacao. Se isso passar para o pacote,
    # a aplicacao distribuida congela na primeira analise.
    problemas = [e for e in exiftool if e.name.lower() != "exiftool.exe"]
    if problemas:
        raise ErroDeBuild(
            "ExifTool empacotado com nome interativo: "
            + ", ".join(p.name for p in problemas)
            + " — renomeie para exiftool.exe em tools/exiftool/ e refaca o build"
        )
    if not exiftool:
        raise ErroDeBuild("nenhum exiftool.exe encontrado em tools/ apos a copia")


def copiar_config() -> None:
    _copiar_pasta(RAIZ / "config", APP / "config", obrigatoria=True)


# ---------------------------------------------------------------- passo 5


def copiar_licencas() -> None:
    destino = gerar_licencas(APP / "THIRD_PARTY_LICENSES.txt")
    print(f"    {destino.relative_to(RAIZ)} — {destino.stat().st_size / 1024:.0f} KB")


# ---------------------------------------------------------------- passo 6


def assinar() -> None:
    certificado = os.environ.get(VAR_CERTIFICADO, "").strip()
    if not certificado:
        print(
            f"    sem certificado ({VAR_CERTIFICADO} nao definida) — passo pulado.\n"
            "    Na primeira execucao em cada maquina, o SmartScreen exibira aviso:\n"
            "    botao direito no ZIP -> Propriedades -> Desbloquear, antes de extrair."
        )
        return
    if shutil.which("signtool") is None:
        raise ErroDeBuild(
            "certificado configurado, mas signtool nao esta no PATH "
            "(vem com o Windows SDK)"
        )
    comando = [
        "signtool",
        "sign",
        "/fd",
        "SHA256",
        "/n",
        certificado,
        "/tr",
        TIMESTAMP_URL,
        "/td",
        "SHA256",
        str(EXECUTAVEL),
    ]
    resultado = _rodar(comando)
    if resultado.returncode != 0:
        raise ErroDeBuild(f"signtool falhou:\n{resultado.stdout}\n{resultado.stderr}")
    print(f"    assinado com '{certificado}' e carimbo de tempo")


# ---------------------------------------------------------------- passo 7


def teste_de_fumaca() -> None:
    """Roda o binario empacotado com --health-check e exige retorno 0.

    O executavel e --windowed, entao nao ha stdout para ler: o codigo de
    retorno e o unico sinal. 0 significa duas coisas -- as tres ferramentas
    externas foram resolvidas a partir de tools/ dentro do pacote, e os quatro
    motores in-process (pikepdf, ReportLab, pypdfium2, pyHanko) executaram de
    ponta a ponta ali dentro. A segunda metade e o que pega a falha classica
    do PyInstaller: biblioteca empacotada sem os arquivos de dado de que
    depende.
    """
    try:
        resultado = subprocess.run(
            [str(EXECUTAVEL), "--health-check"],
            capture_output=True,
            timeout=TIMEOUT_SMOKE_SEGUNDOS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ErroDeBuild(
            f"--health-check nao retornou em {TIMEOUT_SMOKE_SEGUNDOS}s — "
            "sinal classico de ferramenta abrindo janela interativa"
        ) from exc

    if resultado.returncode != 0:
        raise ErroDeBuild(
            f"--health-check retornou {resultado.returncode}: uma ferramenta de tools/ "
            "nao foi resolvida no pacote, ou um motor interno nao executou. Rode "
            "health_check.bat no repositorio para ver a lista item a item."
        )
    print("    --health-check retornou 0: ferramentas e motores operacionais no pacote")


# --------------------------------------------------------------- spec 19.4

LEIA_ME = """\
MetaForense {versao}
Analise forense de metadados e integridade de documentos PDF
Banco da Amazonia S.A. — uso interno

Como usar
---------
1. ANTES de extrair: botao direito no arquivo ZIP -> Propriedades -> marque
   "Desbloquear" (canto inferior direito) -> OK.
   Pulando este passo, o Windows bloqueia os arquivos extraidos e a aplicacao
   nao abre.
2. Extraia a pasta MetaForense inteira para onde preferir. Ela e
   autocontida: nao ha instalacao, nao ha entrada no registro.
3. Execute MetaForense.exe.

Na primeira execucao o SmartScreen pode exibir um aviso de editor
desconhecido. E esperado: esta versao nao tem certificado de assinatura de
codigo. Clique em "Mais informacoes" -> "Executar assim mesmo".

O que a aplicacao faz -- e o que nao faz
----------------------------------------
- Nao acessa a rede. Em nenhuma circunstancia, em nenhum caminho de execucao.
- Nao altera o documento analisado. Ele e aberto somente leitura e copiado;
  todas as ferramentas rodam sobre a copia.
- Nao guarda nada. Nao ha historico, banco de dados, cache nem lista de
  recentes. Apos a emissao do relatorio, tudo e apagado.
- Nao valida assinaturas digitais. Verifica a integridade do arquivo
  assinado, sem consultar cadeia de certificacao, CRL ou OCSP.
- Nao conclui se um documento e legitimo. A aplicacao levanta indicios
  tecnicos e os apresenta com sua confiabilidade; a conclusao e do analista.

Verificando a instalacao
------------------------
Pelo Prompt de Comando, dentro da pasta extraida:

    MetaForense.exe --health-check

Retorno 0 significa que as ferramentas e os motores internos responderam.

Licencas
--------
THIRD_PARTY_LICENSES.txt, nesta mesma pasta, lista todos os componentes de
terceiros distribuidos junto, suas versoes e suas licencas. As bibliotecas do
Qt ficam como arquivos separados justamente para que possam ser substituidas,
como a LGPL v3 requer.
"""


def escrever_leia_me() -> Path:
    destino = APP / "LEIA-ME.txt"
    destino.write_text(LEIA_ME.format(versao=_versao_da_aplicacao()), encoding="utf-8")
    print(f"    {destino.relative_to(RAIZ)}")
    return destino


def compactar() -> Path:
    versao = _versao_da_aplicacao()
    destino = DIST / f"MetaForense-{versao}-win64.zip"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arquivo in sorted(APP.rglob("*")):
            if arquivo.is_file():
                zf.write(arquivo, arquivo.relative_to(APP.parent))
    print(f"    {destino.relative_to(RAIZ)} — {destino.stat().st_size / 1e6:.1f} MB")
    return destino


def _versao_da_aplicacao() -> str:
    import importlib.metadata as md

    try:
        return md.version("metaforense")
    except md.PackageNotFoundError:
        return "0.0.0"


# ---------------------------------------------------------------- orquestra


def _saida_em_utf8() -> None:
    for fluxo in (sys.stdout, sys.stderr):
        if isinstance(fluxo, io.TextIOWrapper):
            fluxo.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _saida_em_utf8()
    parser = argparse.ArgumentParser(description="Gera a distribuicao Windows do MetaForense.")
    parser.add_argument(
        "--sem-zip", action="store_true", help="nao compacta dist/MetaForense/ ao final"
    )
    args = parser.parse_args(argv)

    if sys.platform != "win32":
        print("este build so roda no Windows", file=sys.stderr)
        return 2

    inicio = time.monotonic()
    try:
        _passo(1, "Limpando build/ e dist/")
        limpar()
        _passo(2, "Compilando com PyInstaller (--onedir, obrigatorio)")
        compilar()
        _passo(3, "Copiando tools/")
        copiar_ferramentas()
        _passo(4, "Copiando config/")
        copiar_config()
        _passo(5, "Gerando THIRD_PARTY_LICENSES.txt")
        copiar_licencas()
        _passo(6, "Assinatura de codigo")
        assinar()
        _passo(7, "Teste de fumaca (--health-check)")
        teste_de_fumaca()
        _passo(8, "Escrevendo LEIA-ME.txt da distribuicao")
        escrever_leia_me()
        if not args.sem_zip:
            _passo(9, "Compactando para distribuicao")
            compactar()
    except ErroDeBuild as exc:
        print(f"\nBUILD INTERROMPIDO\n{exc}", file=sys.stderr)
        return 1

    total = sum(f.stat().st_size for f in APP.rglob("*") if f.is_file())
    print(f"\nBuild concluido em {time.monotonic() - inicio:.0f}s")
    print(f"  {APP.relative_to(RAIZ)}/ — {total / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
