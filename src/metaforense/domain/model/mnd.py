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

from metaforense.domain.model.document_type import ClasseProdutor, TipoDocumento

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
# producao -- eixo de Procedencia (DEC-10; XVAL_001, PROCESS_001, ORIGIN_001)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Producao:
    """Impressao digital de producao do arquivo.

    A classe declarada vem do metadado (`Producer`/`Creator`); a classe
    inferida vem da estrutura interna do arquivo. Metadado se apaga em dez
    segundos -- a estrutura, nao. Divergencia entre as duas e o indicador
    XVAL_001 do catalogo forense.
    """

    available: bool
    unavailable_reason: str | None = None

    classe_creator: ClasseProdutor = ClasseProdutor.DESCONHECIDO
    classe_producer: ClasseProdutor = ClasseProdutor.DESCONHECIDO
    classe_inferida_pela_estrutura: ClasseProdutor = ClasseProdutor.DESCONHECIDO

    tem_marcacao_estrutural: bool = False
    """Presenca de /StructTreeRoot -- usado por PROCESS_001."""

    tem_xmp_history: bool = False
    """Presenca de xmpMM:History -- usado por META_003."""

    usa_transparencia: bool = False
    usa_blend_modes: bool = False
    """Grupos de transparencia e blend modes: marca de ferramenta de design;
    sistema emissor praticamente nunca usa."""

    texto_posicionado_por_glifo: bool = False
    """Texto posicionado glifo a glifo em vez de fluido -- marca de ferramenta
    de design. Manifesta-se na extracao como palavras coladas."""

    estilo_xref: str | None = None
    """"tabela_classica" | "stream" | "hibrido" -- parte da assinatura de sintaxe."""

    padrao_nomes_recursos: tuple[str, ...] = ()
    """Amostra dos nomes de recurso (/F1, /g0s0, /GS0): assinatura do gerador."""

    operadores_frequentes: tuple[str, ...] = ()
    """Operadores mais usados no fluxo de conteudo -- vocabulario do gerador."""


# ---------------------------------------------------------------------------
# tipografia -- forense tipografica (FONT_001)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColisaoSubsetTag:
    """Mesmo prefixo de subset em programas de fonte divergentes (FONT_001)."""

    subset_tag: str
    nomes: tuple[str, ...]
    motivo_divergencia: str


@dataclass(frozen=True)
class Tipografia:
    available: bool
    unavailable_reason: str | None = None
    corpos_utilizados: tuple[float, ...] = ()
    corpos_nao_canonicos: tuple[float, ...] = ()
    """Corpos fracionarios fora do conjunto tipico de sistema emissor."""
    colisoes_subset_tag: tuple[ColisaoSubsetTag, ...] = ()
    fontes_sem_tounicode: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# geometria -- oclusao e layout (TEXT_001)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Oclusao:
    """Conteudo desenhado por cima de texto preexistente (TEXT_001).

    `texto_ocultado` guarda o texto em claro que ficou por baixo. E a unica
    situacao em que o MND guarda texto legivel, e a spec 7.3.6 a prevê
    explicitamente: "o texto em claro (...) so e materializado quando e a
    propria evidencia (ex.: texto sob imagem sobreposta)".
    """

    pagina: int
    tipo: str  # "texto_sobre_texto" | "forma_sobre_texto" | "imagem_sobre_texto"
    texto_ocultado: str
    texto_sobreposto: str
    bbox: tuple[float, float, float, float]
    fracao_coberta: float


@dataclass(frozen=True)
class TextoForaDaCaixa:
    pagina: int
    texto: str
    bbox_texto: tuple[float, float, float, float]
    bbox_caixa: tuple[float, float, float, float]
    transbordo_pt: float


