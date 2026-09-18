"""PROCESSAMENTO DOCUMENTAL (PROC) -- 6 regras (spec secao 9.6)."""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("processing",)


def _c_proc_001(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.ocr_detected


PROC_001 = RuleSpec(
    id="PROC-001",
    name="Indícios de OCR",
    category="processing",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_proc_001,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O texto do documento foi obtido por reconhecimento óptico",
    message_technical="processing.ocr_detected",
    false_positives="Fluxo padrão de digitalização com OCR. Não penaliza",
)


def _c_proc_002(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.virtual_printer


PROC_002 = RuleSpec(
    id="PROC-002",
    name="Impressão virtual",
    category="processing",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_proc_002,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo foi gerado por uma impressora virtual",
    message_technical="processing.virtual_printer",
    false_positives='"Imprimir em PDF" é fluxo legítimo e muito comum. Não penaliza',
)


def _c_proc_003(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.editor_over_generator


PROC_003 = RuleSpec(
    id="PROC-003",
    name="Cadeia editor → editor",
    category="processing",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster="edicao-pdf",
    requires=_EV,
    condition=_c_proc_003,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo passou por editor de PDF depois de ter sido gerado por outro programa",
    message_technical="processing.editor_over_generator",
    false_positives=(
        "Otimização, compressão e proteção corporativas produzem a mesma cadeia. Convertida "
        "para Informativa quando o Producer é compatível com fluxo institucional conhecido "
        "(mitigador MIT-02)"
    ),
)


def _c_proc_004(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.reexport_without_history


PROC_004 = RuleSpec(
    id="PROC-004",
    name="Reexportação com perda de histórico",
    category="processing",
    severity=Severidade.MEDIA,
    penalty=-10,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_proc_004,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo foi reexportado e o histórico anterior foi perdido",
    message_technical="processing.reexport_without_history",
    false_positives="Conversão para PDF/A remove histórico por especificação",
)


def _c_proc_005(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.conversion_declared is not None


PROC_005 = RuleSpec(
    id="PROC-005",
    name="Conversão de formato declarada",
    category="processing",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_proc_005,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O arquivo foi convertido a partir de outro formato",
    message_technical="processing.conversion_declared is not None",
    false_positives="Universal em documentos de escritório. Não penaliza",
)


def _c_proc_006(mnd: NormalizedDocumentModel) -> bool:
    return mnd.processing.flattened


PROC_006 = RuleSpec(
    id="PROC-006",
    name="Documento achatado",
    category="processing",
    severity=Severidade.BAIXA,
    penalty=-5,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_proc_006,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="Campos ou camadas do documento foram incorporados ao conteúdo",
    message_technical="processing.flattened",
    false_positives="Achatamento é prática padrão antes de distribuir formulários preenchidos",
)


TODAS = (PROC_001, PROC_002, PROC_003, PROC_004, PROC_005, PROC_006)
