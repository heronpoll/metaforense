"""Escritor minimalista de PDF em baixo nivel, para o corpus sintetico.

So usado por scripts/gerar_corpus.py. Escreve objetos PDF classicos (sem
object streams, sem xref stream), com controle total sobre numero de objeto
e offset -- o que permite construir atualizacoes incrementais byte a byte,
igual a tecnica que o extrator interno de revisoes da aplicacao (spec 11.7)
espera encontrar em PDFs reais: cada `%%EOF` fecha uma revisao que, truncada
ali, e um PDF valido e independente.

Nao usa pikepdf/reportlab para a escrita porque nenhuma das duas expoe um
modo de "acrescentar atualizacao incremental" no nivel necessario para
fabricar defeitos especificos (objeto sobrescrito, pagina inserida so na
revisao 2, xref corrompido) com precisao byte a byte.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import pikepdf

PDF_HEADER = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"


# ---------------------------------------------------------------------------
# Construtores de "atomos" PDF -- corpo de objeto (sem o involucro N 0 obj/endobj)
# ---------------------------------------------------------------------------


def pdf_date(dt: datetime) -> bytes:
    """Formata uma data no formato de literal de data do PDF: (D:AAAAMMDDhhmmss+hh'mm')."""
    offset = dt.utcoffset() or timedelta(0)
    sign = "+" if offset >= timedelta(0) else "-"
    total_minutes = abs(int(offset.total_seconds() // 60))
    hh, mm = divmod(total_minutes, 60)
    return f"(D:{dt.strftime('%Y%m%d%H%M%S')}{sign}{hh:02d}'{mm:02d}')".encode("latin-1")


def _escape_literal(text: str) -> bytes:
    escaped = text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
    return escaped.encode("latin-1", "replace")


def dict_catalog(pages_ref: int, metadata_ref: int | None = None) -> bytes:
    body = b"<< /Type /Catalog /Pages %d 0 R" % pages_ref
    if metadata_ref is not None:
        body += b" /Metadata %d 0 R" % metadata_ref
    body += b" >>"
    return body


def dict_pages(kids: list[int]) -> bytes:
    kids_bytes = b" ".join(b"%d 0 R" % k for k in kids)
    return b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids_bytes, len(kids))


def dict_page(
    *,
    parent_ref: int,
    contents_ref: int,
    font_refs: dict[str, int],
    xobject_refs: dict[str, int] | None = None,
    media_box: str = "0 0 612 792",
) -> bytes:
    fonts = b" ".join(b"/%s %d 0 R" % (name.encode(), ref) for name, ref in font_refs.items())
    resources = b"/Font << %s >>" % fonts
    if xobject_refs:
        xobjs = b" ".join(
            b"/%s %d 0 R" % (name.encode(), ref) for name, ref in xobject_refs.items()
        )
        resources += b" /XObject << %s >>" % xobjs
    return (
        b"<< /Type /Page /Parent %d 0 R /MediaBox [%s] /Resources << %s >> /Contents %d 0 R >>"
    ) % (parent_ref, media_box.encode(), resources, contents_ref)


def stream_content(text_lines: list[str], *, y_start: int = 700, leading: int = 30) -> bytes:
    """Content stream simples: uma linha de texto por item, fonte /F1."""
    ops = [b"BT", b"/F1 18 Tf"]
    y = y_start
    for line in text_lines:
        ops.append(b"1 0 0 1 72 %d Tm (%s) Tj" % (y, _escape_literal(line)))
        y -= leading
    ops.append(b"ET")
    body = b"\n".join(ops)
    return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body)


def stream_content_with_image(
    text_lines: list[str],
    *,
    image_name: str,
    image_bbox: tuple[float, float, float, float],
    y_start: int = 700,
    leading: int = 30,
) -> bytes:
    """Content stream com texto seguido de uma imagem desenhada por cima (sobreposicao)."""
    ops = [b"BT", b"/F1 18 Tf"]
    y = y_start
    for line in text_lines:
        ops.append(b"1 0 0 1 72 %d Tm (%s) Tj" % (y, _escape_literal(line)))
        y -= leading
    ops.append(b"ET")
    x0, y0, w, h = image_bbox
    ops.append(
        b"q %s 0 0 %s %s %s cm /%s Do Q"
        % (
            str(w).encode(),
            str(h).encode(),
            str(x0).encode(),
            str(y0).encode(),
            image_name.encode(),
        )
    )
    body = b"\n".join(ops)
    return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body)


def dict_font_named(base_font: str) -> bytes:
    return b"<< /Type /Font /Subtype /Type1 /BaseFont /%s >>" % base_font.encode("latin-1")


def dict_image_jpeg(jpeg_bytes: bytes, *, width: int, height: int) -> bytes:
    return (
        b"<< /Type /XObject /Subtype /Image /Width %d /Height %d "
        b"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\n"
        b"stream\n%s\nendstream"
    ) % (width, height, len(jpeg_bytes), jpeg_bytes)


def dict_info(
    *,
    creator: str | None = None,
    producer: str | None = None,
    creation_date: datetime | None = None,
    mod_date: datetime | None = None,
    title: str | None = None,
) -> bytes:
    parts = [b"<<"]
    if title:
        parts.append(b" /Title (%s)" % _escape_literal(title))
    if creator:
        parts.append(b" /Creator (%s)" % _escape_literal(creator))
    if producer:
        parts.append(b" /Producer (%s)" % _escape_literal(producer))
    if creation_date:
        parts.append(b" /CreationDate %s" % pdf_date(creation_date))
    if mod_date:
        parts.append(b" /ModDate %s" % pdf_date(mod_date))
    parts.append(b" >>")
    return b"".join(parts)


def stream_xmp(
    *,
    create_date: datetime | None,
    modify_date: datetime | None,
    metadata_date: datetime | None,
    creator_tool: str,
    document_id: str,
    instance_id: str,
) -> bytes:
    xmp = f"""<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:xmpMM="http://ns.adobe.com/xap/1.0/mm/">
   <xmp:CreateDate>{create_date.isoformat() if create_date else ""}</xmp:CreateDate>
   <xmp:ModifyDate>{modify_date.isoformat() if modify_date else ""}</xmp:ModifyDate>
   <xmp:MetadataDate>{metadata_date.isoformat() if metadata_date else ""}</xmp:MetadataDate>
   <xmp:CreatorTool>{creator_tool}</xmp:CreatorTool>
   <xmpMM:DocumentID>uuid:{document_id}</xmpMM:DocumentID>
   <xmpMM:InstanceID>uuid:{instance_id}</xmpMM:InstanceID>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""
    body = xmp.encode("utf-8")
    return b"<< /Type /Metadata /Subtype /XML /Length %d >>\nstream\n%s\nendstream" % (
        len(body),
        body,
    )


