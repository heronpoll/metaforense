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
CORPUS_ALTERADOS = REPO_ROOT / "corpus" / "alterados"


def test_revisao_de_pagina_alterada_e_detectada() -> None:
    caminho = CORPUS_ALTERADOS / "stru_revisao_pagina2_alterada.pdf"
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) == 2
    logicas = revisoes_logicas(brutas)
    divergencias = calcular_divergencias(logicas)
    assert divergencias == ((1, 2, (2,)),)


def test_revisao_multipla_encontra_tres_revisoes() -> None:
    caminho = CORPUS_ALTERADOS / "stru_revisao_multipla_pagina3.pdf"
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) == 3


def test_pagina_inserida_aparece_so_na_revisao_2() -> None:
    caminho = CORPUS_ALTERADOS / "stru_pagina_inserida_revisao2.pdf"
    brutas = enumerar_revisoes(caminho)
    logicas = revisoes_logicas(brutas)
    primeira_aparicao = paginas_criadas_apos_revisao_1(logicas)
    assert primeira_aparicao[4] == 2
    assert primeira_aparicao[1] == 1


def test_documento_word_hibrido_colapsa_para_uma_revisao_logica() -> None:
    """01_word_salvar.pdf tem xref hibrido (classico + /XRefStm): 2 %%EOF brutos,
    mas o MESMO conteudo de pagina nos dois pontos de truncagem -- deve colapsar
    para 1 revisao logica (DECISOES.md DEC-07), senao seria falso positivo de
    STRU-001 em praticamente todo PDF exportado por Word/Acrobat."""
    caminho = REPO_ROOT / "corpus" / "limpos" / "01_word_salvar.pdf"
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) == 2  # bruto: hibrido tem 2 %%EOF
    logicas = revisoes_logicas(brutas)
    assert len(logicas) == 1  # logico: mesmo conteudo -- uma revisao so
    assert calcular_divergencias(logicas) == ()


def test_xref_corrompido_ainda_recupera_ao_menos_a_revisao_final() -> None:
    """Mesmo com xref danificado, a validacao por abertura (pikepdf) deve
    recuperar pelo menos a revisao completa do arquivo."""
    caminho = CORPUS_ALTERADOS / "stru_xref_palavra_chave_corrompida.pdf"
    brutas = enumerar_revisoes(caminho)
    assert len(brutas) >= 1
