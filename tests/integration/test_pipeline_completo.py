"""Teste de integracao do pipeline completo: ingestao -> normalizador -> regras
-> score, contra o corpus inteiro (sintetico + legitimo). Nao valida o valor
exato do score por arquivo (isso e calibracao, spec 20.3.3, pendente de mais
corpus real) -- valida que o pipeline roda ponta a ponta sem excecao para
100% do corpus, e que os casos mais obvios (documento limpo vs. adulteracao
grave) caem na direcao esperada.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from metaforense.domain.model.identity import OriginalPath
from metaforense.domain.model.score import FaixaClassificacao
from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.engine import avaliar_catalogo, calcular_cobertura
from metaforense.domain.scoring.engine import calcular_score
from metaforense.infra.intake.ingest import ingerir
from metaforense.infra.intake.purge import purgar
from metaforense.infra.normalizer.build_mnd import construir_mnd

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS = sorted((REPO_ROOT / "corpus" / "alterados").glob("*.pdf")) + sorted(
    (REPO_ROOT / "corpus" / "limpos").glob("*.pdf")
)


@pytest.mark.parametrize("caminho", CORPUS, ids=lambda p: p.name)
def test_pipeline_completo_sem_excecao(caminho: Path) -> None:
    resultado = ingerir(OriginalPath(str(caminho)))
    try:
        mnd, tool_runs = construir_mnd(resultado.working_path)
        findings, evidencias = avaliar_catalogo(CATALOGO, mnd)
        assert len(findings) == 54
        coverage = calcular_cobertura(mnd)
        score, ajustados = calcular_score(findings, coverage, mnd)
        assert len(ajustados) == 54
        assert score.classificacao in FaixaClassificacao
        if not coverage.is_inconclusive:
            assert score.score is not None
            assert 0 <= score.score <= 100
    finally:
        purgar(resultado.working_dir)


def test_assinatura_rompida_e_classificada_como_critica() -> None:
    caminho = REPO_ROOT / "corpus" / "alterados" / "sig_assinado_conteudo_corrompido.pdf"
    resultado = ingerir(OriginalPath(str(caminho)))
    try:
        mnd, _ = construir_mnd(resultado.working_path)
        findings, _ = avaliar_catalogo(CATALOGO, mnd)
        coverage = calcular_cobertura(mnd)
        score, _ = calcular_score(findings, coverage, mnd)
        assert score.classificacao == FaixaClassificacao.INTEGRIDADE_CRITICA
    finally:
        purgar(resultado.working_dir)


def test_documento_legitimo_sem_edicao_obtem_score_alto() -> None:
    caminho = REPO_ROOT / "corpus" / "limpos" / "01_word_salvar.pdf"
    resultado = ingerir(OriginalPath(str(caminho)))
    try:
        mnd, _ = construir_mnd(resultado.working_path)
        findings, _ = avaliar_catalogo(CATALOGO, mnd)
        coverage = calcular_cobertura(mnd)
        score, _ = calcular_score(findings, coverage, mnd)
        assert score.score is not None
        assert score.score >= 70
    finally:
        purgar(resultado.working_dir)
