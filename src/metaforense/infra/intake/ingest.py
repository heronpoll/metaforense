"""Protocolo de ingestao (spec secao 12.1). Invariantes 2 e 3.

1. Abrir o original em modo somente leitura
2. Calcular SHA-256 e SHA-1 do original
3. Registrar identidade (nome, tamanho, timestamps)
4. Criar copia de trabalho isolada
5. Calcular SHA-256 da copia e confirmar igualdade com o original
6. Nenhum handle do original permanece aberto durante a analise
7. (responsabilidade do orquestrador) executar ferramentas apenas sobre a copia
8. `confirmar_inalteracao` -- recalcula o SHA-256 do original ao final
9. (responsabilidade do orquestrador/purge.py) purgar o diretorio temporario
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from metaforense.domain.model.identity import DocumentIdentity, OriginalPath, WorkingPath
from metaforense.infra.intake.hashing import calcular_sha1, calcular_sha256
from metaforense.infra.intake.paths import criar_diretorio_analise


class ErroDeIntegridade(Exception):
    """A copia de trabalho nao confere com o original -- a analise nao pode prosseguir."""


@dataclass(frozen=True)
class ResultadoIngestao:
    identity: DocumentIdentity
    working_path: WorkingPath
    working_dir: Path


def ingerir(original: OriginalPath) -> ResultadoIngestao:
    """Executa os passos 1-5 do protocolo de ingestao."""
    caminho_original = Path(str(original))
    if not caminho_original.is_file():
        raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_original}")

    # Passo 1: confirma que o arquivo pode ser aberto somente leitura, sem manter handle.
    with open(caminho_original, "rb"):
        pass

    # Passo 2
    sha256_original = calcular_sha256(caminho_original)
    sha1_original = calcular_sha1(caminho_original)

    stat = caminho_original.stat()
    criado = datetime.fromtimestamp(stat.st_ctime).astimezone()
    modificado = datetime.fromtimestamp(stat.st_mtime).astimezone()

    # Passo 4
    diretorio = criar_diretorio_analise()
    caminho_copia = diretorio / caminho_original.name
    shutil.copy2(caminho_original, caminho_copia)

    # Passo 5
    sha256_copia = calcular_sha256(caminho_copia)
    if sha256_copia != sha256_original:
        raise ErroDeIntegridade("SHA-256 da copia de trabalho difere do original")

    identidade = DocumentIdentity(
        file_name=caminho_original.name,
        size_bytes=stat.st_size,
        sha256=sha256_original,
        sha1=sha1_original,
        ntfs_created=criado,
        ntfs_modified=modificado,
        analyzed_at=datetime.now().astimezone(),
        integrity_confirmed=False,
    )
    return ResultadoIngestao(
        identity=identidade, working_path=WorkingPath(str(caminho_copia)), working_dir=diretorio
    )


def confirmar_inalteracao(original: OriginalPath, sha256_esperado: str) -> bool:
    """Passo 8: recalcula o SHA-256 do original e confirma que permanece inalterado."""
    caminho = Path(str(original))
    if not caminho.is_file():
        return False
    return calcular_sha256(caminho) == sha256_esperado
