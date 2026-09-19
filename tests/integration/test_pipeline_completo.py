"""Teste de integracao do pipeline completo: ingestao -> normalizador -> regras
-> score, contra o corpus sintetico gerado em diretorio temporario (DEC-12).

Nao valida o valor exato do score por arquivo (isso e calibracao, spec
20.3.3) -- valida que o pipeline roda ponta a ponta sem excecao para 100%
do corpus, e que os casos mais obvios caem na direcao esperada.
"""

from __future__ import annotations

from pathlib import Path

from metaforense.domain.model.identity import OriginalPath
from metaforense.domain.model.score import FaixaClassificacao
from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.engine import avaliar_catalogo, calcular_cobertura
from metaforense.domain.scoring.engine import calcular_score
from metaforense.infra.intake.ingest import ingerir
from metaforense.infra.intake.purge import purgar
from metaforense.infra.normalizer.build_mnd import construir_mnd


def _analisar(caminho: Path):  # type: ignore[no-untyped-def]
    resultado = ingerir(OriginalPath(str(caminho)))
    try:
        mnd, _ = construir_mnd(resultado.working_path)
        findings, _ = avaliar_catalogo(CATALOGO, mnd)
        cobertura = calcular_cobertura(mnd)
        score, ajustados = calcular_score(findings, cobertura, mnd)
        return mnd, cobertura, score, ajustados
    finally:
        purgar(resultado.working_dir)


def test_pipeline_completo_sem_excecao(corpus_sintetico: list[Path]) -> None:
    assert corpus_sintetico, "o corpus sintetico nao foi gerado"
    for caminho in corpus_sintetico:
        _, cobertura, score, ajustados = _analisar(caminho)
        assert len(ajustados) == len(CATALOGO), caminho.name
        assert score.classificacao in FaixaClassificacao, caminho.name
        if not cobertura.is_inconclusive and score.score is not None:
            assert 0 <= score.score <= 100, caminho.name


def test_assinatura_rompida_e_classificada_como_critica(
    corpus_sintetico: list[Path],
) -> None:
    caminho = next(
        c for c in corpus_sintetico if c.name == "sig_assinado_conteudo_corrompido.pdf"
    )
    _, _, score, _ = _analisar(caminho)
    assert score.classificacao == FaixaClassificacao.INTEGRIDADE_CRITICA