# ---------------------------------------------------------------------------
# Escritor de baixo nivel: revisao inicial + atualizacoes incrementais
# ---------------------------------------------------------------------------


def _obj_bytes(number: int, body: bytes) -> bytes:
    return b"%d 0 obj\n" % number + body + b"\nendobj\n"


def _xref_entry(offset: int) -> bytes:
    return b"%010d 00000 n \n" % offset


def _xref_block_full(offsets: dict[int, int], size: int) -> bytes:
    lines = [b"xref\n", b"0 %d\n" % size, b"0000000000 65535 f \n"]
    for number in range(1, size):
        offset = offsets.get(number)
        lines.append(_xref_entry(offset) if offset is not None else b"0000000000 00000 f \n")
    return b"".join(lines)


def _xref_block_partial(offsets: dict[int, int]) -> bytes:
    parts = [b"xref\n"]
    for number in sorted(offsets):
        parts.append(b"%d 1\n" % number)
        parts.append(_xref_entry(offsets[number]))
    return b"".join(parts)


def _trailer_block(
    *,
    size: int,
    root: int,
    info: int | None,
    prev: int | None,
    id_pair: tuple[bytes, bytes] | None,
) -> bytes:
    parts = [b"trailer\n<< /Size %d /Root %d 0 R" % (size, root)]
    if info is not None:
        parts.append(b" /Info %d 0 R" % info)
    if prev is not None:
        parts.append(b" /Prev %d" % prev)
    if id_pair is not None:
        parts.append(b" /ID [<%s> <%s>]" % (id_pair[0].hex().encode(), id_pair[1].hex().encode()))
    parts.append(b" >>\n")
    return b"".join(parts)


