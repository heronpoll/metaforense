"""Testes do motor de score: clusters, tetos, mitigadores, faixas e sobreposicoes,
cada mecanismo isolado (spec secao 8, requisito de teste da secao 8 do prompt).
"""

from __future__ import annotations

from metaforense.domain.model.coverage import CoberturaDominio, Coverage
from metaforense.domain.model.finding import ClasseEvidencia, Finding, Severidade, StatusRegra
from metaforense.domain.model.score import FaixaClassificacao
from metaforense.domain.scoring.bands import faixa_do_score
from metaforense.domain.scoring.caps import aplicar_tetos
from metaforense.domain.scoring.clusters import aplicar_clusters
from metaforense.domain.scoring.mitigators import aplicar_mit01


def _achado(
    rule_id: str, categoria: str, penalty: int, cluster: str | None = None,
    evidence_class: ClasseEvidencia = ClasseEvidencia.B, severity: Severidade = Severidade.MEDIA,
) -> Finding:
    return Finding(
        rule_id=rule_id, name=rule_id, category=categoria, severity=severity,
        evidence_class=evidence_class, status=StatusRegra.DISPARADA,
        penalty_raw=penalty, penalty_applied=penalty, cluster=cluster, pages=(),
        message_user="x", message_detail="x", false_positives="x", evidence_ref=f"ev-{rule_id}",
    )


def test_cluster_mantem_so_a_maior_penalidade() -> None:
    findings = (
        _achado("META-001", "metadata", -3, cluster="save-unico"),
        _achado("META-013", "metadata", -10, cluster="save-unico"),
        _achado("META-003", "metadata", -8, cluster="save-unico"),
    )
    ajustados = aplicar_clusters(findings)
    penalidades = {f.rule_id: f.penalty_applied for f in ajustados}
    assert penalidades == {"META-001": 0, "META-013": -10, "META-003": 0}
    absorvidas = [f for f in ajustados if f.penalty_applied == 0]
    assert all(f.nota_score and "absorvida" in f.nota_score for f in absorvidas)


def test_cluster_sem_disparo_multiplo_nao_altera_nada() -> None:
    findings = (_achado("META-001", "metadata", -3, cluster="save-unico"),)
    ajustados = aplicar_clusters(findings)
    assert ajustados[0].penalty_applied == -3
    assert ajustados[0].nota_score is None


def test_teto_de_categoria_reduz_proporcionalmente() -> None:
    # metadata: teto 30. Tres achados somando 45 -> fator 30/45
    findings = (
        _achado("META-002", "metadata", -20),
        _achado("META-008", "metadata", -15),
        _achado("META-012", "metadata", -10),
    )
    ajustados = aplicar_tetos(findings)
    soma = sum(abs(f.penalty_applied) for f in ajustados)
    assert soma == 30
    assert all(f.nota_score and "teto" in f.nota_score for f in ajustados)


def test_teto_nao_atingido_nao_altera_penalidades() -> None:
    findings = (_achado("META-002", "metadata", -10),)
    ajustados = aplicar_tetos(findings)
    assert ajustados[0].penalty_applied == -10
    assert ajustados[0].nota_score is None


def test_categoria_assinaturas_sem_teto() -> None:
    findings = (
        _achado(
            "SIG-003", "signatures", -60,
            evidence_class=ClasseEvidencia.A, severity=Severidade.CRITICA,
        ),
        _achado(
            "SIG-006", "signatures", -60,
            evidence_class=ClasseEvidencia.A, severity=Severidade.CRITICA,
        ),
    )
    ajustados = aplicar_tetos(findings)
    assert sum(abs(f.penalty_applied) for f in ajustados) == 120


def _achado_stru002() -> Finding:
    return _achado(
        "STRU-002", "structure", -25,
        cluster="revisao", evidence_class=ClasseEvidencia.A, severity=Severidade.ALTA,
    )


def test_mit01_neutraliza_cluster_revisao_quando_sig002_ativa() -> None:
    findings = (
        _achado("SIG-002", "signatures", 0, severity=Severidade.INFORMATIVA),
        _achado_stru002(),
    )
    ajustados = aplicar_mit01(findings)
    stru002 = next(f for f in ajustados if f.rule_id == "STRU-002")
    assert stru002.penalty_applied == 0
    assert stru002.nota_score is not None and "MIT-01" in stru002.nota_score


def test_mit01_nao_atua_sem_sig002() -> None:
    findings = (_achado_stru002(),)
    ajustados = aplicar_mit01(findings)
    assert ajustados[0].penalty_applied == -25


def test_faixas_de_classificacao() -> None:
    assert faixa_do_score(100) == FaixaClassificacao.INTEGRIDADE_ELEVADA
    assert faixa_do_score(85) == FaixaClassificacao.INTEGRIDADE_ELEVADA
    assert faixa_do_score(84) == FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES
    assert faixa_do_score(70) == FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES
    assert faixa_do_score(69) == FaixaClassificacao.INTEGRIDADE_MODERADA
    assert faixa_do_score(45) == FaixaClassificacao.INTEGRIDADE_MODERADA
    assert faixa_do_score(44) == FaixaClassificacao.INTEGRIDADE_REDUZIDA
    assert faixa_do_score(20) == FaixaClassificacao.INTEGRIDADE_REDUZIDA
    assert faixa_do_score(19) == FaixaClassificacao.INTEGRIDADE_CRITICA
    assert faixa_do_score(0) == FaixaClassificacao.INTEGRIDADE_CRITICA


def test_cobertura_baixa_e_inconclusiva() -> None:
    cov = Coverage(percent=45, domains={"metadata": CoberturaDominio(weight=20, covered=False)})
    assert cov.is_inconclusive
