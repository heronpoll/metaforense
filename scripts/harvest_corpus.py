#!/usr/bin/env python
"""Roda as ferramentas forenses sobre todo o corpus e salva a saida bruta.

Cobre os comandos de linha de comando da spec secao 11.2 (ExifTool, qpdf,
Poppler utils) sobre cada arquivo de `corpus/limpos/` e `corpus/alterados/`.
Nao inclui pikepdf/pyHanko/pypdfium2 aqui -- esses sao usados via API Python,
nao produzem "saida bruta" de linha de comando, e serao consumidos
diretamente pelo normalizador (MVP 2) e pelo extrator interno de revisoes
(MVP 4).

Cada falha de ferramenta (timeout, retorno != 0, ausencia) e registrada no
manifesto por arquivo -- nunca interrompe o processamento dos demais
arquivos nem levanta excecao nao tratada, que e o criterio de aceite do
MVP 0 para este script.

Saida:
    corpus/harvest/<nome-do-arquivo-sem-extensao>/
        exiftool.json
        qpdf_check.txt
        qpdf_objects.json
        qpdf_xref.txt
        pdfinfo.txt
        pdffonts.txt
        pdfimages.txt
        pdftotext_bbox.txt
        pdftoppm_p1.png       (se a renderizacao da pagina 1 for possivel)
        _manifesto.json       (status, retorno e duracao de cada comando)

Uso:
    python scripts/harvest_corpus.py [--limpar]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metaforense.infra.toolchain.discovery import resolve_executable  # noqa: E402
from metaforense.infra.toolchain.process import run_tool_command  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DIR_LIMPOS = REPO_ROOT / "corpus" / "limpos"
DIR_ALTERADOS = REPO_ROOT / "corpus" / "alterados"
DIR_HARVEST = REPO_ROOT / "corpus" / "harvest"

TIMEOUT_SEGUNDOS = 60.0


@dataclass
class ResultadoComando:
    comando: str
    status: str  # "ok" | "retorno_nao_zero" | "timeout" | "ferramenta_indisponivel" | "erro"
    returncode: int | None
    duration_ms: int
    detalhe: str | None = None


def _executar(
    *, nome_comando: str, argv: list[str] | None, saida: Path, arquivo_proprio: bool = False
) -> ResultadoComando:
    """Executa um comando e grava sua saida.

    Por padrao, `saida` recebe o stdout do comando (texto). Quando
    `arquivo_proprio` e verdadeiro, o proprio comando escreve o arquivo em
    `saida` (caso do pdftoppm, que nao imprime a imagem em stdout) -- so
    verificamos que o arquivo apareceu.
    """
    if argv is None:
        return ResultadoComando(
            comando=nome_comando, status="ferramenta_indisponivel", returncode=None,
            duration_ms=0, detalhe="executavel nao encontrado",
        )

    saida.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    try:
        result = run_tool_command(argv, timeout=TIMEOUT_SEGUNDOS)
    except subprocess.TimeoutExpired:
        duration_ms = int((time.monotonic() - start) * 1000)
        return ResultadoComando(
            comando=nome_comando, status="timeout", returncode=None, duration_ms=duration_ms,
            detalhe=f"excedeu {TIMEOUT_SEGUNDOS:.0f}s",
        )
    except OSError as exc:
        duration_ms = int((time.monotonic() - start) * 1000)
        return ResultadoComando(
            comando=nome_comando, status="erro", returncode=None, duration_ms=duration_ms,
            detalhe=str(exc),
        )

    duration_ms = int((time.monotonic() - start) * 1000)

    if arquivo_proprio:
        if not saida.is_file():
            return ResultadoComando(
                comando=nome_comando, status="erro", returncode=result.returncode,
                duration_ms=duration_ms, detalhe="arquivo de saida esperado nao foi criado",
            )
        status = "ok" if result.returncode == 0 else "retorno_nao_zero"
        return ResultadoComando(
            comando=nome_comando, status=status, returncode=result.returncode,
            duration_ms=duration_ms,
        )

    cabecalho = ""
    if result.returncode != 0:
        cabecalho = (
            f"[returncode={result.returncode}]\n--- stderr ---\n{result.stderr}\n--- stdout ---\n"
        )
    saida.write_text(cabecalho + result.stdout, encoding="utf-8")

    status = "ok" if result.returncode == 0 else "retorno_nao_zero"
    return ResultadoComando(
        comando=nome_comando, status=status, returncode=result.returncode, duration_ms=duration_ms
    )


def _resolver(folder: str, exe_name: str, config_key: str) -> str | None:
    resolved = resolve_executable(folder=folder, exe_name=exe_name, config_key=config_key)
    return str(resolved.executable) if resolved is not None else None


def coletar_um_arquivo(pdf_path: Path, destino: Path) -> dict[str, ResultadoComando]:
    """Roda todos os comandos sobre um unico PDF e grava a saida bruta em `destino`."""
    exiftool = _resolver("exiftool", "exiftool.exe", "exiftool")
    qpdf = _resolver("qpdf", "qpdf.exe", "qpdf")
    pdfinfo = _resolver("poppler", "pdfinfo.exe", "poppler")
    pdffonts = _resolver("poppler", "pdffonts.exe", "poppler")
    pdfimages = _resolver("poppler", "pdfimages.exe", "poppler")
    pdftotext = _resolver("poppler", "pdftotext.exe", "poppler")
    pdftoppm = _resolver("poppler", "pdftoppm.exe", "poppler")

    resultados: dict[str, ResultadoComando] = {}

    resultados["exiftool"] = _executar(
        nome_comando="exiftool -j -a -G1 -struct",
        argv=(
            [exiftool, "-j", "-a", "-G1", "-struct", "-api", "largefilesupport=1", str(pdf_path)]
            if exiftool
            else None
        ),
        saida=destino / "exiftool.json",
    )
    resultados["qpdf_check"] = _executar(
        nome_comando="qpdf --check",
        argv=[qpdf, "--check", str(pdf_path)] if qpdf else None,
        saida=destino / "qpdf_check.txt",
    )
    resultados["qpdf_objects"] = _executar(
        nome_comando="qpdf --json",
        argv=(
            [qpdf, "--json=1", "--json-key=objects", "--json-key=pages", str(pdf_path)]
            if qpdf
            else None
        ),
        saida=destino / "qpdf_objects.json",
    )
    resultados["qpdf_xref"] = _executar(
        nome_comando="qpdf --show-xref",
        argv=[qpdf, "--show-xref", str(pdf_path)] if qpdf else None,
        saida=destino / "qpdf_xref.txt",
    )
    resultados["pdfinfo"] = _executar(
        nome_comando="pdfinfo -meta -struct",
        argv=[pdfinfo, "-meta", "-struct", str(pdf_path)] if pdfinfo else None,
        saida=destino / "pdfinfo.txt",
    )
    resultados["pdffonts"] = _executar(
        nome_comando="pdffonts",
        argv=[pdffonts, str(pdf_path)] if pdffonts else None,
        saida=destino / "pdffonts.txt",
    )
    resultados["pdfimages"] = _executar(
        nome_comando="pdfimages -list",
        argv=[pdfimages, "-list", str(pdf_path)] if pdfimages else None,
        saida=destino / "pdfimages.txt",
    )
    resultados["pdftotext"] = _executar(
        nome_comando="pdftotext -bbox-layout",
        argv=[pdftotext, "-bbox-layout", str(pdf_path), "-"] if pdftotext else None,
        saida=destino / "pdftotext_bbox.txt",
    )
    pdftoppm_saida = destino / "pdftoppm_p1.png"
    pdftoppm_prefixo = destino / "pdftoppm_p1"
    resultados["pdftoppm"] = _executar(
        nome_comando="pdftoppm -r 150 -png -f 1 -l 1 -singlefile",
        argv=(
            [
                pdftoppm, "-r", "150", "-png", "-f", "1", "-l", "1", "-singlefile",
                str(pdf_path), str(pdftoppm_prefixo),
            ]
            if pdftoppm
            else None
        ),
        saida=pdftoppm_saida,
        arquivo_proprio=True,
    )

    return resultados


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limpar", action="store_true", help="remove corpus/harvest/ antes de coletar"
    )
    args = parser.parse_args()

    if args.limpar and DIR_HARVEST.is_dir():
        for item in sorted(DIR_HARVEST.rglob("*"), reverse=True):
            if item.is_file():
                item.unlink()
            else:
                item.rmdir()

    arquivos = sorted(DIR_LIMPOS.glob("*.pdf")) + sorted(DIR_ALTERADOS.glob("*.pdf"))
    if not arquivos:
        print("Nenhum arquivo PDF encontrado em corpus/limpos/ ou corpus/alterados/.")
        return 0

    print(f"Coletando saida bruta de {len(arquivos)} arquivo(s) do corpus...\n")
    excecoes_nao_tratadas = 0
    for pdf_path in arquivos:
        destino = DIR_HARVEST / pdf_path.stem
        try:
            resultados = coletar_um_arquivo(pdf_path, destino)
        except Exception as exc:  # noqa: BLE001 - contabilizado, nunca interrompe o corpus
            excecoes_nao_tratadas += 1
            print(f"[EXCECAO NAO TRATADA] {pdf_path.name}: {exc}")
            continue

        destino.mkdir(parents=True, exist_ok=True)
        manifesto = {nome: asdict(resultado) for nome, resultado in resultados.items()}
        (destino / "_manifesto.json").write_text(
            json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        falhas = [n for n, r in resultados.items() if r.status not in ("ok",)]
        marca = "OK" if not falhas else f"PARCIAL ({', '.join(falhas)})"
        print(f"[{marca:<40}] {pdf_path.name}")

    total = len(arquivos)
    print(f"\n{total - excecoes_nao_tratadas} de {total} arquivos processados sem excecao.")
    if excecoes_nao_tratadas:
        print(f"{excecoes_nao_tratadas} arquivo(s) tiveram excecao nao tratada.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
