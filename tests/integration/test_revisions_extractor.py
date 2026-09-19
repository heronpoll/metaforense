"""Testes de integracao do extrator interno de revisoes (spec 11.7), contra
o corpus sintetico real (nao fixtures em memoria -- depende de arquivos PDF
de verdade, por isso fica em integration/, nao unit/).
"""

from __future__ import annotations

from pathlib import Path

from metaforense.infra.revisions.enumerate import enumerar_revisoes
from metaforense.infra.revisions.extract import (
    calcular_divergencias,
    paginas_criadas_apos_revisao_1,
    revisoes_logicas,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _do_corpus(corpus: list[Path], nome: str) -> Path:
    return next(c for c in corpus if c.name == nome)


def test_revisao_de_pagina_alterada_e_detectada(corpus_sintetico: list[Path]) -> None:
    caminho = _do_corpus(corpus_sintetico, "stru_revisao_pagina2_alterada.pdf")
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) == 2
    logicas = revisoes_logicas(brutas)
    divergencias = calcular_divergencias(logicas)
    assert divergencias == ((1, 2, (2,)),)


def test_revisao_multipla_encontra_tres_revisoes(corpus_sintetico: list[Path]) -> None:
    caminho = _do_corpus(corpus_sintetico, "stru_revisao_multipla_pagina3.pdf")
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) == 3


def test_pagina_inserida_aparece_so_na_revisao_2(corpus_sintetico: list[Path]) -> None:
    caminho = _do_corpus(corpus_sintetico, "stru_pagina_inserida_revisao2.pdf")
    brutas = enumerar_revisoes(caminho)
    logicas = revisoes_logicas(brutas)
    primeira_aparicao = paginas_criadas_apos_revisao_1(logicas)
    assert primeira_aparicao[4] == 2
    assert primeira_aparicao[1] == 1


def test_xref_corrompido_ainda_recupera_ao_menos_a_revisao_final(
    corpus_sintetico: list[Path],
) -> None:
    """Mesmo com xref danificado, a validacao por abertura (pikepdf) deve
    recuperar pelo menos a revisao completa do arquivo."""
    caminho = _do_corpus(corpus_sintetico, "stru_xref_palavra_chave_corrompida.pdf")
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) >= 1
