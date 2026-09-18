"""Testes da descoberta de ferramentas forenses (spec secao 11.6).

Cobrem a ordem de resolucao -- embarcado em tools/ -> config/tools.json ->
PATH do sistema -- sem depender de ferramentas reais instaladas, exceto no
caso de fallback para PATH, que usa um binario sempre presente no Windows
(cmd.exe).
"""

from __future__ import annotations

from pathlib import Path

from metaforense.infra.toolchain.discovery import resolve_executable


def _touch_exe(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"MZ")  # conteudo irrelevante, so precisa existir
    return path


def test_resolve_embedded_direct(tmp_path: Path) -> None:
    exe = _touch_exe(tmp_path / "tools" / "meutool" / "meutool.exe")

    resolved = resolve_executable(
        folder="meutool", exe_name="meutool.exe", config_key="meutool", root=tmp_path
    )

    assert resolved is not None
    assert resolved.source == "embarcado"
    assert resolved.executable == exe


def test_resolve_embedded_busca_recursiva(tmp_path: Path) -> None:
    """Layouts como tools/qpdf/bin/qpdf.exe precisam ser encontrados."""
    exe = _touch_exe(tmp_path / "tools" / "qpdf" / "bin" / "qpdf.exe")

    resolved = resolve_executable(
        folder="qpdf", exe_name="qpdf.exe", config_key="qpdf", root=tmp_path
    )

    assert resolved is not None
    assert resolved.source == "embarcado"
    assert resolved.executable == exe


def test_resolve_config_fallback(tmp_path: Path) -> None:
    exe = _touch_exe(tmp_path / "em_outro_lugar" / "meutool.exe")
    config = tmp_path / "config"
    config.mkdir()
    (config / "tools.json").write_text(
        f'{{"meutool": {str(exe)!r}}}'.replace("'", '"'), encoding="utf-8"
    )

    resolved = resolve_executable(
        folder="meutool", exe_name="meutool.exe", config_key="meutool", root=tmp_path
    )

    assert resolved is not None
    assert resolved.source == "config"
    assert resolved.executable == exe


def test_resolve_config_aponta_para_arquivo_inexistente_e_ignorado(tmp_path: Path) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / "tools.json").write_text(
        '{"meutool": "C:\\\\nao\\\\existe\\\\meutool.exe"}', encoding="utf-8"
    )

    resolved = resolve_executable(
        folder="meutool", exe_name="meutool.exe", config_key="meutool", root=tmp_path
    )

    assert resolved is None


def test_resolve_path_fallback(tmp_path: Path) -> None:
    """Sem versao embarcada nem em config, cai para o PATH do sistema."""
    resolved = resolve_executable(
        folder="nao_existe", exe_name="cmd.exe", config_key="nao_existe", root=tmp_path
    )

    assert resolved is not None
    assert resolved.source == "path"


def test_resolve_nao_encontrado(tmp_path: Path) -> None:
    resolved = resolve_executable(
        folder="nao_existe",
        exe_name="definitivamente_nao_existe_xyz.exe",
        config_key="nao_existe",
        root=tmp_path,
    )

    assert resolved is None


def test_embarcado_tem_precedencia_sobre_config(tmp_path: Path) -> None:
    embedded = _touch_exe(tmp_path / "tools" / "meutool" / "meutool.exe")
    outro = _touch_exe(tmp_path / "em_outro_lugar" / "meutool.exe")
    config = tmp_path / "config"
    config.mkdir()
    (config / "tools.json").write_text(
        f'{{"meutool": {str(outro)!r}}}'.replace("'", '"'), encoding="utf-8"
    )

    resolved = resolve_executable(
        folder="meutool", exe_name="meutool.exe", config_key="meutool", root=tmp_path
    )

    assert resolved is not None
    assert resolved.source == "embarcado"
    assert resolved.executable == embedded
