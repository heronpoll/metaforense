"""FONTES (FONT) -- 7 regras (spec secao 9.3)."""

from __future__ import annotations

import re

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("fonts",)
_EV_ESTR = ("fonts", "structure")

_NOME_ATIPICO = re.compile(r"[^A-Za-z0-9+\-_. ]")


def _c_font_001(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.fonts.single_page_fonts) > 0 and mnd.structure.page_count > 2


FONT_001 = RuleSpec(
    id="FONT-001",
    name="Fonte em página única",
    category="fonts",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster="insercao-texto",
    requires=_EV_ESTR,
    condition=_c_font_001,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.FONT_TABLE, pages=tuple(f.page for f in mnd.fonts.single_page_fonts)
    ),
    message_user="A página {pagina} usa uma fonte que não aparece em nenhuma outra",
    message_technical="fonts.single_page_fonts != [] and structure.page_count > 2",
    false_positives="Páginas de capa e anexos de origem distinta",
)


def _c_font_002(mnd: NormalizedDocumentModel) -> bool:
    return mnd.fonts.embedded_ratio >= 0.9 and any(not f.embedded for f in mnd.fonts.items)


FONT_002 = RuleSpec(
    id="FONT-002",
    name="Fonte não incorporada isolada",
    category="fonts",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_font_002,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="Uma das fontes não está incorporada, ao contrário das demais",
    message_technical="fonts.embedded_ratio >= 0.9 and any(not f.embedded)",
    false_positives=(
        "Fontes padrão do sistema (Helvetica, Times) dispensam incorporação por especificação"
    ),
)


def _c_font_003(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.fonts.duplicate_subsets) > 0


FONT_003 = RuleSpec(
    id="FONT-003",
    name="Subset duplicado da mesma fonte",
    category="fonts",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster="insercao-texto",
    requires=_EV,
    condition=_c_font_003,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.FONT_TABLE,
        pages=tuple(p for d in mnd.fonts.duplicate_subsets for p in d.minority_pages),
    ),
    message_user="A fonte da página {pagina} foi incorporada separadamente das demais",
    message_technical="fonts.duplicate_subsets != []",
    false_positives=(
        "Merge de PDFs produz o mesmo padrão legitimamente. Rebaixada para Baixa quando há "
        "evidência de merge no histórico XMP"
    ),
)


def _c_font_004(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.fonts.type_mix) >= 3


FONT_004 = RuleSpec(
    id="FONT-004",
    name="Mistura de tipos de fonte",
    category="fonts",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_font_004,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="O arquivo mistura três ou mais tecnologias de fonte",
    message_technical="len(fonts.type_mix) >= 3",
    false_positives="Documentos montados a partir de várias origens",
)


def _c_font_005(mnd: NormalizedDocumentModel) -> bool:
    return "Type3" in mnd.fonts.type_mix


FONT_005 = RuleSpec(
    id="FONT-005",
    name="Fonte Type3 presente",
    category="fonts",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_font_005,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="O arquivo usa um tipo de fonte pouco comum",
    message_technical='"Type3" in fonts.type_mix',
    false_positives="Geradores científicos (TeX) e de engenharia usam Type3 rotineiramente",
)


def _c_font_006(mnd: NormalizedDocumentModel) -> bool:
    return any(_NOME_ATIPICO.search(f.base_name) for f in mnd.fonts.items)


FONT_006 = RuleSpec(
    id="FONT-006",
    name="Nome de fonte não padrão",
    category="fonts",
    severity=Severidade.BAIXA,
    penalty=-3,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_font_006,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="Há fonte com nomenclatura fora do padrão",
    message_technical="regex de nomenclatura atipica sobre base_name",
    false_positives="Fontes corporativas customizadas",
)


def _c_font_007(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.fonts.items) == 0


FONT_007 = RuleSpec(
    id="FONT-007",
    name="Documento sem fontes",
    category="fonts",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_font_007,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="O arquivo não contém texto, apenas imagem",
    message_technical="fonts.items == []",
    false_positives="Documento digitalizado sem OCR. Não penaliza",
)


TODAS = (FONT_001, FONT_002, FONT_003, FONT_004, FONT_005, FONT_006, FONT_007)
