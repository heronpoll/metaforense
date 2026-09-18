"""METADADOS (META) -- 13 regras (spec secao 9.1)."""

from __future__ import annotations

from datetime import datetime, timezone

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules import reference_lists as ref
from metaforense.domain.rules._util import segundos_entre
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("metadata",)


def _ev_metadados() -> EvidenceSpec:
    return EvidenceSpec(kind=TipoEvidencia.METADATA_DIFF)


def _c_meta_001(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    if d is None:
        return False
    delta = segundos_entre(d.modification, d.creation)
    return delta is not None and delta > 60


META_001 = RuleSpec(
    id="META-001",
    name="Modificação posterior à criação",
    category="metadata",
    severity=Severidade.BAIXA,
    penalty=-3,
    evidence_class=ClasseEvidencia.B,
    cluster="save-unico",
    requires=_EV,
    condition=_c_meta_001,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O arquivo foi salvo novamente depois de criado",
    message_technical="dates.modification > dates.creation + 60s",
    false_positives=(
        "Praticamente universal. Ocorre em assinatura digital, anotações, otimização, "
        "OCR e conversão para PDF/A. Penalidade mínima e participa de cluster"
    ),
)


def _c_meta_002(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    if d is None or d.modification is None or d.creation is None:
        return False
    return d.modification < d.creation


META_002 = RuleSpec(
    id="META-002",
    name="Data de modificação anterior à criação",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_meta_002,
    evidence=lambda mnd: _ev_metadados(),
    message_user="A data de modificação é anterior à data de criação",
    message_technical="dates.modification < dates.creation",
    false_positives="Relógio do computador desajustado; fusos mal gravados por ferramentas antigas",
)


def _c_meta_003(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    if d is None:
        return False
    delta = segundos_entre(d.xmp_modify, d.modification)
    return delta is not None and abs(delta) > 60


META_003 = RuleSpec(
    id="META-003",
    name="XMP ModifyDate divergente de DocInfo",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-8,
    evidence_class=ClasseEvidencia.B,
    cluster="save-unico",
    requires=_EV,
    condition=_c_meta_003,
    evidence=lambda mnd: _ev_metadados(),
    message_user="As duas fontes de data do arquivo discordam entre si",
    message_technical="abs(dates.xmp_modify - dates.modification) > 60s",
    false_positives=(
        "Ferramentas que atualizam DocInfo sem atualizar XMP. Comum em processamento em lote"
    ),
)


def _c_meta_004(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    if d is None:
        return False
    delta = segundos_entre(d.xmp_create, d.creation)
    return delta is not None and abs(delta) > 60


META_004 = RuleSpec(
    id="META-004",
    name="XMP CreateDate divergente de DocInfo",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-8,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_meta_004,
    evidence=lambda mnd: _ev_metadados(),
    message_user="As duas fontes de data de criação discordam entre si",
    message_technical="abs(dates.xmp_create - dates.creation) > 60s",
    false_positives="Idem META-003",
)


def _c_meta_005(mnd: NormalizedDocumentModel) -> bool:
    p = mnd.metadata.producers
    if p is None:
        return False
    return ref.eh_producer_de_familia(p.creator, ref.SUITES_OFFICE) and ref.eh_producer_de_familia(
        p.producer, ref.EDITORES_PDF
    )


META_005 = RuleSpec(
    id="META-005",
    name="Par Creator/Producer incompatível",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster="edicao-pdf",
    requires=_EV,
    condition=_c_meta_005,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O programa que criou e o que processou o arquivo são de famílias diferentes",
    message_technical="producers.creator ∈ SUITES_OFFICE and producers.producer ∈ EDITORES_PDF",
    false_positives=(
        "Fluxo corporativo legítimo: gerar no Word e otimizar no Acrobat é padrão em "
        "muitas organizações"
    ),
)


def _c_meta_006(mnd: NormalizedDocumentModel) -> bool:
    p = mnd.metadata.producers
    if p is None:
        return False
    return ref.eh_producer_de_familia(p.producer, ref.EDITORES_PDF)


META_006 = RuleSpec(
    id="META-006",
    name="Producer de editor, não de gerador",
    category="metadata",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster="edicao-pdf",
    requires=_EV,
    condition=_c_meta_006,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O arquivo passou por um editor de PDF",
    message_technical="producers.producer ∈ EDITORES_PDF",
    false_positives=(
        "Editores também são usados para juntar, comprimir e proteger arquivos legítimos"
    ),
)


def _c_meta_007(mnd: NormalizedDocumentModel) -> bool:
    return not mnd.metadata.docinfo and not mnd.metadata.xmp_present


META_007 = RuleSpec(
    id="META-007",
    name="Ausência total de metadados",
    category="metadata",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_meta_007,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O arquivo não tem metadados",
    message_technical="not docinfo and not xmp_present",
    false_positives=(
        "Documentos digitalizados e PDFs gerados por sistemas frequentemente não gravam "
        "metadados. Não penaliza"
    ),
)


def _c_meta_008(mnd: NormalizedDocumentModel) -> bool:
    # Nota (DECISOES.md DEC-05): a formula literal da spec e um XOR
    # (docinfo_empty != (not xmp_present)), que tambem dispara quando o
    # documento simplesmente nunca teve XMP -- o caso mais comum de PDF,
    # nao uma limpeza seletiva. Restrito ao sentido que corresponde ao nome
    # e ao falso-positivo da regra: DocInfo esvaziado enquanto o XMP
    # permanece presente.
    return mnd.metadata.docinfo_empty and mnd.metadata.xmp_present


META_008 = RuleSpec(
    id="META-008",
    name="Limpeza seletiva de metadados",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_meta_008,
    evidence=lambda mnd: _ev_metadados(),
    message_user="Parte dos metadados foi removida, parte permaneceu",
    message_technical="docinfo_empty != (not xmp_present)",
    false_positives="Ferramentas de anonimização removem apenas um dos conjuntos",
)


def _c_meta_009(mnd: NormalizedDocumentModel) -> bool:
    salvos = [e for e in mnd.metadata.xmp_history if e.action == "saved"]
    return len(salvos) >= 2


META_009 = RuleSpec(
    id="META-009",
    name="Histórico xmpMM revela edições",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_meta_009,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O histórico interno do arquivo registra duas ou mais edições",
    message_technical='len([e for e in xmp_history if e.action == "saved"]) >= 2',
    false_positives="O próprio Adobe grava histórico em fluxos legítimos de revisão editorial",
)


def _c_meta_010(mnd: NormalizedDocumentModel) -> bool:
    doc_id = mnd.metadata.xmp.get("xmpMM:DocumentID")
    inst_id = mnd.metadata.xmp.get("xmpMM:InstanceID")
    if not doc_id or not inst_id:
        return False
    return doc_id != inst_id and mnd.structure.eof_count == 1


META_010 = RuleSpec(
    id="META-010",
    name="DocumentID ≠ InstanceID sem revisão",
    category="metadata",
    severity=Severidade.BAIXA,
    penalty=-4,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=("metadata", "structure"),
    condition=_c_meta_010,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O identificador interno mudou sem que houvesse nova versão",
    message_technical="xmp.DocumentID != xmp.InstanceID and structure.eof_count == 1",
    false_positives="Merge de documentos; regeneração por ferramenta de otimização",
)


def _c_meta_011(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    return d is not None and not d.timezones_consistent


META_011 = RuleSpec(
    id="META-011",
    name="Fusos horários inconsistentes",
    category="metadata",
    severity=Severidade.BAIXA,
    penalty=-3,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_meta_011,
    evidence=lambda mnd: _ev_metadados(),
    message_user="As datas do arquivo usam fusos horários diferentes entre si",
    message_technical="not dates.timezones_consistent",
    false_positives="Documento processado em máquinas de fusos distintos",
)


def _c_meta_012(mnd: NormalizedDocumentModel) -> bool:
    d = mnd.metadata.dates
    if d is None or d.creation is None:
        return False
    agora = datetime.now(tz=d.creation.tzinfo or timezone.utc)
    return d.creation > agora


META_012 = RuleSpec(
    id="META-012",
    name="Data de criação futura",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_meta_012,
    evidence=lambda mnd: _ev_metadados(),
    message_user="A data de criação está no futuro",
    message_technical="dates.creation > document.analyzed_at",
    false_positives="Relógio do computador de origem desajustado",
)


def _c_meta_013(mnd: NormalizedDocumentModel) -> bool:
    ids = mnd.metadata.ids
    return ids is not None and not ids.id_pair_matches


META_013 = RuleSpec(
    id="META-013",
    name="Par /ID do trailer divergente",
    category="metadata",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster="save-unico",
    requires=_EV,
    condition=_c_meta_013,
    evidence=lambda mnd: _ev_metadados(),
    message_user="O par de identificadores do arquivo está diferente",
    message_technical="not ids.id_pair_matches",
    false_positives="Presente em praticamente todo PDF salvo novamente. Participa de cluster",
)


TODAS = (
    META_001,
    META_002,
    META_003,
    META_004,
    META_005,
    META_006,
    META_007,
    META_008,
    META_009,
    META_010,
    META_011,
    META_012,
    META_013,
)
