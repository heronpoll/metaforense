"""ESTRUTURA (STRU) -- 14 regras (spec secao 9.2)."""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules._util import fracao_sobreposta
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("structure",)


def _c_stru_001(mnd: NormalizedDocumentModel) -> bool:
    return mnd.structure.eof_count > 1


STRU_001 = RuleSpec(
    id="STRU-001",
    name="Atualização incremental presente",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster="revisao",
    requires=_EV,
    condition=_c_stru_001,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo guarda mais de uma versão de si mesmo",
    message_technical="structure.eof_count > 1",
    false_positives=(
        "Assinatura digital, preenchimento de formulário e anotações usam esse "
        "mecanismo por definição"
    ),
)


def _c_stru_002(mnd: NormalizedDocumentModel) -> bool:
    r = mnd.revisions
    return r.count > 1 and any(item.recovered for item in r.items) and len(r.content_divergence) > 0


def _ev_stru_002(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    paginas = tuple(sorted({p for d in mnd.revisions.content_divergence for p in d.pages}))
    return EvidenceSpec(kind=TipoEvidencia.REVISION_COMPARISON, pages=paginas)


STRU_002 = RuleSpec(
    id="STRU-002",
    name="Revisão anterior recuperável e divergente",
    category="structure",
    severity=Severidade.ALTA,
    penalty=-25,
    evidence_class=ClasseEvidencia.A,
    cluster="revisao",
    requires=("structure", "revisions"),
    condition=_c_stru_002,
    evidence=_ev_stru_002,
    message_user="Página {pagina} alterada após a criação",
    message_technical=(
        "revisions.count > 1 and any(r.recovered) and revisions.content_divergence != []"
    ),
    false_positives=(
        "Exige divergência de conteúdo de página, não mera presença de revisão -- isso "
        "já exclui assinatura, formulário e anotação"
    ),
)


def _c_stru_003(mnd: NormalizedDocumentModel) -> bool:
    return mnd.structure.xref_reconstructed


STRU_003 = RuleSpec(
    id="STRU-003",
    name="xref danificado / reconstruído",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_003,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="A tabela interna de referências estava danificada e foi reconstruída",
    message_technical="structure.xref_reconstructed",
    false_positives=(
        "Arquivos truncados em transferência; PDFs gerados por ferramentas mal-comportadas"
    ),
)


def _c_stru_004(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.structure.orphan_objects) > 0


STRU_004 = RuleSpec(
    id="STRU-004",
    name="Objetos órfãos",
    category="structure",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_004,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="Há objetos internos que nenhuma página utiliza",
    message_technical="len(structure.orphan_objects) > 0",
    false_positives="Editores deixam objetos residuais rotineiramente",
)


def _c_stru_005(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.structure.overwritten_objects) > 0


STRU_005 = RuleSpec(
    id="STRU-005",
    name="Objeto sobrescrito em revisão posterior",
    category="structure",
    severity=Severidade.ALTA,
    penalty=-20,
    evidence_class=ClasseEvidencia.A,
    cluster="revisao",
    requires=_EV,
    condition=_c_stru_005,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="Um elemento interno foi substituído em versão posterior",
    message_technical="structure.overwritten_objects != []",
    false_positives=(
        "Atualização de metadados por ferramenta de otimização também sobrescreve objetos"
    ),
)


def _c_stru_006(mnd: NormalizedDocumentModel) -> bool:
    return not mnd.structure.trailer_size_consistent


STRU_006 = RuleSpec(
    id="STRU-006",
    name="/Size do trailer inconsistente",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_006,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="A contagem interna de objetos não confere",
    message_technical="not structure.trailer_size_consistent",
    false_positives="Arquivos gerados por bibliotecas que não atualizam o trailer",
)


def _c_stru_007(mnd: NormalizedDocumentModel) -> bool:
    s = mnd.structure
    if s.pdf_version_header is None or s.pdf_version_catalog is None:
        return False
    return s.pdf_version_header != s.pdf_version_catalog


STRU_007 = RuleSpec(
    id="STRU-007",
    name="Versão do header ≠ /Version do catálogo",
    category="structure",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_007,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="A versão declarada no início e no corpo do arquivo é diferente",
    message_technical="pdf_version_header != pdf_version_catalog",
    false_positives="Comum após conversão entre versões de PDF",
)


def _c_stru_008(mnd: NormalizedDocumentModel) -> bool:
    s = mnd.structure
    return s.linearized and s.linearization_valid is False


STRU_008 = RuleSpec(
    id="STRU-008",
    name="Linearização inconsistente",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-8,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_008,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo declara otimização para leitura em rede, mas os dados não conferem",
    message_technical="structure.linearized and not structure.linearization_valid",
    false_positives="Edição posterior de arquivo linearizado invalida a estrutura sem intenção",
)


def _c_stru_009(mnd: NormalizedDocumentModel) -> bool:
    ativo = mnd.structure.active_content
    return ativo.javascript or ativo.open_action or ativo.launch or ativo.embedded_files > 0


STRU_009 = RuleSpec(
    id="STRU-009",
    name="Conteúdo ativo presente",
    category="structure",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_stru_009,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo contém conteúdo executável ou ação automática",
    message_technical="any(structure.active_content.values())",
    false_positives=(
        "Formulários interativos e PDFs de sistemas usam JavaScript legitimamente. Não penaliza"
    ),
)


def _c_stru_010(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.structure.unusual_filters) > 0


STRU_010 = RuleSpec(
    id="STRU-010",
    name="Filtros de stream incomuns",
    category="structure",
    severity=Severidade.BAIXA,
    penalty=-4,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_010,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo usa codificações internas fora do comum",
    message_technical="structure.unusual_filters != []",
    false_positives="Compressores agressivos e geradores antigos",
)


def _c_stru_011(mnd: NormalizedDocumentModel) -> bool:
    qc = mnd.structure.qpdf_check
    if qc is None:
        return False
    return qc.returncode != 0 and len(qc.errors) > 0


STRU_011 = RuleSpec(
    id="STRU-011",
    name="Erros em qpdf --check",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_011,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="A verificação estrutural apontou erros no arquivo",
    message_technical="qpdf_check.returncode != 0 and qpdf_check.errors != []",
    false_positives="Arquivos grandes ou gerados por ferramentas antigas acumulam avisos benignos",
)


def _c_stru_012(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.structure.page_structure_outliers) > 0


STRU_012 = RuleSpec(
    id="STRU-012",
    name="Página estruturalmente divergente",
    category="structure",
    severity=Severidade.ALTA,
    penalty=-20,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_stru_012,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.PAGE_HIGHLIGHT, pages=mnd.structure.page_structure_outliers
    ),
    message_user="A página {pagina} tem estrutura muito diferente das demais",
    message_technical="structure.page_structure_outliers != []",
    false_positives="Páginas de capa, anexos e páginas rotacionadas diferem legitimamente",
)


