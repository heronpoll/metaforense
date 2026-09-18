"""Adaptador ExifTool (spec 11.2)."""

from __future__ import annotations

from metaforense.domain.model.identity import WorkingPath
from metaforense.infra.executors.base import ToolResult, executar


def rodar_exiftool(working_path: WorkingPath) -> ToolResult:
    """`exiftool -j -a -G1 -struct -api largefilesupport=1 <copia>` -> JSON com todos os grupos."""
    return executar(
        tool="exiftool",
        folder="exiftool",
        exe_name="exiftool.exe",
        config_key="exiftool",
        argv_tail=("-j", "-a", "-G1", "-struct", "-api", "largefilesupport=1"),
        working_path=working_path,
    )
