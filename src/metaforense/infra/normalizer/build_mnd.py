"""Normalizador: combina saida de ferramentas + extrator interno num MND (spec 7).

E aqui, nao no motor de regras, que fica o conhecimento de qual ferramenta
produz qual dado -- trocar uma ferramenta so exige mudar este arquivo
(spec 6.1). Roda inteiramente sobre `WorkingPath` (invariante 3).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pikepdf

from metaforense.domain.model.analysis import ToolRun, ToolStatus
from metaforense.domain.model.document_type import TipoDocumento
from metaforense.domain.model.identity import WorkingPath
from metaforense.domain.model.mnd import (
    ConteudoAtivo,
    Datas,
    EventoHistoricoXmp,
    FontItem,
    Fonts,
    ImageItem,
    Images,
    Metadata,
    NormalizedDocumentModel,
    PaginaEstrutura,
    ParIds,
    Processing,
    Produtores,
    RevisionItem,
    Revisions,
    Structure,
    SubsetDuplicado,
    Text,
    TextBlock,
    TextPage,
    VerificacaoQpdf,
)
from metaforense.domain.rules import reference_lists as ref
from metaforense.infra.executors import exiftool as exec_exiftool
from metaforense.infra.executors import poppler as exec_poppler
from metaforense.infra.executors import pyhanko_exec
from metaforense.infra.executors import qpdf as exec_qpdf
from metaforense.infra.executors.base import ToolResult
from metaforense.infra.forensics.content import construir_conteudo
from metaforense.infra.forensics.occlusion import construir_geometria
from metaforense.infra.forensics.provenance import construir_producao
from metaforense.infra.forensics.typography import construir_tipografia
from metaforense.infra.revisions.enumerate import enumerar_revisoes
from metaforense.infra.revisions.extract import (
    calcular_divergencias,
    paginas_criadas_apos_revisao_1,
    processar_revisao,
    revisoes_logicas,
)

# ---------------------------------------------------------------------------
# Utilitarios
# ---------------------------------------------------------------------------

_RE_DATA_EXIFTOOL = re.compile(
    r"^(\d{4}):(\d{2}):(\d{2})[ T](\d{2}):(\d{2}):(\d{2})"
    r"(?:(Z)|([+-]\d{2}):?(\d{2}))?$"
)


def _parse_data_exiftool(valor: str | None) -> datetime | None:
    """Datas do ExifTool: "YYYY:MM:DD HH:MM:SS[+-]HH:MM" ou terminando em Z."""
    if not valor:
        return None
    m = _RE_DATA_EXIFTOOL.match(valor.strip())
    if not m:
        return None
    ano, mes, dia, hora, minuto, segundo, z, tz_h, tz_m = m.groups()
    try:
        if z == "Z":
            tz = timezone.utc
        elif tz_h is not None:
            sinal = 1 if tz_h.startswith("+") else -1
            tz = timezone(sinal * timedelta(hours=abs(int(tz_h)), minutes=int(tz_m or 0)))
        else:
            tz = timezone.utc
        return datetime(
            int(ano), int(mes), int(dia), int(hora), int(minuto), int(segundo), tzinfo=tz
        )
    except ValueError:
        return None


def _tool_run(nome: str, resultado: ToolResult) -> ToolRun:
    return ToolRun(
        tool=nome,
        version=None,
        status=resultado.status,
        duration_ms=resultado.duration_ms,
        detail=resultado.stderr[:300] if resultado.status != ToolStatus.OK else None,
    )


# ---------------------------------------------------------------------------
# metadata (ExifTool)
# ---------------------------------------------------------------------------


def _ler_trailer_id(caminho: Path) -> tuple[str | None, str | None]:
    """Le o par /ID do trailer via pikepdf -- ExifTool nao expoe esse campo (DECISOES.md DEC-09).

    Nao confundir com xmpMM:DocumentID/InstanceID (usados por META-010): o
    par /ID do trailer (usado por META-013) e um conceito estrutural
    diferente, dois valores hexadecimais no proprio dicionario trailer.
    """
    try:
        with pikepdf.open(caminho) as pdf:
            id_array = pdf.trailer.get("/ID")
            if id_array is None or len(id_array) < 2:
                return None, None
            return bytes(id_array[0]).hex(), bytes(id_array[1]).hex()
    except (pikepdf.PdfError, OSError):
        return None, None


def _construir_metadata(
    exif: dict[str, object],
    disponivel: bool,
    motivo: str | None,
    trailer_ids: tuple[str | None, str | None] = (None, None),
) -> Metadata:
    if not disponivel:
        return Metadata(available=False, unavailable_reason=motivo)

    def _s(chave: str) -> str | None:
        v = exif.get(chave)
        if isinstance(v, list):
            v = v[0] if v else None
        return str(v) if v is not None else None

    docinfo: dict[str, str] = {}
    for chave, valor in exif.items():
        if isinstance(chave, str) and chave.startswith("PDF:") and not chave.startswith("PDF:MSIP"):
            campo = chave.split(":", 1)[1]
            if campo in ("Title", "Author", "Creator", "Producer", "Subject", "Keywords"):
                docinfo[campo] = str(valor)

    xmp: dict[str, str] = {}
    for chave, valor in exif.items():
        if isinstance(chave, str) and chave.startswith("XMP-") and "MSIP" not in chave:
            grupo, campo = chave.split(":", 1)
            ns = grupo.split("-", 1)[1]
            xmp[f"{ns}:{campo}"] = valor if isinstance(valor, str) else json.dumps(valor)

    creation = _parse_data_exiftool(_s("PDF:CreateDate"))
    modification = _parse_data_exiftool(_s("PDF:ModifyDate"))
    xmp_create = _parse_data_exiftool(_s("XMP-xmp:CreateDate"))
    xmp_modify = _parse_data_exiftool(_s("XMP-xmp:ModifyDate"))
    metadata_date = _parse_data_exiftool(_s("XMP-xmp:MetadataDate"))

    fusos = {
        d.tzinfo.utcoffset(d) if d and d.tzinfo else None
        for d in (creation, modification, xmp_create, xmp_modify)
        if d is not None
    }
    timezones_consistent = len(fusos) <= 1

    creator = _s("PDF:Creator")
    producer = _s("PDF:Producer")
    creator_tool = _s("XMP-xmp:CreatorTool")

    id0, id1 = trailer_ids
    ids = None
    if id0 is not None or id1 is not None:
        ids = ParIds(trailer_id_0=id0, trailer_id_1=id1, id_pair_matches=(id0 == id1))

    # xmpMM:History exige parsing de struct aninhada -- nao implementado nesta passagem
    xmp_history: tuple[EventoHistoricoXmp, ...] = ()

    return Metadata(
        available=True,
        docinfo=docinfo,
        xmp=xmp,
        dates=Datas(
            creation=creation, modification=modification, xmp_create=xmp_create,
            xmp_modify=xmp_modify, metadata_date=metadata_date,
            timezones_consistent=timezones_consistent,
        ),
        producers=Produtores(creator=creator, producer=producer, creator_tool=creator_tool),
        ids=ids,
        xmp_history=xmp_history,
        field_count=len(docinfo) + len(xmp),
        docinfo_empty=len(docinfo) == 0,
        xmp_present=len(xmp) > 0,
    )


# ---------------------------------------------------------------------------
# structure (pikepdf + qpdf --check + extrator interno)
# ---------------------------------------------------------------------------


def _conteudo_ativo(pdf: pikepdf.Pdf) -> ConteudoAtivo:
    """Le conteudo ativo pelo catalogo resolvido, nao por varredura de texto (spec 11.7.4)."""
    root = pdf.Root
    javascript = False
    names = root.get("/Names")
    if names is not None and "/JavaScript" in names:
        javascript = True
    open_action = "/OpenAction" in root
    launch = False
    try:
        for page in pdf.pages:
            aa = page.obj.get("/AA")
            if aa is not None:
                launch = True
                break
    except pikepdf.PdfError:
        pass
    embedded_files = 0
    if names is not None and "/EmbeddedFiles" in names:
        try:
            ef_names = names["/EmbeddedFiles"].get("/Names")
            embedded_files = len(ef_names) // 2 if ef_names is not None else 0
        except (pikepdf.PdfError, TypeError):
            embedded_files = 0
    return ConteudoAtivo(
        javascript=javascript, open_action=open_action, launch=launch,
        embedded_files=embedded_files,
    )


def _construir_structure(
    caminho: Path,
    r_check: ToolResult,
    disponivel_qpdf: bool,
    motivo_qpdf: str | None,
    eof_count: int,
    paginas_estrutura: tuple[PaginaEstrutura, ...],
) -> Structure:
    if not disponivel_qpdf:
        return Structure(available=False, unavailable_reason=motivo_qpdf)

    saida_check = f"{r_check.stdout}\n{r_check.stderr}"
    xref_reconstructed = "reconstruct" in saida_check.lower()
    erros = [linha for linha in saida_check.splitlines() if "error" in linha.lower()]
    avisos = [linha for linha in saida_check.splitlines() if "warning" in linha.lower()]

    versao_header: str | None = None
    m = re.search(r"PDF Version:\s*(\S+)", saida_check)
    if m:
        versao_header = m.group(1)

    try:
        with pikepdf.open(caminho) as pdf:
            object_count = len(pdf.objects)
            trailer = pdf.trailer
            trailer_size = int(trailer.get("/Size", 0))
            trailer_consistente = trailer_size >= len(pdf.objects)
            page_count = len(pdf.pages)
            ativo = _conteudo_ativo(pdf)
            versao_catalogo = None
            if "/Version" in pdf.Root:
                versao_catalogo = str(pdf.Root["/Version"])
            linearizado = pdf.is_linearized
    except (pikepdf.PdfError, OSError):
        object_count = 0
        trailer_size = 0
        trailer_consistente = True
        page_count = 0
        ativo = ConteudoAtivo()
        versao_catalogo = None
        linearizado = False

    return Structure(
        available=True,
        pdf_version_header=versao_header,
        pdf_version_catalog=versao_catalogo or versao_header,
        object_count=object_count,
        eof_count=eof_count,
        xref_ok=not xref_reconstructed,
        xref_reconstructed=xref_reconstructed,
        linearized=linearizado,
        linearization_valid=None,
        trailer_size=trailer_size,
        trailer_size_consistent=trailer_consistente,
        orphan_objects=(),
        overwritten_objects=(),
        active_content=ativo,
        unusual_filters=(),
        qpdf_check=VerificacaoQpdf(
            returncode=r_check.returncode, errors=tuple(erros), warnings=tuple(avisos)
        ),
        page_count=page_count,
        page_structure_outliers=(),
        flattened_annotations=(),
        pages=paginas_estrutura,
    )


# ---------------------------------------------------------------------------
# fonts (pdffonts)
# ---------------------------------------------------------------------------

_RE_FONT_TAG = re.compile(r"^([A-Z]{6})\+(.+)$")


def _construir_fonts(r_fonts: ToolResult, disponivel: bool, motivo: str | None) -> Fonts:
    if not disponivel:
        return Fonts(available=False, unavailable_reason=motivo)

    itens: list[FontItem] = []
    for linha in r_fonts.stdout.splitlines():
        if not linha or linha.startswith("name") or linha.startswith("---"):
            continue
        partes = linha.split()
        if len(partes) < 7:
            continue
        nome = partes[0]
        embedded = "yes" in linha.split()[3:6]
        m = _RE_FONT_TAG.match(nome)
        base_name = m.group(2) if m else nome
        subset_tag = m.group(1) if m else None
        itens.append(
            FontItem(
                name=nome, base_name=base_name, subset_tag=subset_tag,
                type=partes[1], embedded=embedded, pages=(),
            )
        )

    duplicados: dict[str, list[FontItem]] = {}
    for item in itens:
        if item.subset_tag:
            duplicados.setdefault(item.base_name, []).append(item)

    duplicate_subsets = tuple(
        SubsetDuplicado(
            base_name=base, tags=tuple(i.subset_tag for i in grupo if i.subset_tag),
            minority_pages=(),
        )
        for base, grupo in duplicados.items()
        if len({i.subset_tag for i in grupo}) > 1
    )

    embedded_ratio = (sum(1 for i in itens if i.embedded) / len(itens)) if itens else 1.0
    type_mix = tuple(sorted({i.type for i in itens}))

    return Fonts(
        available=True,
        items=tuple(itens),
        embedded_ratio=embedded_ratio,
        duplicate_subsets=duplicate_subsets,
        single_page_fonts=(),
        type_mix=type_mix,
    )


# ---------------------------------------------------------------------------
# images (pdfimages -list)
# ---------------------------------------------------------------------------


def _construir_images(r_images: ToolResult, disponivel: bool, motivo: str | None) -> Images:
    if not disponivel:
        return Images(available=False, unavailable_reason=motivo)

    itens: list[ImageItem] = []
    for linha in r_images.stdout.splitlines():
        partes = linha.split()
        if len(partes) < 13 or not partes[0].isdigit():
            continue
        try:
            pagina = int(partes[0])
            largura = int(partes[3])
            altura = int(partes[4])
            colorspace = partes[5]
            filtro = partes[8]
            x_ppi = float(partes[-3]) if partes[-3].replace(".", "", 1).isdigit() else None
            y_ppi = float(partes[-2]) if partes[-2].replace(".", "", 1).isdigit() else None
            obj = int(partes[-5]) if partes[-5].isdigit() else 0
        except (ValueError, IndexError):
            continue
        itens.append(
            ImageItem(
                obj=obj, page=pagina, width=largura, height=altura,
                dpi_x=x_ppi, dpi_y=y_ppi, color_space=colorspace, filter=filtro,
            )
        )

    dpis = [i.dpi_x for i in itens if i.dpi_x]
    dpi_mediana = sorted(dpis)[len(dpis) // 2] if dpis else None
    dpi_outliers = tuple(
        idx
        for idx, i in enumerate(itens)
        if dpi_mediana and i.dpi_x and abs(i.dpi_x - dpi_mediana) > 0.2 * dpi_mediana
    )
    color_space_mix = tuple(sorted({i.color_space for i in itens if i.color_space}))

    return Images(
        available=True,
        items=tuple(itens),
        dpi_median=dpi_mediana,
        dpi_outliers=dpi_outliers,
        color_space_mix=color_space_mix,
        overlaps_text=(),
        introduced_after_first_revision=(),
        double_quantized=(),
    )


# ---------------------------------------------------------------------------
# text (pdftotext -bbox-layout)
# ---------------------------------------------------------------------------

_RE_PAGE = re.compile(r'<page width="[\d.]+" height="[\d.]+">(.*?)</page>', re.DOTALL)
_RE_BLOCK = re.compile(
    r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</block>',
    re.DOTALL,
)
_RE_TAG = re.compile(r"<[^>]+>")


def _construir_text(r_bbox: ToolResult, disponivel: bool, motivo: str | None) -> Text:
    if not disponivel:
        return Text(available=False, unavailable_reason=motivo)

    import hashlib

    paginas: list[TextPage] = []
    for num, corpo_pagina in enumerate(_RE_PAGE.findall(r_bbox.stdout), start=1):
        blocos: list[TextBlock] = []
        for x0, y0, x1, y1, conteudo in _RE_BLOCK.findall(corpo_pagina):
            texto = _RE_TAG.sub(" ", conteudo).strip()
            if not texto:
                continue
            texto_hash = hashlib.sha256(texto.encode("utf-8")).hexdigest()
            blocos.append(
                TextBlock(
                    bbox=(float(x0), float(y0), float(x1), float(y1)),
                    text_hash=texto_hash,
                    char_count=len(texto),
                )
            )
        paginas.append(TextPage(page=num, blocks=tuple(blocos), has_invisible_text=False))

    return Text(available=True, pages=tuple(paginas))


# ---------------------------------------------------------------------------
# processing (derivado de metadata)
# ---------------------------------------------------------------------------


def _construir_processing(metadata: Metadata) -> Processing:
    if not metadata.available or metadata.producers is None:
        return Processing(available=False, unavailable_reason="metadados indisponiveis")

    p = metadata.producers
    ocr_detected = ref.eh_producer_de_familia(
        p.creator, ref.GERADORES_OCR
    ) or ref.eh_producer_de_familia(p.producer, ref.GERADORES_OCR)
    virtual_printer = ref.eh_producer_de_familia(p.producer, ref.IMPRESSORAS_VIRTUAIS)
    editor_over_generator = ref.eh_producer_de_familia(
        p.creator, ref.SUITES_OFFICE
    ) and ref.eh_producer_de_familia(p.producer, ref.EDITORES_PDF)
    producer_institucional = p.producer in ref.produtores_institucionais() if p.producer else False

    chain = tuple(x for x in (p.creator, p.producer) if x)

    return Processing(
        available=True,
        ocr_detected=ocr_detected,
        virtual_printer=virtual_printer,
        producer_chain=chain,
        editor_over_generator=editor_over_generator,
        flattened=False,
        reexport_without_history=False,
        conversion_declared=p.creator if p.creator and p.creator not in ref.EDITORES_PDF else None,
        producer_institucional=producer_institucional,
    )


# ---------------------------------------------------------------------------
# ponto de entrada
# ---------------------------------------------------------------------------


def construir_mnd(
    working_path: WorkingPath,
    *,
    tipo_declarado: TipoDocumento = TipoDocumento.NAO_DECLARADO,
) -> tuple[NormalizedDocumentModel, tuple[ToolRun, ...]]:
    """Executa todas as ferramentas sobre a copia de trabalho e monta o MND.

    `tipo_declarado` e o que o analista informou que o documento deveria ser
    (DEC-10). Sem ele, o eixo de Procedencia fica marcado como nao avaliado
    -- nunca como aprovado.
    """
    caminho = Path(str(working_path))
    tool_runs: list[ToolRun] = []

    # --- ExifTool -> metadata ---
    r_exif = exec_exiftool.rodar_exiftool(working_path)
    tool_runs.append(_tool_run("exiftool", r_exif))
    exif_data: dict[str, object] = {}
    exif_ok = r_exif.status == ToolStatus.OK
    if exif_ok:
        try:
            parsed = json.loads(r_exif.stdout)
            exif_data = parsed[0] if parsed else {}
        except (json.JSONDecodeError, IndexError):
            exif_ok = False
    trailer_ids = _ler_trailer_id(caminho)
    metadata = _construir_metadata(
        exif_data, exif_ok, None if exif_ok else f"ExifTool: {r_exif.status.value}", trailer_ids
    )

    # --- Extrator interno de revisoes ---
    try:
        brutas = enumerar_revisoes(caminho)
        # `logicas` (deduplicada por conteudo) alimenta structure/revisions (STRU-001/002/013).
        # `processadas_brutas` (uma por %%EOF, sem dedup) alimenta a atribuicao de qual
        # revisao contem a assinatura -- a assinatura em si nao muda conteudo de pagina e
        # seria deduplicada junto com a revisao anterior, quebrando o calculo de
        # `revisions_after` (DECISOES.md DEC-08).
        processadas_brutas = tuple(processar_revisao(b) for b in brutas)
        logicas = revisoes_logicas(list(brutas))
        divergencias_brutas = calcular_divergencias(logicas)
        primeira_aparicao = paginas_criadas_apos_revisao_1(logicas)
        revisoes_disponivel = True
        revisoes_motivo = None
    except OSError as exc:
        processadas_brutas = ()
        logicas = ()
        divergencias_brutas = ()
        primeira_aparicao = {}
        revisoes_disponivel = False
        revisoes_motivo = f"extrator interno: {exc}"

    eof_count = max(len(logicas), 1)

    # --- qpdf --check -> structure ---
    r_check = exec_qpdf.rodar_qpdf_check(working_path)
    tool_runs.append(_tool_run("qpdf_check", r_check))
    # FAILED ainda tem stdout util (avisos de reconstrucao de xref)
    qpdf_ok = r_check.status in (ToolStatus.OK, ToolStatus.FAILED)
    paginas_estrutura = tuple(
        PaginaEstrutura(page=pagina, created_in_revision=indice)
        for pagina, indice in sorted(primeira_aparicao.items())
    )
    structure = _construir_structure(
        caminho, r_check, qpdf_ok and r_check.returncode is not None,
        None if qpdf_ok else "qpdf indisponivel", eof_count, paginas_estrutura,
    )

    # --- revisions ---
    if revisoes_disponivel:
        items = tuple(
            RevisionItem(
                index=r.index, eof_offset=r.eof_offset, recovered=True,
                objects_changed=(), pages_affected=(),
                producer=r.producer, date=r.date, page_count=r.page_count,
                page_content_hashes={p.numero: p.content_hash for p in r.paginas},
            )
            for r in logicas
        )
        from metaforense.domain.model.mnd import DivergenciaConteudo

        content_divergence = tuple(
            DivergenciaConteudo(from_revision=de, to_revision=para, pages=paginas)
            for de, para, paginas in divergencias_brutas
        )
        revisions = Revisions(
            available=True, count=len(logicas), items=items,
            content_divergence=content_divergence,
        )
    else:
        revisions = Revisions(available=False, unavailable_reason=revisoes_motivo)

    # --- pdffonts -> fonts ---
    r_fonts = exec_poppler.rodar_pdffonts(working_path)
    tool_runs.append(_tool_run("pdffonts", r_fonts))
    fonts = _construir_fonts(
        r_fonts, r_fonts.status == ToolStatus.OK,
        None if r_fonts.status == ToolStatus.OK else f"pdffonts: {r_fonts.status.value}",
    )

    # --- pdfimages -> images ---
    r_images = exec_poppler.rodar_pdfimages(working_path)
    tool_runs.append(_tool_run("pdfimages", r_images))
    images = _construir_images(
        r_images, r_images.status == ToolStatus.OK,
        None if r_images.status == ToolStatus.OK else f"pdfimages: {r_images.status.value}",
    )

    # --- pdftotext -> text ---
    r_text = exec_poppler.rodar_pdftotext(working_path)
    tool_runs.append(_tool_run("pdftotext", r_text))
    text = _construir_text(
        r_text, r_text.status == ToolStatus.OK,
        None if r_text.status == ToolStatus.OK else f"pdftotext: {r_text.status.value}",
    )

    # --- pyHanko -> signatures ---
    try:
        signatures = pyhanko_exec.ler_assinaturas(
            caminho, processadas_brutas if revisoes_disponivel else ()
        )
    except Exception as exc:  # noqa: BLE001 -- nunca derruba a analise inteira
        from metaforense.domain.model.mnd import Signatures

        signatures = Signatures(
            available=False, unavailable_reason=f"pyHanko: falha ao ler assinaturas ({exc})"
        )

    # --- processing (derivado) ---
    processing = _construir_processing(metadata)

    # --- domínios novos (DEC-10/DEC-11): procedência, coerência, geometria, tipografia ---
    producao = construir_producao(
        caminho,
        creator=metadata.producers.creator if metadata.producers else None,
        producer=metadata.producers.producer if metadata.producers else None,
        tem_xmp_history=len(metadata.xmp_history) > 0,
    )
    conteudo = construir_conteudo(caminho)
    geometria = construir_geometria(caminho)
    tipografia = construir_tipografia(caminho)

    mnd = NormalizedDocumentModel(
        metadata=metadata, structure=structure, revisions=revisions, fonts=fonts,
        images=images, text=text, signatures=signatures, processing=processing,
        producao=producao, tipografia=tipografia, geometria=geometria, conteudo=conteudo,
        tipo_declarado=tipo_declarado,
    )
    return mnd, tuple(tool_runs)
