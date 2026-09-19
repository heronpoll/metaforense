"""GEOMETRIA E OCLUSÃO (GEO) -- 4 regras. Eixo 1 (integridade), família nova.

Oclusao e a forma mais comum de adulteracao amadora: desenha-se algo por cima
do valor original -- outro texto, um retangulo opaco, uma imagem -- e escreve-se
o novo por cima. **O original continua no arquivo, extraivel.**

No documento da homologacao isso aparece como "ICdlieennttieficação para
debito": a palavra "Cliente" do formulario original e o texto "Identificação
para debito" colado por cima, ocupando as mesmas coordenadas. Em documento
emitido por sistema, glifos nunca se sobrepoem.

Fundamento na literatura: TEXT_001 do Catalogo Consolidado.
"""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("geometria",)


# ---------------------------------------------------------------------------
# GEO-001 -- texto por cima de texto (o original fica legivel embaixo)
# ---------------------------------------------------------------------------


def _c_geo_001(mnd: NormalizedDocumentModel) -> bool:
    return any(o.tipo == "texto_sobre_texto" for o in mnd.geometria.oclusoes)


def _ev_geo_001(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    relevantes = [o for o in mnd.geometria.oclusoes if o.tipo == "texto_sobre_texto"]
    paginas = tuple(sorted({o.pagina for o in relevantes}))
    ocultado = " | ".join(o.texto_ocultado for o in relevantes[:5] if o.texto_ocultado)
    return EvidenceSpec(
        kind=TipoEvidencia.PAGE_HIGHLIGHT,
        pages=paginas,
        highlight_regions=tuple(o.bbox for o in relevantes[:10]),
        raw={"texto_recuperado": ocultado},
    )


GEO_001 = RuleSpec(
    id="GEO-001",
    name="Texto escrito por cima de outro texto, que continua legível embaixo",
    category="geometria",
    severity=Severidade.CRITICA,
    penalty=-50,
    evidence_class=ClasseEvidencia.A,
    cluster="oclusao-texto",
    requires=_EV,
    condition=_c_geo_001,
    evidence=_ev_geo_001,
    message_user="Há texto escrito por cima de outro texto na página {pagina}",
    message_technical="geometria.oclusoes com tipo texto_sobre_texto",
    false_positives=(
        "Marca d'água e carimbo sobrepostos ao conteúdo produzem sobreposição legítima. "
        "O que distingue é o texto recuperado por baixo: quando ele é um rótulo ou um "
        "valor do próprio formulário, o documento foi alterado sobre o original"
    ),
)


# ---------------------------------------------------------------------------
# GEO-002 -- forma opaca cobrindo texto (TEXT_001 classico)
# ---------------------------------------------------------------------------


def _c_geo_002(mnd: NormalizedDocumentModel) -> bool:
    return any(
        o.tipo in ("forma_sobre_texto", "imagem_sobre_texto") for o in mnd.geometria.oclusoes
    )


def _ev_geo_002(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    relevantes = [
        o for o in mnd.geometria.oclusoes if o.tipo in ("forma_sobre_texto", "imagem_sobre_texto")
    ]
    paginas = tuple(sorted({o.pagina for o in relevantes}))
    ocultado = " | ".join(o.texto_ocultado for o in relevantes[:5] if o.texto_ocultado)
    return EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY,
        pages=paginas,
        highlight_regions=tuple(o.bbox for o in relevantes[:10]),
        raw={"texto_recuperado": ocultado},
    )


GEO_002 = RuleSpec(
    id="GEO-002",
    name="Elemento opaco cobrindo texto preexistente",
    category="geometria",
    severity=Severidade.ALTA,
    penalty=-35,
    evidence_class=ClasseEvidencia.A,
    cluster="oclusao-texto",
    requires=_EV,
    condition=_c_geo_002,
    evidence=_ev_geo_002,
    message_user=(
        "Há um elemento cobrindo texto na página {pagina}, e esse texto continua no arquivo"
    ),
    message_technical="geometria.oclusoes com tipo forma_sobre_texto ou imagem_sobre_texto",
    false_positives=(
        "Tarja de censura em documento redigido tecnicamente produz o mesmo padrão, e é "
        "legítima. Logotipo e assinatura visual sobre área de texto também"
    ),
    requer_capacidade=("geometria", "oclusao_por_forma_avaliavel"),
)


# ---------------------------------------------------------------------------
# GEO-003 -- texto transbordando a caixa que o contem
# ---------------------------------------------------------------------------


def _c_geo_003(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.geometria.texto_fora_da_caixa) > 0


GEO_003 = RuleSpec(
    id="GEO-003",
    name="Texto ultrapassando o campo que o contém",
    category="geometria",
    severity=Severidade.MEDIA,
    penalty=-15,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_geo_003,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.PAGE_HIGHLIGHT,
        pages=tuple(sorted({t.pagina for t in mnd.geometria.texto_fora_da_caixa})),
        highlight_regions=tuple(t.bbox_texto for t in mnd.geometria.texto_fora_da_caixa[:10]),
    ),
    message_user="Há texto saindo para fora do campo que deveria contê-lo na página {pagina}",
    message_technical="geometria.texto_fora_da_caixa != []",
    false_positives=(
        "Nome longo em campo curto transborda legitimamente em documento de sistema. "
        "O sinal pesa quando o transbordo é grande ou aparece em vários campos"
    ),
)


# ---------------------------------------------------------------------------
# GEO-004 -- desalinhamento de linha de base
# ---------------------------------------------------------------------------


def _c_geo_004(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.geometria.paginas_com_desalinhamento) > 0


GEO_004 = RuleSpec(
    id="GEO-004",
    name="Linhas de texto fora do alinhamento das demais",
    category="geometria",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_geo_004,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.PAGE_HIGHLIGHT, pages=mnd.geometria.paginas_com_desalinhamento
    ),
    message_user="Na página {pagina} há linhas de texto desalinhadas em relação às demais",
    message_technical="geometria.paginas_com_desalinhamento != []",
    false_positives=(
        "Documento com diagramação livre não segue grade. Em fatura, extrato e "
        "contracheque, o alinhamento é rígido, e o desvio de frações de ponto indica "
        "texto reposicionado à mão"
    ),
)


TODAS = (GEO_001, GEO_002, GEO_003, GEO_004)
