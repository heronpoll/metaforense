"""ASSINATURAS DIGITAIS (SIG) -- 6 regras (spec secao 9.5).

Escopo desta categoria: verificacao de integridade do arquivo assinado, nao
validacao de assinatura (invariante 9). Nenhuma chamada a truststore, cadeia
de certificacao, CRL ou OCSP em qualquer regra aqui -- so o que esta dentro
do proprio arquivo (byte range, digest, DocMDP).
"""

from __future__ import annotations

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("signatures",)


def _c_sig_001(mnd: NormalizedDocumentModel) -> bool:
    return mnd.signatures.count == 0


SIG_001 = RuleSpec(
    id="SIG-001",
    name="Sem assinatura digital",
    category="signatures",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_sig_001,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="O documento não possui assinatura digital",
    message_technical="signatures.count == 0",
    false_positives="Maioria dos documentos. Não penaliza",
)


def _c_sig_002(mnd: NormalizedDocumentModel) -> bool:
    return any(
        s.digest_matches and s.covers_whole_file and s.revisions_after == 0
        for s in mnd.signatures.items
    )


SIG_002 = RuleSpec(
    id="SIG-002",
    name="Conteúdo confere com o assinado",
    category="signatures",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.C,
    cluster=None,
    requires=_EV,
    condition=_c_sig_002,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="O conteúdo confere com o que foi assinado",
    message_technical="digest_matches and covers_whole_file and revisions_after == 0",
    false_positives="—",
)
"""Mitigador (spec 10.4, MIT-01) -- nao penaliza; consumido pelo motor de score."""


def _c_sig_003(mnd: NormalizedDocumentModel) -> bool:
    return any(not s.digest_matches for s in mnd.signatures.items)


SIG_003 = RuleSpec(
    id="SIG-003",
    name="Conteúdo não confere com o assinado",
    category="signatures",
    severity=Severidade.CRITICA,
    penalty=-60,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_sig_003,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="O conteúdo do arquivo não confere com o que foi assinado",
    message_technical="not digest_matches",
    false_positives=(
        "Arquivo corrompido em transferência produz o mesmo resultado -- a evidência não "
        "distingue corrupção de alteração deliberada, e o relatório deve dizer isso"
    ),
)


def _c_sig_004(mnd: NormalizedDocumentModel) -> bool:
    return any(s.revisions_after > 0 for s in mnd.signatures.items)


def _severidade_sig_004(mnd: NormalizedDocumentModel) -> tuple[Severidade, int]:
    todas_benignas = all(
        change.benign for s in mnd.signatures.items for change in s.changes_after
    )
    if todas_benignas:
        return (Severidade.ALTA, -30)
    return (Severidade.CRITICA, -50)


SIG_004 = RuleSpec(
    id="SIG-004",
    name="Arquivo modificado após a assinatura",
    category="signatures",
    severity=Severidade.ALTA,  # valor base; ver severidade_dinamica
    penalty=-30,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_sig_004,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="O arquivo foi alterado depois de assinado",
    message_technical="revisions_after > 0",
    false_positives=(
        "Assinaturas múltiplas em sequência, carimbo de tempo LTV e preenchimento de campo "
        "permitido por DocMDP nível 2 ou 3 são legítimos. A análise diferencial do pyHanko "
        "classifica essas alterações como benignas e a regra respeita essa classificação "
        "(changes_after[].benign)"
    ),
    severidade_dinamica=_severidade_sig_004,
)


def _c_sig_005(mnd: NormalizedDocumentModel) -> bool:
    return any(not s.covers_whole_file for s in mnd.signatures.items)


SIG_005 = RuleSpec(
    id="SIG-005",
    name="Assinatura não cobre o arquivo inteiro",
    category="signatures",
    severity=Severidade.CRITICA,
    penalty=-50,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_sig_005,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="A assinatura não cobre todo o arquivo",
    message_technical="not covers_whole_file",
    false_positives="Alguns geradores antigos produzem ByteRange incompleto sem intenção maliciosa",
)


def _c_sig_006(mnd: NormalizedDocumentModel) -> bool:
    return any(s.docmdp_violated for s in mnd.signatures.items)


SIG_006 = RuleSpec(
    id="SIG-006",
    name="Violação de política DocMDP",
    category="signatures",
    severity=Severidade.CRITICA,
    penalty=-60,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_sig_006,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.SIGNATURE_REPORT),
    message_user="Foi feita uma alteração que a própria assinatura proibia",
    message_technical="docmdp_violated",
    false_positives="Interpretação divergente de DocMDP entre ferramentas",
)


TODAS = (SIG_001, SIG_002, SIG_003, SIG_004, SIG_005, SIG_006)