@dataclass
class PdfRevisionState:
    """Estado acumulado de um PDF sintetico apos escrever uma ou mais revisoes.

    Permite encadear `append_revision` para produzir varias atualizacoes
    incrementais sucessivas (varios `%%EOF`), cada uma um PDF valido quando
    o arquivo e truncado logo apos ela.
    """

    path: Path
    buffer: bytearray
    offsets: dict[int, int]
    size: int
    root: int
    info: int | None
    xref_offset: int
    id0: bytes
    id1: bytes

    def append_revision(
        self,
        changed_objects: dict[int, bytes],
        *,
        new_info: int | None = None,
        new_root: int | None = None,
        bump_id1: bool = True,
    ) -> "PdfRevisionState":
        """Acrescenta uma atualizacao incremental ao final do arquivo.

        `changed_objects` mapeia numero do objeto (existente ou novo) para o
        novo corpo. As revisoes anteriores permanecem intactas, byte a byte;
        a nova revisao e apenas acrescentada ao final, com xref parcial e
        trailer apontando para a revisao anterior via /Prev.
        """
        new_offsets: dict[int, int] = {}
        for number, body in changed_objects.items():
            new_offsets[number] = len(self.buffer)
            self.buffer += _obj_bytes(number, body)

        merged_offsets = {**self.offsets, **new_offsets}
        size = max(max(merged_offsets), self.size - 1) + 1
        xref_offset = len(self.buffer)
        self.buffer += _xref_block_partial(new_offsets)

        id1 = hashlib.md5(bytes(self.buffer)).digest() if bump_id1 else self.id1
        root = new_root if new_root is not None else self.root
        info = new_info if new_info is not None else self.info
        self.buffer += _trailer_block(
            size=size, root=root, info=info, prev=self.xref_offset, id_pair=(self.id0, id1)
        )
        self.buffer += b"startxref\n%d\n%%%%EOF\n" % xref_offset

        self.path.write_bytes(self.buffer)

        self.offsets = merged_offsets
        self.size = size
        self.xref_offset = xref_offset
        self.id1 = id1
        self.root = root
        self.info = info
        return self


def write_pdf(
    path: Path,
    objects: dict[int, bytes],
    *,
    root: int,
    info: int | None = None,
    id_pair: tuple[bytes, bytes] | None = None,
) -> PdfRevisionState:
    """Escreve a primeira revisao (completa) de um PDF sintetico.

    `objects` mapeia numero do objeto (>= 1) para o corpo (o conteudo entre
    "N 0 obj" e "endobj"). Devolve o estado, que pode ser encadeado com
    `append_revision` para simular edicoes posteriores.

    Por padrao as duas entradas do par /ID do trailer sao identicas (como um
    gerador real produz na primeira gravacao). Passe `id_pair` explicitamente
    para fabricar um par divergente (cenario META-013).
    """
    buf = bytearray()
    buf += PDF_HEADER
    offsets: dict[int, int] = {}
    for number in sorted(objects):
        offsets[number] = len(buf)
        buf += _obj_bytes(number, objects[number])

    size = max(objects) + 1
    xref_offset = len(buf)
    buf += _xref_block_full(offsets, size)

    if id_pair is None:
        generated = hashlib.md5(bytes(buf)).digest()
        id_pair = (generated, generated)
    buf += _trailer_block(size=size, root=root, info=info, prev=None, id_pair=id_pair)
    buf += b"startxref\n%d\n%%%%EOF\n" % xref_offset

    path.write_bytes(buf)

    return PdfRevisionState(
        path=path,
        buffer=buf,
        offsets=offsets,
        size=size,
        root=root,
        info=info,
        xref_offset=xref_offset,
        id0=id_pair[0],
        id1=id_pair[1],
    )


def state_from_existing_pdf(path: Path, *, root: int, info: int | None) -> PdfRevisionState:
    """Reconstroi o estado necessario para acrescentar revisoes a um PDF ja gravado em disco.

    Usado depois que uma ferramenta externa (pyHanko, ao assinar) escreveu
    sua propria atualizacao incremental -- permite continuar a cadeia com
    `append_revision` para fabricar um cenario de "alterado apos assinado".

    Nao recupera o mapa completo de offsets de objetos: `append_revision` so
    precisa do /Size atual e do offset do ultimo xref para funcionar
    corretamente, ambos lidos do proprio arquivo.
    """
    data = bytearray(path.read_bytes())
    matches = list(re.finditer(rb"startxref\s+(\d+)", bytes(data)))
    if not matches:
        raise ValueError(f"startxref nao encontrado em {path}")
    xref_offset = int(matches[-1].group(1))

    with pikepdf.open(path) as pdf:
        trailer = pdf.trailer
        size = int(trailer.Size)
        id_array = trailer.get("/ID")
        if id_array is not None:
            id0 = bytes(id_array[0])
            id1 = bytes(id_array[1])
        else:
            id0 = id1 = hashlib.md5(bytes(data)).digest()

    return PdfRevisionState(
        path=path,
        buffer=data,
        offsets={},
        size=size,
        root=root,
        info=info,
        xref_offset=xref_offset,
        id0=id0,
        id1=id1,
    )
