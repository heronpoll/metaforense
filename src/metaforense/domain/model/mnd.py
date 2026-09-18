"""Modelo Normalizado do Documento (MND) -- spec secao 7.

Contrato central do sistema: unico insumo do motor de regras (invariante 5).
Cada dominio carrega `available` e `unavailable_reason`; dado ausente nunca
vira aprovacao (invariante 6) -- e o motor de regras (rules/engine.py) que
transforma "nao disponivel" em `NAO_AVALIADA`, olhando esses dois campos.

Nota de implementacao (DECISOES.md DEC-04): a spec 7.3.2 nao lista
explicitamente um campo `pages` em `structure`, mas STRU-013 depende de
`pages[].created_in_revision`. Acrescentado aqui como `Structure.pages`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

# ---------------------------------------------------------------------------
# 7.3.1 metadata
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Datas:
    creation: datetime | None
    modification: datetime | None
    xmp_create: datetime | None
    xmp_modify: datetime | None
    metadata_date: datetime | None
    timezones_consistent: bool


@dataclass(frozen=True)
class Produtores:
    creator: str | None
    producer: str | None
    creator_tool: str | None
    chain: tuple[str, ...] = ()


@dataclass(frozen=True)
class ParIds:
    trailer_id_0: str | None
    trailer_id_1: str | None
    id_pair_matches: bool


@dataclass(frozen=True)
class EventoHistoricoXmp:
    action: str
    when: datetime | None
    software: str | None
    instance_id: str | None


@dataclass(frozen=True)
class Metadata:
    available: bool
    unavailable_reason: str | None = None
    docinfo: dict[str, str] = field(default_factory=dict)
    xmp: dict[str, str] = field(default_factory=dict)
    dates: Datas | None = None
    producers: Produtores | None = None
    ids: ParIds | None = None
    xmp_history: tuple[EventoHistoricoXmp, ...] = ()
    field_count: int = 0
    docinfo_empty: bool = True
    xmp_present: bool = False


# ---------------------------------------------------------------------------
# 7.3.2 structure
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ObjetoSobrescrito:
    obj: int
    gen: int
    first_revision: int
    last_revision: int


@dataclass(frozen=True)
class ConteudoAtivo:
    javascript: bool = False
    open_action: bool = False
    launch: bool = False
    embedded_files: int = 0


@dataclass(frozen=True)
class VerificacaoQpdf:
    returncode: int | None
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class PaginaEstrutura:
    """Metadado estrutural de uma pagina -- de onde vem `created_in_revision` (STRU-013)."""

    page: int
    created_in_revision: int


@dataclass(frozen=True)
class AnotacaoAchatada:
    """Anotacao incorporada ao conteudo (STRU-014) -- precisa de bbox para checar sobreposicao."""

    obj: int
    page: int
    bbox: tuple[float, float, float, float]


@dataclass(frozen=True)
class Structure:
    available: bool
    unavailable_reason: str | None = None
    pdf_version_header: str | None = None
    pdf_version_catalog: str | None = None
    object_count: int = 0
    stream_count: int = 0
    eof_count: int = 0
    xref_ok: bool = True
    xref_reconstructed: bool = False
    linearized: bool = False
    linearization_valid: bool | None = None
    trailer_size: int = 0
    trailer_size_consistent: bool = True
    orphan_objects: tuple[int, ...] = ()
    overwritten_objects: tuple[ObjetoSobrescrito, ...] = ()
    active_content: ConteudoAtivo = field(default_factory=ConteudoAtivo)
    unusual_filters: tuple[str, ...] = ()
    qpdf_check: VerificacaoQpdf | None = None
    page_count: int = 0
    page_structure_outliers: tuple[int, ...] = ()
    flattened_annotations: tuple[AnotacaoAchatada, ...] = ()
    pages: tuple[PaginaEstrutura, ...] = ()


# ---------------------------------------------------------------------------
# 7.3.3 revisions
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RevisionItem:
    index: int
    eof_offset: int
    recovered: bool
    objects_changed: tuple[int, ...] = ()
    pages_affected: tuple[int, ...] = ()
    producer: str | None = None
    date: datetime | None = None
    page_count: int = 0
    render_paths: dict[int, str] = field(default_factory=dict)
    page_content_hashes: dict[int, str] = field(default_factory=dict)


@dataclass(frozen=True)
class DivergenciaConteudo:
    from_revision: int
    to_revision: int
    pages: tuple[int, ...]


@dataclass(frozen=True)
class Revisions:
    available: bool
    unavailable_reason: str | None = None
    count: int = 0
    items: tuple[RevisionItem, ...] = ()
    content_divergence: tuple[DivergenciaConteudo, ...] = ()


# ---------------------------------------------------------------------------
# 7.3.4 fonts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FontItem:
    name: str
    base_name: str
    subset_tag: str | None
    type: str
    embedded: bool
    pages: tuple[int, ...] = ()


@dataclass(frozen=True)
class SubsetDuplicado:
    base_name: str
    tags: tuple[str, ...]
    minority_pages: tuple[int, ...]


@dataclass(frozen=True)
class FonteEmPaginaUnica:
    name: str
    page: int


@dataclass(frozen=True)
class Fonts:
    available: bool
    unavailable_reason: str | None = None
    items: tuple[FontItem, ...] = ()
    embedded_ratio: float = 1.0
    duplicate_subsets: tuple[SubsetDuplicado, ...] = ()
    single_page_fonts: tuple[FonteEmPaginaUnica, ...] = ()
    type_mix: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# 7.3.5 images
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ImageItem:
    obj: int
    page: int
    width: int
    height: int
    dpi_x: float | None
    dpi_y: float | None
    color_space: str | None
    filter: str | None
    bbox: tuple[float, float, float, float] | None = None
    introduced_in_revision: int = 1
    repeats_across_pages: bool = False
    double_quantized: bool = False


@dataclass(frozen=True)
class Images:
    available: bool
    unavailable_reason: str | None = None
    items: tuple[ImageItem, ...] = ()
    dpi_median: float | None = None
    dpi_outliers: tuple[int, ...] = ()  # indices em `items`
    color_space_mix: tuple[str, ...] = ()
    overlaps_text: tuple[int, ...] = ()  # indices em `items`
    introduced_after_first_revision: tuple[int, ...] = ()  # indices em `items`
    double_quantized: tuple[int, ...] = ()  # indices em `items`
    size_outliers: tuple[int, ...] = ()  # indices em `items`; bbox fora do padrao (IMG-002)
    pages_com_contagem_anomala: tuple[int, ...] = ()  # numeros de pagina (IMG-006)


# ---------------------------------------------------------------------------
# 7.3.6 text
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TextBlock:
    bbox: tuple[float, float, float, float]
    text_hash: str
    char_count: int


@dataclass(frozen=True)
class TextPage:
    page: int
    blocks: tuple[TextBlock, ...] = ()
    has_invisible_text: bool = False


@dataclass(frozen=True)
class Text:
    available: bool
    unavailable_reason: str | None = None
    pages: tuple[TextPage, ...] = ()


# ---------------------------------------------------------------------------
# 7.3.7 signatures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MudancaAposAssinatura:
    revision: int
    benign: bool
    description: str


@dataclass(frozen=True)
class SignatureItem:
    index: int
    field_name: str
    byte_range: tuple[int, int, int, int] | None
    covers_whole_file: bool
    digest_matches: bool
    signer_common_name: str | None = None
    signing_time_claimed: datetime | None = None
    revisions_after: int = 0
    changes_after: tuple[MudancaAposAssinatura, ...] = ()
    docmdp_level: int | None = None
    docmdp_violated: bool = False


@dataclass(frozen=True)
class Signatures:
    available: bool
    unavailable_reason: str | None = None
    count: int = 0
    items: tuple[SignatureItem, ...] = ()


# ---------------------------------------------------------------------------
# 7.3.8 processing
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Processing:
    available: bool
    unavailable_reason: str | None = None
    ocr_detected: bool = False
    ocr_evidence: str | None = None
    virtual_printer: bool = False
    producer_chain: tuple[str, ...] = ()
    editor_over_generator: bool = False
    flattened: bool = False
    reexport_without_history: bool = False
    conversion_declared: str | None = None
    producer_institucional: bool = False
    """Nao esta na spec original -- computado pelo normalizador (infra, com I/O)
    lendo config/produtores_institucionais.txt, para manter o dominio puro
    (mitigador MIT-02, spec 10.4 e 9.7)."""


# ---------------------------------------------------------------------------
# raiz
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class NormalizedDocumentModel:
    """MND -- spec secao 7.3. Unico insumo do motor de regras."""

    metadata: Metadata
    structure: Structure
    revisions: Revisions
    fonts: Fonts
    images: Images
    text: Text
    signatures: Signatures
    processing: Processing


DOMINIOS_MND = (
    "metadata",
    "structure",
    "revisions",
    "fonts",
    "images",
    "text",
    "signatures",
    "processing",
)