@dataclass(frozen=True)
class Geometria:
    available: bool
    unavailable_reason: str | None = None
    oclusoes: tuple[Oclusao, ...] = ()
    texto_fora_da_caixa: tuple[TextoForaDaCaixa, ...] = ()
    paginas_com_desalinhamento: tuple[int, ...] = ()
    rotacao_residual: tuple[int, ...] = ()

    oclusao_por_forma_avaliavel: bool = False
    """Se a cobertura de texto por forma opaca (TEXT_001) pôde ser medida.

    Exige saber a ordem de desenho: uma forma só cobre o texto se foi
    desenhada depois dele. A extração de geometria atual não expõe essa
    ordem, e sem ela um realce de texto comum -- retângulo colorido com as
    próprias palavras dentro -- é indistinguível de um remendo com valor
    novo por cima. Enquanto for assim, GEO-002 sai como NAO_AVALIADA: o
    indicador existe e é reconhecido, mas não é medido.
    """


# ---------------------------------------------------------------------------
# conteudo -- coerencia interna (DEC-10, eixo 3)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ValorMonetario:
    valor_centavos: int
    pagina: int
    texto_original: str
    rotulo_proximo: str | None = None


@dataclass(frozen=True)
class DivergenciaAritmetica:
    """Soma das parcelas nao reconcilia com o total declarado."""

    descricao: str
    soma_parcelas_centavos: int
    total_declarado_centavos: int
    diferenca_centavos: int
    pagina: int


@dataclass(frozen=True)
class DocumentoIdentificador:
    """CPF/CNPJ encontrado no documento e resultado do digito verificador."""

    tipo: str  # "cpf" | "cnpj"
    valor: str
    digito_confere: bool


@dataclass(frozen=True)
class LinhaDigitavel:
    valor_bruto: str
    tipo: str  # "boleto" | "arrecadacao" | "desconhecido"
    digitos_conferem: bool | None
    valor_embutido_centavos: int | None


@dataclass(frozen=True)
class Conteudo:
    available: bool
    unavailable_reason: str | None = None
    valores: tuple[ValorMonetario, ...] = ()
    divergencias_aritmeticas: tuple[DivergenciaAritmetica, ...] = ()
    anos_referenciados: tuple[int, ...] = ()
    anos_incoerentes: tuple[int, ...] = ()
    identificadores: tuple[DocumentoIdentificador, ...] = ()
    linhas_digitaveis: tuple[LinhaDigitavel, ...] = ()
    valor_total_declarado_centavos: int | None = None


# ---------------------------------------------------------------------------
# raiz
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class NormalizedDocumentModel:
    """MND -- spec secao 7.3, estendido por DEC-10/DEC-11.

    Unico insumo do motor de regras (invariante 5).
    """

    metadata: Metadata
    structure: Structure
    revisions: Revisions
    fonts: Fonts
    images: Images
    text: Text
    signatures: Signatures
    processing: Processing

    # Domínios de DEC-10/DEC-11. O padrão é "indisponível", não "vazio":
    # um MND montado sem eles realmente não tem esse dado, e as regras
    # correspondentes precisam sair como NAO_AVALIADA (invariante 6).
    producao: Producao = field(
        default_factory=lambda: Producao(
            available=False, unavailable_reason="análise de procedência não executada"
        )
    )
    tipografia: Tipografia = field(
        default_factory=lambda: Tipografia(
            available=False, unavailable_reason="análise tipográfica não executada"
        )
    )
    geometria: Geometria = field(
        default_factory=lambda: Geometria(
            available=False, unavailable_reason="análise geométrica não executada"
        )
    )
    conteudo: Conteudo = field(
        default_factory=lambda: Conteudo(
            available=False, unavailable_reason="análise de conteúdo não executada"
        )
    )
    tipo_declarado: TipoDocumento = TipoDocumento.NAO_DECLARADO
    """O que o analista declarou que o documento deveria ser (DEC-10)."""


DOMINIOS_MND = (
    "metadata",
    "structure",
    "revisions",
    "fonts",
    "images",
    "text",
    "signatures",
    "processing",
    "producao",
    "tipografia",
    "geometria",
    "conteudo",
)
