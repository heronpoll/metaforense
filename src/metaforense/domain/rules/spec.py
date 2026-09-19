"""Especificacao declarativa de regra (spec secao 6.3.3, 8.1, 8.2)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel


@dataclass(frozen=True)
class EvidenceSpec:
    """O que uma regra produz quando dispara -- o motor completa id e liga ao Finding."""

    kind: TipoEvidencia
    pages: tuple[int, ...] = ()
    highlight_regions: tuple[tuple[float, float, float, float], ...] = ()
    raw: dict[str, str] = field(default_factory=dict)


def sem_evidencia_extra(_: NormalizedDocumentModel) -> EvidenceSpec:
    """Evidencia padrao para regras sem paginas ou destaque especifico."""
    return EvidenceSpec(kind=TipoEvidencia.METADATA_DIFF)


@dataclass(frozen=True)
class RuleSpec:
    """Uma regra do catalogo (spec secao 9). Declarativa: nao fala com ferramentas."""

    id: str
    name: str
    category: str
    severity: Severidade
    penalty: int  # negativo, ou 0 para Informativa
    evidence_class: ClasseEvidencia
    cluster: str | None
    requires: tuple[str, ...]  # nomes de dominio do MND (metadata, structure, ...)
    condition: Callable[[NormalizedDocumentModel], bool]
    message_user: str
    message_technical: str
    false_positives: str
    por_que_importa: str = ""
    """Por que isto é um achado -- o que ele levanta sobre o documento.

    `message_user` diz *o que* foi encontrado e `false_positives` diz *quando
    isso é normal*. Faltava a ponte entre os dois: por que aquilo merece a
    atenção do analista. Sem ela o relatório informava o achado e, na linha
    seguinte, explicava por que ele podia ser ignorado.

    Escrito para quem não conhece a estrutura interna do PDF, e sempre dentro
    da invariante 8 -- descreve o que o indício levanta, nunca conclui sobre o
    documento.
    """
    evidence: Callable[[NormalizedDocumentModel], EvidenceSpec] = sem_evidencia_extra
    requer_capacidade: tuple[str, str] | None = None
    """Capacidade de análise (domínio, atributo booleano) que a regra exige.

    Permite que uma regra cujo sinal a infraestrutura ainda não consegue medir
    de forma confiável saia como `NAO_AVALIADA` em vez de `NAO_DISPARADA` --
    reconhecendo o indicador sem afirmar que ele está ausente (invariante 6).
    """

    requer_tipo_declarado: bool = False
    """A regra só faz sentido sabendo o que o documento deveria ser.

    Sem a declaração do analista, ela retorna `NAO_AVALIADA` -- nunca
    `NAO_DISPARADA`. A diferença é o que impede que "não perguntei" vire
    "está tudo certo" (invariante 6), e é o que faz o eixo de Procedência
    aparecer como *não avaliado* em vez de 100 quando o tipo não foi
    informado.
    """
    severidade_dinamica: Callable[[NormalizedDocumentModel], tuple[Severidade, int]] | None = None
    """Quando definido, substitui `severity`/`penalty` no momento em que a regra dispara.

    Usado apenas quando a severidade e parte inerente da propria regra (ex.:
    SIG-004 e Alta ou Critica dependendo de `changes_after[].benign`) -- e
    diferente de um mitigador de score (spec 10.4), que ajusta o achado
    depois, no motor de score.
    """
