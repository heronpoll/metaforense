"""TIPOGRAFIA FORENSE (TIPO) -- 3 regras. Eixo 1 (integridade), família nova.

Sinais tipograficos que nao se veem a olho nu e que denunciam texto inserido
por software diferente do que gerou o documento.

Fundamento na literatura: FONT_001 do Catalogo Consolidado -- colisao do mesmo
prefixo de subset em fontes com programas divergentes aponta que trechos
distintos foram inseridos por softwares distintos, em momentos distintos.
"""

from __future__ import annotations

from metaforense.domain.model.document_type import perfil_de
from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("tipografia",)


# ---------------------------------------------------------------------------
# TIPO-001 -- colisao de prefixo de subset (FONT_001)
# ---------------------------------------------------------------------------


def _c_tipo_001(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.tipografia.colisoes_subset_tag) > 0


def _ev_tipo_001(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    detalhe = "; ".join(
        f"{c.subset_tag}: {c.motivo_divergencia}" for c in mnd.tipografia.colisoes_subset_tag[:3]
    )
    return EvidenceSpec(kind=TipoEvidencia.FONT_TABLE, raw={"colisoes": detalhe})


TIPO_001 = RuleSpec(
    id="TIPO-001",
    name="Mesma identificação de fonte com programas de fonte divergentes",
    category="tipografia",
    severity=Severidade.ALTA,
    penalty=-30,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_tipo_001,
    evidence=_ev_tipo_001,
    message_user=(
        "Duas partes do documento usam a mesma fonte, mas incorporada de formas diferentes"
    ),
    message_technical="tipografia.colisoes_subset_tag != [] (FONT_001)",
    false_positives=(
        "Fusão de PDFs vindos do mesmo lote gerador pode produzir a colisão sem intenção. "
        "Fora disso, o padrão indica que trechos distintos foram inseridos por programas "
        "diferentes, em momentos diferentes"
    ),
)


# ---------------------------------------------------------------------------
# TIPO-002 -- corpos de fonte fora do padrao de sistema emissor
# ---------------------------------------------------------------------------


def _c_tipo_002(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.emitido_por_sistema:
        return False
    return len(mnd.tipografia.corpos_nao_canonicos) >= 3


TIPO_002 = RuleSpec(
    id="TIPO-002",
    name="Corpos de fonte fora do padrão de documento gerado por sistema",
    category="tipografia",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_tipo_002,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.FONT_TABLE,
        raw={
            "corpos": ", ".join(f"{c:g}" for c in mnd.tipografia.corpos_nao_canonicos[:10])
        },
    ),
    message_user="O documento usa muitos tamanhos de letra ligeiramente diferentes entre si",
    message_technical="len(tipografia.corpos_nao_canonicos) >= 3 em tipo emitido por sistema",
    false_positives=(
        "Documento com diagramação rica usa muitos corpos legitimamente. Sistemas de "
        "faturamento usam poucos tamanhos inteiros; corpos fracionários em profusão são "
        "marca de texto dimensionado à mão em ferramenta de design"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# TIPO-003 -- fontes sem ToUnicode misturadas com fontes que o têm
# ---------------------------------------------------------------------------


def _c_tipo_003(mnd: NormalizedDocumentModel) -> bool:
    sem = len(mnd.tipografia.fontes_sem_tounicode)
    return sem > 0 and sem < len(mnd.fonts.items)


TIPO_003 = RuleSpec(
    id="TIPO-003",
    name="Estratégia de incorporação de fonte inconsistente",
    category="tipografia",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=("tipografia", "fonts"),
    condition=_c_tipo_003,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.FONT_TABLE),
    message_user="Parte das fontes do documento foi incorporada de um jeito, parte de outro",
    message_technical="fontes_sem_tounicode parcial em relação a fonts.items",
    false_positives=(
        "Merge de documentos e uso de fonte padrão do sistema ao lado de fonte incorporada "
        "produzem a mesma mistura legitimamente"
    ),
)


TODAS = (TIPO_001, TIPO_002, TIPO_003)
