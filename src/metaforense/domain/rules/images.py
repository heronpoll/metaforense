"""IMAGENS (IMG) -- 8 regras (spec secao 9.4).

Os sinais geometricos e de ordem no content stream (sobreposicao de texto,
recompressao, insercao apos revisao) sao pre-calculados pelo normalizador
(infra, que tem acesso a pikepdf/Pillow) e chegam prontos nas listas de
indices de `images.*` -- a regra so verifica presenca, mantendo o dominio
livre de geometria/parsing.
"""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("images",)


def _paginas_dos_indices(mnd: NormalizedDocumentModel, indices: tuple[int, ...]) -> tuple[int, ...]:
    itens = mnd.images.items
    return tuple(itens[i].page for i in indices if i < len(itens))


def _c_img_001(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.dpi_outliers) > 0


IMG_001 = RuleSpec(
    id="IMG-001",
    name="DPI divergente entre páginas",
    category="images",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_img_001,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY, pages=_paginas_dos_indices(mnd, mnd.images.dpi_outliers)
    ),
    message_user="A resolução das imagens varia muito entre as páginas",
    message_technical="images.dpi_outliers != [] (desvio > 20% da mediana)",
    false_positives="Documento montado a partir de digitalizações de equipamentos diferentes",
)


def _c_img_002(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.size_outliers) > 0


IMG_002 = RuleSpec(
    id="IMG-002",
    name="Imagem incompatível com a página",
    category="images",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_img_002,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY, pages=_paginas_dos_indices(mnd, mnd.images.size_outliers)
    ),
    message_user="Uma imagem tem dimensões incompatíveis com o restante do documento",
    message_technical="bbox fora do padrao das demais paginas",
    false_positives="Anexos e ilustrações legítimas",
)


def _c_img_003(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.color_space_mix) >= 3


IMG_003 = RuleSpec(
    id="IMG-003",
    name="Espaços de cor mistos",
    category="images",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_img_003,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.IMAGE_OVERLAY),
    message_user="O arquivo mistura três ou mais perfis de cor",
    message_technical="len(images.color_space_mix) >= 3",
    false_positives="Merge de documentos de origens distintas",
)


def _c_img_004(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.double_quantized) > 0


IMG_004 = RuleSpec(
    id="IMG-004",
    name="Recompressão detectada",
    category="images",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_img_004,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY,
        pages=_paginas_dos_indices(mnd, mnd.images.double_quantized),
    ),
    message_user="Uma das imagens foi comprimida mais de uma vez",
    message_technical="images.double_quantized != []",
    false_positives="Otimização de tamanho por ferramenta de compressão",
)


def _c_img_005(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.overlaps_text) > 0


IMG_005 = RuleSpec(
    id="IMG-005",
    name="Imagem sobreposta a área de texto",
    category="images",
    severity=Severidade.ALTA,
    penalty=-20,
    evidence_class=ClasseEvidencia.B,
    cluster="ocultacao",
    requires=_EV,
    condition=_c_img_005,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY, pages=_paginas_dos_indices(mnd, mnd.images.overlaps_text)
    ),
    message_user="Há uma imagem cobrindo uma área de texto na página {pagina}",
    message_technical="overlap >= 60% and imagem desenhada depois no content stream",
    false_positives=(
        "Marcas d'água, logotipos de rodapé, carimbos e assinaturas visuais. Rebaixada quando "
        "a imagem se repete em todas as páginas na mesma posição; elevada quando ocorre em "
        "página única"
    ),
)


def _c_img_006(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.pages_com_contagem_anomala) > 0


IMG_006 = RuleSpec(
    id="IMG-006",
    name="Contagem de imagens anômala",
    category="images",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_img_006,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY, pages=mnd.images.pages_com_contagem_anomala
    ),
    message_user="A página {pagina} tem muito mais imagens que as demais",
    message_technical="pagina com N imagens >> mediana",
    false_positives="Páginas de anexo fotográfico",
)


def _c_img_007(mnd: NormalizedDocumentModel) -> bool:
    imgs = mnd.images.items
    if not imgs:
        return False
    por_pagina: dict[int, int] = {}
    for item in imgs:
        por_pagina[item.page] = por_pagina.get(item.page, 0) + 1
    uma_por_pagina = all(qtd == 1 for qtd in por_pagina.values())
    dpi_consistente = len(mnd.images.dpi_outliers) == 0
    return uma_por_pagina and dpi_consistente


IMG_007 = RuleSpec(
    id="IMG-007",
    name="Documento digitalizado uniforme",
    category="images",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_img_007,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.IMAGE_OVERLAY),
    message_user="O documento é uma digitalização uniforme",
    message_technical="1 imagem por pagina e DPI consistente",
    false_positives="Não penaliza. É a assinatura de um fluxo de scanner legítimo",
)


def _c_img_008(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.images.introduced_after_first_revision) > 0


IMG_008 = RuleSpec(
    id="IMG-008",
    name="Imagem inserida em revisão posterior",
    category="images",
    severity=Severidade.ALTA,
    penalty=-25,
    evidence_class=ClasseEvidencia.A,
    cluster="ocultacao",
    requires=_EV,
    condition=_c_img_008,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY,
        pages=_paginas_dos_indices(mnd, mnd.images.introduced_after_first_revision),
    ),
    message_user="Uma imagem foi inserida depois da criação do documento",
    message_technical="images.introduced_after_first_revision != []",
    false_positives="Adição legítima de carimbo, logotipo ou assinatura visual",
)


TODAS = (IMG_001, IMG_002, IMG_003, IMG_004, IMG_005, IMG_006, IMG_007, IMG_008)
