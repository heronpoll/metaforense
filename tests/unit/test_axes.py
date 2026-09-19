"""Honestidade do eixo (DEC-10, DEC-15).

O que estes testes protegem: um eixo nunca pode sugerir tranquilidade sobre
uma pergunta que não foi feita. Foi assim que um documento produzido no Canva
saiu com "Procedência coerente, 100" -- as seis verificações que dependiam do
tipo declarado ficaram em silêncio, as duas restantes não acharam nada, e a
aritmética do score leu esse silêncio como ausência de problema.
"""

from __future__ import annotations

from metaforense.domain.model.finding import (
    ClasseEvidencia,
    Finding,
    Severidade,
    StatusRegra,
)
from metaforense.domain.model.score import EixoAnalise, FaixaClassificacao
from metaforense.domain.scoring.axes import calcular_eixo


def _achado(
    rule_id: str,
    *,
    status: StatusRegra,
    severity: Severidade = Severidade.MEDIA,
    penalidade: int = 0,
    category: str = "producao",
) -> Finding:
    return Finding(
        rule_id=rule_id,
        name=rule_id,
        category=category,
        severity=severity,
        evidence_class=ClasseEvidencia.B,
        status=status,
        penalty_raw=penalidade,
        penalty_applied=penalidade,
        cluster=None,
        pages=(),
        message_user="",
        message_detail="",
        false_positives="",
    )


def test_critica_em_silencio_sem_mais_nada_deixa_o_eixo_nao_avaliado() -> None:
    """O caso exato do relatório da homologação: 100 virou 'não avaliado'."""
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_AVALIADA, severity=Severidade.CRITICA),
        _achado("PROV-003", status=StatusRegra.NAO_DISPARADA),
        _achado("PROV-005", status=StatusRegra.NAO_DISPARADA),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert not eixo.avaliado
    assert eixo.score is None, "um eixo cego não exibe número"
    assert eixo.faixa == FaixaClassificacao.NAO_AVALIADO
    assert eixo.motivo_nao_avaliado is not None
    assert "tipo" in eixo.motivo_nao_avaliado.lower(), "o motivo precisa dizer o que fazer"


def test_achado_informativo_nao_resgata_eixo_cego() -> None:
    """PROV-009 dispara com penalidade 0: registra um fato, não acha problema.

    Deixar isso contar como "o eixo achou algo" traria de volta o 100 com
    outra roupa.
    """
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_AVALIADA, severity=Severidade.CRITICA),
        _achado("PROV-009", status=StatusRegra.DISPARADA, penalidade=0),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert not eixo.avaliado
    assert eixo.score is None


def test_critica_em_silencio_com_achado_real_continua_pontuando() -> None:
    """Esconder achado real atrás de 'não avaliado' seria trocar um erro por outro."""
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_AVALIADA, severity=Severidade.CRITICA),
        _achado("PROV-003", status=StatusRegra.DISPARADA, penalidade=-30),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert eixo.avaliado
    assert eixo.score == 70


def test_critica_em_silencio_impede_faixa_de_tranquilidade() -> None:
    """Penalidade pequena daria faixa alta; a pergunta decisiva ficou sem resposta."""
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_AVALIADA, severity=Severidade.CRITICA),
        _achado("PROV-005", status=StatusRegra.DISPARADA, penalidade=-3),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert eixo.score == 97
    assert eixo.faixa not in (
        FaixaClassificacao.INTEGRIDADE_ELEVADA,
        FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES,
    ), f"faixa obtida: {eixo.faixa}"


def test_eixo_completo_e_limpo_continua_em_100() -> None:
    """A correção não pode rebaixar quem foi de fato verificado e está intacto."""
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_DISPARADA, severity=Severidade.CRITICA),
        _achado("PROV-003", status=StatusRegra.NAO_DISPARADA),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert eixo.avaliado
    assert eixo.score == 100
    assert not eixo.parcial
    assert eixo.faixa == FaixaClassificacao.INTEGRIDADE_ELEVADA


def test_regra_nao_critica_em_silencio_apenas_marca_parcial() -> None:
    """Silêncio de regra secundária limita a faixa, mas não cega o eixo."""
    findings = (
        _achado("PROV-001", status=StatusRegra.NAO_DISPARADA, severity=Severidade.CRITICA),
        _achado("PROV-005", status=StatusRegra.NAO_AVALIADA),
    )
    eixo = calcular_eixo(EixoAnalise.PROCEDENCIA, findings)

    assert eixo.avaliado
    assert eixo.parcial
    assert eixo.score == 100
    assert eixo.faixa == FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES
