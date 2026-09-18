"""Adaptador qpdf (spec 11.2).

`--json=1` forca explicitamente o formato v1 (DECISOES.md DEC-03): a versao
instalada usa v2 por padrao, que nao aceita as chaves `objects`/`pages`
citadas pela spec.
"""

from __future__ import annotations

from metaforense.domain.model.identity import WorkingPath
from metaforense.infra.executors.base import ToolResult, executar


def rodar_qpdf_check(working_path: WorkingPath) -> ToolResult:
    """`qpdf --check <copia>` -> diagnostico estrutural."""
    return executar(
        tool="qpdf_check",
        folder="qpdf",
        exe_name="qpdf.exe",
        config_key="qpdf",
        argv_tail=("--check",),
        working_path=working_path,
    )


def rodar_qpdf_json(working_path: WorkingPath) -> ToolResult:
    """`qpdf --json=1 --json-key=objects --json-key=pages <copia>` -> arvore de objetos/paginas."""
    return executar(
        tool="qpdf_json",
        folder="qpdf",
        exe_name="qpdf.exe",
        config_key="qpdf",
        argv_tail=("--json=1", "--json-key=objects", "--json-key=pages"),
        working_path=working_path,
    )


def rodar_qpdf_xref(working_path: WorkingPath) -> ToolResult:
    """`qpdf --show-xref <copia>` -> tabela de referencias cruzadas resolvida."""
    return executar(
        tool="qpdf_xref",
        folder="qpdf",
        exe_name="qpdf.exe",
        config_key="qpdf",
        argv_tail=("--show-xref",),
        working_path=working_path,
    )