def _c_stru_013(mnd: NormalizedDocumentModel) -> bool:
    return any(p.created_in_revision > 1 for p in mnd.structure.pages)


def _ev_stru_013(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    paginas = tuple(p.page for p in mnd.structure.pages if p.created_in_revision > 1)
    return EvidenceSpec(kind=TipoEvidencia.PAGE_HIGHLIGHT, pages=paginas)


STRU_013 = RuleSpec(
    id="STRU-013",
    name="Página adicionada em revisão posterior",
    category="structure",
    severity=Severidade.ALTA,
    penalty=-25,
    evidence_class=ClasseEvidencia.A,
    cluster="revisao",
    requires=_EV,
    condition=_c_stru_013,
    evidence=_ev_stru_013,
    message_user="Uma página foi acrescentada depois da criação",
    message_technical="any(p.created_in_revision > 1 for p in pages)",
    false_positives="Anexação legítima de documentos complementares",
)


def _c_stru_014(mnd: NormalizedDocumentModel) -> bool:
    anotacoes = mnd.structure.flattened_annotations
    if not anotacoes:
        return False
    blocos_por_pagina: dict[int, list[tuple[float, float, float, float]]] = {}
    for tp in mnd.text.pages:
        blocos_por_pagina[tp.page] = [b.bbox for b in tp.blocks]
    for anot in anotacoes:
        for bbox_texto in blocos_por_pagina.get(anot.page, []):
            if fracao_sobreposta(bbox_texto, anot.bbox) >= 0.5:
                return True
    return False


STRU_014 = RuleSpec(
    id="STRU-014",
    name="Anotação achatada sobre conteúdo",
    category="structure",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=("structure", "text"),
    condition=_c_stru_014,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.IMAGE_OVERLAY,
        pages=tuple(a.page for a in mnd.structure.flattened_annotations),
        highlight_regions=tuple(a.bbox for a in mnd.structure.flattened_annotations),
    ),
    message_user="Há uma anotação incorporada sobre uma área de texto",
    message_technical="structure.flattened_annotations overlapping text bbox",
    false_positives="Carimbos institucionais e assinaturas visuais achatadas",
)


TODAS = (
    STRU_001,
    STRU_002,
    STRU_003,
    STRU_004,
    STRU_005,
    STRU_006,
    STRU_007,
    STRU_008,
    STRU_009,
    STRU_010,
    STRU_011,
    STRU_012,
    STRU_013,
    STRU_014,
)
