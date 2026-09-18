"""Testes do escritor de PDF de baixo nivel usado pelo gerador de corpus.

Verificam a propriedade central de que este modulo existe para garantir:
cada `%%EOF` fecha uma revisao que, truncada ali, abre como um PDF valido e
independente -- a mesma premissa que o extrator interno de revisoes da
aplicacao (spec 11.7) usa para recuperar versoes anteriores.
"""

from __future__ import annotations

import io
from pathlib import Path

import pikepdf

from corpus_lib import minipdf as m


def _base_objects(page_texts: list[str]) -> dict[int, bytes]:
    n = len(page_texts)
    page_numbers = list(range(3, 3 + n))
    content_numbers = list(range(3 + n, 3 + 2 * n))
    font_number = 3 + 2 * n
    info_number = font_number + 1

    objects: dict[int, bytes] = {
        1: m.dict_catalog(2),
        2: m.dict_pages(page_numbers),
        font_number: m.dict_font_named("Helvetica"),
    }
    for page_num, content_num, text in zip(page_numbers, content_numbers, page_texts, strict=True):
        objects[page_num] = m.dict_page(
            parent_ref=2, contents_ref=content_num, font_refs={"F1": font_number}
        )
        objects[content_num] = m.stream_content([text])
    objects[info_number] = m.dict_info(creator="Teste", producer="Teste")
    return objects


def test_write_pdf_produz_documento_valido(tmp_path: Path) -> None:
    out = tmp_path / "base.pdf"
    objects = _base_objects(["PAGINA 1", "PAGINA 2", "PAGINA 3"])

    m.write_pdf(out, objects, root=1, info=max(objects))

    with pikepdf.open(out) as pdf:
        assert len(pdf.pages) == 3


def test_append_revision_preserva_a_revisao_anterior_intacta(tmp_path: Path) -> None:
    out = tmp_path / "revisado.pdf"
    objects = _base_objects(["PAGINA 1", "PAGINA 2 ORIGINAL", "PAGINA 3"])
    content_obj_pagina2 = 7  # _base_objects com n=3: page_numbers=[3,4,5], content_numbers=[6,7,8]

    state = m.write_pdf(out, objects, root=1, info=max(objects))
    state.append_revision({content_obj_pagina2: m.stream_content(["PAGINA 2 ALTERADA"])})

    data = out.read_bytes()
    assert data.count(b"%%EOF") == 2

    # revisao final: mostra o conteudo alterado
    with pikepdf.open(out) as pdf:
        final_text = bytes(pdf.pages[1].Contents.read_bytes())
        assert b"PAGINA 2 ALTERADA" in final_text

    # revisao 1, truncada no primeiro %%EOF: mostra o conteudo original, intacto
    first_eof_end = data.find(b"%%EOF") + len(b"%%EOF")
    truncated = data[:first_eof_end]
    with pikepdf.open(io.BytesIO(truncated)) as pdf_rev1:
        rev1_text = bytes(pdf_rev1.pages[1].Contents.read_bytes())
        assert b"PAGINA 2 ORIGINAL" in rev1_text
        assert b"ALTERADA" not in rev1_text


def test_encadeamento_de_multiplas_revisoes(tmp_path: Path) -> None:
    out = tmp_path / "multi.pdf"
    objects = _base_objects(["P1", "P2", "P3"])
    content_p3 = 8  # _base_objects com n=3: page_numbers=[3,4,5], content_numbers=[6,7,8]

    state = m.write_pdf(out, objects, root=1, info=max(objects))
    state.append_revision({content_p3: m.stream_content(["P3 REV2"])})
    state.append_revision({content_p3: m.stream_content(["P3 REV3"])})

    data = out.read_bytes()
    assert data.count(b"%%EOF") == 3
    with pikepdf.open(out) as pdf:
        assert b"P3 REV3" in bytes(pdf.pages[2].Contents.read_bytes())


def test_par_id_divergente(tmp_path: Path) -> None:
    out = tmp_path / "id_divergente.pdf"
    objects = _base_objects(["P1"])

    state = m.write_pdf(
        out, objects, root=1, info=max(objects), id_pair=(b"\x01" * 16, b"\x02" * 16)
    )

    assert state.id0 != state.id1
    trailer_text = out.read_bytes().split(b"trailer")[-1]
    assert b"0101010101010101" in trailer_text
    assert b"0202020202020202" in trailer_text
